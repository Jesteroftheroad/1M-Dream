"""Assemble the reel with ffmpeg only: slow zoom/pan on stills, crossfades, burned-in captions, voiceover.

Input:  build/tts.json (from tts.py: one edge-tts clip per sentence with word timings), build/stills/*.png
Output: out/united-coventry-tactics-reel.mp4  (1080x1920, 30 fps, H.264 + AAC)
"""
import json
import os
import subprocess
import sys

BUILD = "build"
FPS = 30
FADE = 0.5          # crossfade length between scenes
LEAD_IN = 0.4       # silence before the first word
SENT_GAP = 0.22     # pause between sentences
BEAT_GAP = 0.55     # pause between beats
TAIL = 1.2          # hold after the last word
OUT_DIR = "out"
OUT = f"{OUT_DIR}/united-coventry-tactics-reel.mp4"

# Per-scene camera move: (zoom start, zoom end, x drift, y drift) with drift as fraction of free space.
MOVES = {
    "title":   (1.00, 1.10, 0.0, -0.3),
    "g1":      (1.12, 1.02, 0.0, -0.5),
    "g2":      (1.02, 1.12, 0.4, -0.6),
    "g3":      (1.10, 1.02, 0.3, -0.4),
    "ht":      (1.00, 1.08, 0.0, 0.0),
    "sh":      (1.02, 1.12, 0.0, 0.6),
    "verdict": (1.08, 1.00, 0.0, 0.0),
}


def run(cmd):
    print("+", " ".join(cmd[:6]), "...")
    subprocess.run(cmd, check=True)


def timeline(items):
    """Place each sentence clip on one timeline; return items with absolute start times and total length."""
    t = LEAD_IN
    prev_beat = None
    for it in items:
        if prev_beat is not None:
            t += BEAT_GAP if it["beat"] != prev_beat else SENT_GAP
        it["start"] = t
        t += it["dur"]
        prev_beat = it["beat"]
    return items, t + TAIL


def scenes(items, total):
    """Group consecutive sentences with the same scene; cut halfway through the gap between them."""
    segs = []
    for it in items:
        if segs and segs[-1]["scene"] == it["scene"]:
            segs[-1]["last_end"] = it["start"] + it["dur"]
        else:
            segs.append({"scene": it["scene"], "first_start": it["start"], "last_end": it["start"] + it["dur"]})
    for i, sg in enumerate(segs):
        sg["start"] = 0.0 if i == 0 else (segs[i - 1]["last_end"] + sg["first_start"]) / 2
    for i, sg in enumerate(segs):
        sg["end"] = total if i == len(segs) - 1 else segs[i + 1]["start"]
    return segs


def build_audio(items, total):
    inputs, filters = [], []
    for i, it in enumerate(items):
        inputs += ["-i", it["mp3"]]
        ms = int(it["start"] * 1000)
        filters.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono,adelay={ms}:all=1[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(items)))
    filters.append(f"{mix}amix=inputs={len(items)}:normalize=0,apad,atrim=0:{total:.3f},"
                   f"loudnorm=I=-16:TP=-1.5:LRA=11[out]")
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filters),
         "-map", "[out]", "-ar", "48000", "-ac", "2", f"{BUILD}/voice.wav"])


def build_clip(scene, dur, idx):
    frames = max(1, round(dur * FPS))
    z0, z1, dx, dy = MOVES[scene]
    # progress 0..1 over the clip, eased
    p = f"(0.5-0.5*cos(PI*on/{frames}))"
    z = f"{z0}+({z1}-{z0})*{p}"
    x = f"(iw-iw/zoom)/2*(1+{dx}*(2*{p}-1))"
    y = f"(ih-ih/zoom)/2*(1+{dy}*(2*{p}-1))"
    vf = (f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s=1080x1920:fps={FPS},"
          f"format=yuv420p")
    out = f"{BUILD}/clip{idx:02d}.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", f"{BUILD}/stills/{scene}.png",
         "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264", "-preset", "medium", "-crf", "16",
         "-pix_fmt", "yuv420p", out])
    return out


def build_video(segs, total):
    # Clip k appears in the output at o_k = start_k - FADE/2 (o_0 = 0); it must last until o_{k+1} + FADE.
    offs = [0.0] + [sg["start"] - FADE / 2 for sg in segs[1:]]
    clips = []
    for k, sg in enumerate(segs):
        end = total if k == len(segs) - 1 else offs[k + 1] + FADE
        clips.append(build_clip(sg["scene"], end - offs[k], k))
    if len(clips) == 1:
        os.replace(clips[0], f"{BUILD}/video.mp4")
        return
    inputs = sum((["-i", c] for c in clips), [])
    f, last = [], "[0:v]"
    for k in range(1, len(clips)):
        lab = f"[v{k}]"
        f.append(f"{last}[{k}:v]xfade=transition=fade:duration={FADE}:offset={offs[k]:.3f}{lab}")
        last = lab
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(f), "-map", last,
         "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", f"{BUILD}/video.mp4"])


def ass_time(t):
    t = max(0.0, t)
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def caption_chunks(it, max_words=4):
    """Split a sentence's words into short caption chunks, breaking after punctuation."""
    words = it["words"]
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or w["w"][-1:] in ".,?!":
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    out = []
    for i, ch in enumerate(chunks):
        st = it["start"] + ch[0]["t"]
        if i + 1 < len(chunks):
            en = it["start"] + chunks[i + 1][0]["t"]
        else:
            en = it["start"] + max(ch[-1]["t"] + ch[-1]["d"], it["dur"] - 0.05)
        out.append((st, en, " ".join(w["w"] for w in ch)))
    return out


def build_ass(items):
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,3,14,0,2,60,60,62,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for it in items:
        if not it["words"]:
            raise SystemExit(f"no word timings for: {it['text']}")
        for st, en, txt in caption_chunks(it):
            txt = txt.upper().replace("{", "(").replace("}", ")")
            lines.append(f"Dialogue: 0,{ass_time(st)},{ass_time(en)},Cap,,0,0,0,,{{\\fad(60,40)}}{txt}")
    open(f"{BUILD}/captions.ass", "w").write(head + "\n".join(lines) + "\n")


def main():
    items = json.load(open(f"{BUILD}/tts.json"))
    items, total = timeline(items)
    segs = scenes(items, total)
    for sg in segs:
        print(f"{sg['scene']:8s} {sg['start']:6.2f} -> {sg['end']:6.2f}")
    print(f"total {total:.2f}s")
    build_audio(items, total)
    build_video(segs, total)
    build_ass(items)
    os.makedirs(OUT_DIR, exist_ok=True)
    run(["ffmpeg", "-y", "-v", "error", "-i", f"{BUILD}/video.mp4", "-i", f"{BUILD}/voice.wav",
         "-vf", f"subtitles={BUILD}/captions.ass:fontsdir=/usr/share/fonts/opentype/inter",
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
         "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
         "-shortest", OUT])
    print("wrote", OUT)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    main()

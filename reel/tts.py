"""Generate voiceover with edge-tts (free, no API key). One clip per sentence + word timings."""
import asyncio, json, os, subprocess, sys
import edge_tts

BUILD = "build"

async def gen(text, voice, rate, out):
    words = []
    c = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary", proxy=os.environ.get("HTTPS_PROXY"))
    with open(out, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append({"t": ch["offset"] / 1e7, "d": ch["duration"] / 1e7, "w": ch["text"]})
    return words

async def main():
    s = json.load(open("script.json"))
    out = []
    n = 0
    for b in s["beats"]:
        for sen in b["sentences"]:
            mp3 = f"{BUILD}/s{n:02d}.mp3"
            words = await gen(sen["text"], s["voice"], s["rate"], mp3)
            dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                  "-of", "csv=p=0", mp3]).decode())
            out.append({"beat": b["id"], "scene": sen["scene"], "text": sen["text"], "mp3": mp3,
                        "dur": dur, "words": words})
            print(n, round(dur, 2), sen["text"][:50])
            n += 1
    json.dump(out, open(f"{BUILD}/tts.json", "w"), indent=1)

asyncio.run(main())

# United 3-1 Coventry: tactics-breakdown reel

Vertical (1080x1920) fan-page tactics reel, about 90s. Built at $0 with local tools only:
no paid APIs, no AI images or video, no match footage, no photos or faces.

| Piece | Tool |
|---|---|
| Voiceover script | `script.json` (hand-written, verified facts only) |
| Voiceover | `tts.py`: edge-tts, voice `en-GB-RyanNeural` (free, no key) |
| Title card, tactics boards, second-half graphic, verdict card | `draw.py`: Pillow, shapes and text only |
| Zoom/pan, crossfades, burned-in captions, final mux | `render.py`: ffmpeg (zoompan, xfade, libass subtitles) |

```
pip install edge-tts pillow     # ffmpeg with libass must be installed
python3 tts.py                  # -> build/s*.mp3 + build/tts.json (needs speech.platform.bing.com reachable)
python3 draw.py                 # -> build/stills/*.png
python3 render.py               # -> out/united-coventry-tactics-reel.mp4
```

Scenes follow the voiceover. Each sentence in `script.json` names its scene, and cuts land in the pauses between sentences.

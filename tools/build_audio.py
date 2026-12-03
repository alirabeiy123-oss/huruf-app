"""Cut the two ElevenLabs recordings into clips and embed them in www/index.html.

audio/letters.mp3 : the 28 letter names, in alphabet order
audio/phrases.mp3 : the 14 phrases (هذا حرف ... أنهيتما المرحلة)
If a file is missing, it is downloaded from the URL in audio/sources.json.
"""
import base64, json, os, re, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(ROOT, "audio")
HTML = os.path.join(ROOT, "www", "index.html")

SEGMENTS = {
    "L": ("letters.mp3", "0.00-0.33 0.83-1.24 1.66-2.04 2.44-2.79 3.21-3.73 4.02-4.43 4.78-5.26 5.57-6.12 "
                         "6.35-6.94 7.18-7.55 7.92-8.44 8.71-9.25 9.49-10.07 10.28-10.86 11.06-11.61 11.88-12.19 "
                         "12.55-12.92 13.29-13.79 14.04-14.59 14.82-15.26 15.56-15.99 16.31-16.78 17.07-17.59 "
                         "17.83-18.37 18.59-19.12 19.33-19.69 20.00-20.52 20.72-21.39"),
    "P": ("phrases.mp3", "0.00-1.07 1.67-2.55 3.14-4.67 5.16-6.84 7.27-8.58 8.99-10.65 11.02-12.39 12.84-14.22 "
                         "14.61-16.31 16.69-18.17 18.58-20.13 20.72-23.22 23.64-26.18 26.68-28.92"),
}

def ensure(name):
    path = os.path.join(AUD, name)
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return path
    srcs = json.load(open(os.path.join(AUD, "sources.json")))
    print("downloading", name)
    req = urllib.request.Request(srcs[name], headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        f.write(r.read())
    return path

def cut(src, a, b):
    a = max(0.0, a - 0.06); b = b + 0.12; d = b - a
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{a:.2f}", "-t", f"{d:.2f}", "-i", src,
         "-ac", "1", "-ar", "44100", "-b:a", "64k", "-map_metadata", "-1",
         "-af", f"volume=6dB,alimiter=limit=0.95,afade=t=out:st={d-0.06:.2f}:d=0.06", "-f", "mp3", "-"],
        capture_output=True, check=True).stdout

audio = {}
for prefix, (name, spec) in SEGMENTS.items():
    src = ensure(name)
    for k, seg in enumerate(spec.split()):
        a, b = map(float, seg.split("-"))
        audio[f"{prefix}{k:02d}"] = "data:audio/mpeg;base64," + base64.b64encode(cut(src, a, b)).decode()

html = open(HTML, encoding="utf-8").read()
js = "const AUDIO=" + json.dumps(audio, separators=(",", ":")) + ";"
html, n = re.subn(r"const AUDIO=\{.*?\};", lambda m: js, html, count=1, flags=re.S)
if n != 1:
    sys.exit("AUDIO block not found")
open(HTML, "w", encoding="utf-8").write(html)
print(f"embedded {len(audio)} clips")

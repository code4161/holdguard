"""Cut the demo video from the CI emulator recording, the test screenshots and the narration.

    python3 docs/make_demo.py <e2e-screens dir> <out.mp4>

Each narration line in docs/demo-script.md plays from the moment its screenshot first appears in the recording. The
phone sits on the left of a 1920x1080 frame, the narration on the right as captions rendered by headless Chrome
(this ffmpeg has no drawtext). macOS say (voice Aman) and ffmpeg.
"""
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PANEL = """<html><body style="margin:0;width:1920px;height:1080px;background:#0b1220;font-family:-apple-system,Helvetica">
<div style="position:absolute;left:760px;top:110px;width:1040px;color:#fff;font-size:54px;font-weight:700">{title}</div>
<div style="position:absolute;left:760px;top:210px;width:1040px;color:#d8e1f0;font-size:38px;line-height:1.45">{text}</div>
<div style="position:absolute;left:760px;top:1000px;color:#8a96ad;font-size:26px">Holdguard . Long Tail hackathon,
Seeker track . Data by Coingecko API</div></body></html>"""
W, H = 45, 100
FPS = 4
# The screenshot that marks where each narration line starts, in script order.
ANCHORS = ["01-start", "02-wallet-authorize", "04-wallet-sign", "06-sample-list", "07-alert-detail", "08-alert-records"]


def run(*cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, **kw)


def gray(path, fps=None):
    vf = f"scale={W}:{H},format=gray" if fps is None else f"fps={fps},scale={W}:{H},format=gray"
    raw = run("ffmpeg", "-v", "error", "-i", str(path), "-vf", vf, "-f", "rawvideo", "-").stdout
    n = W * H
    return [raw[i:i + n] for i in range(0, len(raw) - n + 1, n)]


def dist(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def anchors(raw, shots):
    frames = gray(raw, FPS)
    out, after = [], 0
    for name in ANCHORS:
        ref = gray(shots / f"{name}.png")[0]
        d = [dist(f, ref) for f in frames]
        best = min(d[after:])
        # The first frame after the previous anchor that is about as close as the best match.
        i = next(k for k in range(after, len(d)) if d[k] <= best * 1.15 + 500)
        out.append(i / FPS)
        after = i
    return out, len(frames) / FPS


def segments():
    t = (HERE / "demo-script.md").read_text()
    return [(n.strip(" ."), " ".join(x.split())) for n, x in re.findall(r"\*\*([^*]+)\*\*\s*(.+?)(?=\n\n\*\*|\Z)", t, re.S)]



def main():
    shots, out = Path(sys.argv[1]), Path(sys.argv[2])
    raw = shots / "demo-raw.mp4"
    parts_in = [shots / "demo-connect-and-arm.mp4", shots / "demo-sample.mp4"]
    if all(p.exists() for p in parts_in):
        # One recording per flow (screenrecord stops at 180 seconds); join them in flow order.
        lst_in = Path(tempfile.mkdtemp()) / "in.txt"
        lst_in.write_text("".join(f"file '{p}'\n" for p in parts_in))
        raw = lst_in.parent / "raw.mp4"
        run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst_in), "-c", "copy", str(raw))
    starts, total = anchors(raw, shots)
    segs = segments()
    assert len(segs) == len(ANCHORS), "one narration line per anchor"
    tmp = Path(tempfile.mkdtemp())
    parts = []
    for i, ((title, text), t0) in enumerate(zip(segs, starts)):
        voice = tmp / f"v{i}.aiff"
        run("say", "-v", "Aman", "-o", str(voice), text)
        vdur = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(voice),
                         text=True).stdout)
        t1 = starts[i + 1] if i + 1 < len(starts) else total
        clip = max(t1 - t0, 0.5)
        dur = vdur + 0.8
        page = tmp / f"c{i}.html"
        page.write_text(PANEL.format(title=html.escape(title), text=html.escape(text)))
        panel = tmp / f"c{i}.png"
        run(CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--screenshot={panel}",
            "--window-size=1920,1080", page.as_uri())
        # Video: the recording from this anchor, held on its last frame when the voice runs longer, over the panel.
        vf = (f"[1:v]trim=start={t0}:duration={min(clip, dur)},setpts=PTS-STARTPTS,scale=-2:1000,"
              f"tpad=stop_mode=clone:stop_duration={max(dur - clip, 0)}[ph];[0:v][ph]overlay=120:40[v]")
        part = tmp / f"p{i}.mp4"
        run("ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(panel), "-i", str(raw), "-i", str(voice),
            "-filter_complex", vf + ";[2:a]apad[a]", "-map", "[v]", "-map", "[a]", "-t", f"{dur}", "-r", "30",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", str(part))
        parts.append(part)
        print(f"{title}: from {t0:.1f}s, voice {vdur:.1f}s")
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out))
    d = run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out), text=True).stdout
    print(f"{out}: {float(d):.1f}s")


if __name__ == "__main__":
    main()

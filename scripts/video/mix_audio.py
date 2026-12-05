"""Put the team's voice recordings on the silent video.

Drop the recordings into video_build/ses/ named ata.*, aleyna.*, berke.*, busra.*, mertcan.* (any format ffmpeg
reads: m4a, mp3, ogg/opus from WhatsApp, wav ...). Each one starts at the beginning of its slot. Leading/trailing
silence is trimmed, loudness is normalised, and a recording that is a little too long (up to 12 %) is sped up to fit
its slot; anything longer is reported and must be re-recorded or shortened.

    python mix_audio.py            -> TurkishQL_video_final.mp4 (exactly 2:00)
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
SLOTS = [("ata", 0, 15), ("aleyna", 15, 30), ("berke", 30, 50), ("busra", 50, 100), ("mertcan", 100, 120)]
MAX_SPEEDUP = 1.12
LEAD = 0.3  # seconds of air at the start of each slot


def find(name):
    hits = [p for p in (HERE / "ses").glob(f"{name}.*")]
    return hits[0] if hits else None


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)["format"]["duration"])


clean = HERE / "ses" / "_clean"
clean.mkdir(parents=True, exist_ok=True)
inputs, filters, labels, problems = [], [], [], []
for name, a, b in SLOTS:
    src = find(name)
    if src is None:
        problems.append(f"{name}: recording missing (ses/{name}.*)")
        continue
    out = clean / f"{name}.wav"
    trim = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1,"
            "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1,areverse,"
            "highpass=f=80,loudnorm=I=-16:TP=-1.5:LRA=11")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", trim, "-ar", "48000", "-ac", "2",
                    str(out)], check=True)
    d = duration(out)
    room = (b - a) - LEAD - 0.2
    speed = 1.0
    if d > room:
        speed = d / room
        if speed > MAX_SPEEDUP:
            problems.append(f"{name}: {d:.1f} s but the slot has {room:.1f} s - shorten or re-record")
            speed = MAX_SPEEDUP
    print(f"{name:8s} {d:5.1f} s  slot {room:4.1f} s  speed {speed:.2f}")
    i = len(inputs) // 2 + 1
    inputs += ["-i", str(out)]
    delay = int((a + LEAD) * 1000)
    filters.append(f"[{i}:a]atempo={speed:.4f},atrim=0:{room},adelay={delay}|{delay}[a{i}]")
    labels.append(f"[a{i}]")

if problems:
    print("\n".join(problems))
    if not labels or "--force" not in sys.argv:
        sys.exit("Fix the problems above (or run with --force to mix what is there).")

mix = ";".join(filters) + ";" + "".join(labels) + \
    f"amix=inputs={len(labels)}:normalize=0,apad,atrim=0:120[aout]"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "TurkishQL_video_silent.mp4", *inputs,
                "-filter_complex", mix, "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-t", "120", "-movflags", "+faststart", "TurkishQL_video_final.mp4"], cwd=HERE, check=True)
print("written TurkishQL_video_final.mp4")

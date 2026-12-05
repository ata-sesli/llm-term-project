"""Assemble the 2:00 silent video: slides + live demo (model waiting time sped up 8x, labelled)."""
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
FONT = "C\\:/Windows/Fonts/segoeuib.ttf"
FAST = 8

# (start, end, speed) in raw_demo.mp4 seconds
DEMO = [(2.0, 6.0, 1), (6.0, 23.0, FAST), (23.0, 34.8, 1.3),
        (34.0, 38.0, 1), (38.0, 48.8, FAST), (48.8, 63.3, 1.2),
        (59.5, 63.3, 1), (63.3, 89.7, FAST), (89.7, 100.4, 1)]
SLIDES_BEFORE = [("slide01", 5), ("slide02", 10), ("slide03", 7), ("slide04", 8), ("slide05", 20)]
SLIDES_AFTER = [("slide08", 20)]
DEMO_LEN = 50.0


def run(args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], cwd=HERE, check=True)


# 1) demo: cut, speed up waiting parts with a visible label, fit to exactly 50 s
parts, chains = [], []
for i, (a, b, sp) in enumerate(DEMO):
    f = f"[0:v]trim={a}:{b},setpts=(PTS-STARTPTS)/{sp}"
    if sp == FAST:
        f += (f",drawbox=x=iw-470:y=24:w=440:h=58:color=black@0.55:t=fill,"
              f"drawtext=fontfile='{FONT}':text='waiting for the model  ({FAST}x)':"
              "x=w-450:y=38:fontsize=28:fontcolor=white")
    chains.append(f + f"[s{i}]")
    parts.append(f"[s{i}]")
chains.append("".join(parts) + f"concat=n={len(parts)}:v=1:a=0,fps=30,trim=0:{DEMO_LEN},setpts=PTS-STARTPTS[v]")
run(["-i", "raw_demo.mp4", "-filter_complex", ";".join(chains), "-map", "[v]", "-c:v", "libx264", "-crf", "18",
     "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "demo_50s.mp4"])

# 2) slide clips
def still(name, sec):
    out = f"clip_{name}.mp4"
    run(["-loop", "1", "-t", str(sec), "-i", f"slides/{name}.png", "-vf",
         "scale=1920:1080:flags=lanczos:in_range=pc:out_range=tv:out_color_matrix=bt709,fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "18", "-color_range", "tv", "-colorspace", "bt709", out])
    return out


clips = [still(n, s) for n, s in SLIDES_BEFORE] + ["demo_50s.mp4"] + [still(n, s) for n, s in SLIDES_AFTER]
(HERE / "clips.txt").write_text("\n".join(f"file '{c}'" for c in clips), encoding="utf-8")

# 3) concat + silent stereo track (easier to drop voice recordings on top), exactly 120 s
run(["-f", "concat", "-safe", "0", "-i", "clips.txt", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
     "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
     "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
     "-c:a", "aac", "-t", "120", "-movflags", "+faststart", "TurkishQL_video_silent.mp4"])
print("done")

"""Turn the screencast frames into a constant-30fps raw demo video (real time) and print the marks in video time."""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
m = json.loads((HERE / "marks.json").read_text(encoding="utf-8"))
frames = m["frames"]
start = frames[0][0]
lines = []
for (t, name), nxt in zip(frames, frames[1:] + [(m["end"], None)]):
    lines.append(f"file 'rec/{name}'\nduration {max(nxt[0] - t, 0.001):.4f}")
lines.append(f"file 'rec/{frames[-1][1]}'")
(HERE / "frames.txt").write_text("\n".join(lines), encoding="utf-8")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "frames.txt",
                "-vf", "fps=30,scale=1920:1080:flags=lanczos:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-crf", "18", "-color_range", "tv", "-colorspace", "bt709",
                "raw_demo.mp4"], cwd=HERE, check=True)
offset = m["epoch0"] - start  # marks are relative to epoch0
for name, t in m["marks"]:
    print(f"{t + offset:7.2f}s  {name}")

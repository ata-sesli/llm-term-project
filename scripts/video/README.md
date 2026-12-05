# 2:00 video – silent picture track

Builds the picture of the 2-minute video: slides from `docs/slides/slides.html` and a real screen recording of the
running app. The narration is recorded by the team members and laid over it (see `docs/SUNUM_VE_VIDEO.md`).

Needs Google Chrome, `ffmpeg` on PATH, the app running on http://localhost:8501 with the local model, and
Playwright in a separate environment (it is not an app dependency):

```bash
python -m venv .pw && .pw/Scripts/python -m pip install playwright==1.48.0
python scripts/export_docs.py --run results/20261205-154140-final.json --price-in 0.30 --price-out 2.50
cd scripts/video
../../.pw/Scripts/python render_slides.py   # slides/slideNN.png, 1920x1080
../../.pw/Scripts/python record_demo.py     # rec/ frames + marks.json (Chrome screencast, real time)
python build_raw.py                         # raw_demo.mp4 (real time) and the event times
python build_video.py                       # TurkishQL_video_silent.mp4, exactly 120 s
python mix_audio.py                         # voices from ses/<name>.* -> TurkishQL_video_final.mp4
```

`build_video.py` cuts the demo to 50 s. Model waiting time is sped up 8x and labelled "waiting for the model (8x)" on
screen; everything else plays at real speed (1.2–1.3x in two short parts). Segment times are at the top of the file.

`mix_audio.py` places each member's recording (`ses/ata.*`, `aleyna.*`, `berke.*`, `busra.*`, `mertcan.*`) at the start
of their slot, trims silence, normalises loudness and speeds a slightly long recording up by at most 12 %.

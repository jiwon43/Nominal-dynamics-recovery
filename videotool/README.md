# Comparison video tool

Builds `assets/video/compare.mp4`: two hardware recordings side by side (without / with EID), aligned at the start of swing-up, with the pendulum tilt tracked from the red rod and plotted below.

Needs Python 3 with `numpy`, `opencv-python-headless`, `Pillow`, plus `ffmpeg` and the Inter font (edit the font path at the top of compose.py if needed).

```
python3 track.py without_eid.mp4 t1.json
python3 track.py with_eid.mp4 t2.json
python3 compose.py cfg.json compare.mp4
```

`cfg.json` (edit the pulse label, e.g. "5.5 V pulse", and when each outcome label appears):
```json
{"left":  {"video": "without_eid.mp4", "track": "t1.json", "label": "Without EID"},
 "right": {"video": "with_eid.mp4",    "track": "t2.json", "label": "With EID"},
 "pulse_label": "3 V pulse", "pulse_t": 7.0, "pulse_dur": 0.1, "t0": -0.5, "t1": 10.0,
 "replay": [6.7, 8.5], "replay_speed": 0.5, "catch_t": 1.9,
 "outcome": {"left": ["Balance lost", 7.3], "right": ["Recovered", 8.0]}}
```
Assumes a vertical phone video (1080x1920) with the same framing as the current clips (front view, red pendulum).

Optional config keys: `"start"` per side (override the detected swing-up start, e.g. fall time − 10.1 s when the hanging rod is not detected), `"color"` per side, `"crop_y"` (top of the 1080×1620 crop), `"pulse_t": null` for runs without a pulse, `"y_range"` (plot ±°), `"min_len"`, `"upright_cy"`, `"balance_label"`, `"still_t"`, `"poster_t"`.
Scenario 1 config used for `model_compare.mp4`: left = 35302 (linearized, start 1.47, crop_y 120), right = 35306 (nonlinear, start 0.20), y_range 10, min_len 340.
EID config used for `compare.mp4` (5.5 V): left = 35316 (without EID, start 0.83, stop_plot 7.3), right = 35317 (with EID, start 0.27); start = pulse onset in the video − 7.0 s; crop_y 120, min_len 340. `"stop_plot"` hides the trace and readout after a loss of balance.

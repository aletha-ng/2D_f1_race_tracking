# 2D F1 Race Tracking for Race Replay
A 2D race replay tool built with Python that animates actual Formula 1 telemetry data 
using the OpenF1 API. Visualizes all 20 drivers moving around a circuit in real time, 
with team colors and driver labels.

## Demo
<img width="959" height="494" alt="Screenshot 2026-07-02 235357" src="https://github.com/user-attachments/assets/ad152e17-aeb1-4525-bbbf-3e470811562b" />


## Features
- Fetches live telemetry data from the OpenF1 API
- Animates all 20 drivers simultaneously across a circuit
- Team colors and driver acronym labels
- Play/Pause controls with per-lap replay

## Tech Stack
- Python, Pandas, NumPy, SciPy, Plotly
- OpenF1 REST API

## Setup

```bash
git clone https://github.com/yourname/f1_project
cd f1_project
python -m venv venv
venv\Scripts\activate      # Windows
pip install -r requirements.txt
python race_tracking_clean_lap.py
```

## Roadmap
- [ ] Lap selection UI (replay any lap)
- [ ] Full race multi-lap animation
- [ ] FastAPI + Next.js web deployment
- [ ] Road-width track visualization
- [ ] Zoom toggle button

## Data Source
[OpenF1 API](https://openf1.org) — free, open-source F1 telemetry data (2023+)

## Credits
Inspired by a similar F1 telemetry visualization project I came across online.
Built independently from scratch using the OpenF1 API.
<!-- TODO: add link to original project when found -->

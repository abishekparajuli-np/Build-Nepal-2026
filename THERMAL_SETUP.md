# Thermal Analysis - Quick Setup Guide

## What's Been Added

Your Build-Nepal-2026 repository now has complete thermal analysis with CWSI calculation integrated.

### New Files

```
backend/
├── processing/
│   ├── thermal.py              # Core thermal analysis with CWSI
│   ├── thermal_stream.py       # Real-time stream analyzer
│   └── thermal_ui.py           # Professional monitoring UI
├── thermal_monitor.py          # Main script to run
├── test_thermal.py            # Test script
├── THERMAL_ANALYSIS.md        # Detailed documentation
└── app.py                     # Updated with thermal API endpoints
```

### API Endpoints Added

- `POST /api/thermal/upload` - Upload thermal image
- `GET /api/thermal/{session_id}/analysis` - Get analysis results

## Quick Start

### 1. Setup Your Phone Thermal Stream

1. Install "USB Camera" app on Android
2. Enable IP camera server (three dots → settings)
3. Set FLV streaming, user: `admin`, password: `12345`
4. Press Connect
5. Note your stream URL (e.g., `http://192.168.1.90:8081/live.flv`)

### 2. Run Thermal Monitor

```bash
cd backend
python thermal_monitor.py --url "http://admin:12345@192.168.1.90:8081/live.flv"
```

That's it! The UI will open showing:
- Live thermal feed
- Real-time CWSI calculation
- Stress level assessment
- Temperature statistics
- Historical trends

### 3. Controls

| Key | Action |
|-----|--------|
| **Click & Drag** | Select ROI (region of interest) |
| **R** | Reset session |
| **S** | Save analysis to CSV |
| **Q** | Quit |

### 4. Adjust Baselines (Optional)

If default baselines don't match your conditions:

```bash
python thermal_monitor.py \
    --url "http://admin:12345@192.168.1.90:8081/live.flv" \
    --t_wet 23.0 \
    --t_dry 38.0 \
    --output ./thermal_results
```

## CWSI Interpretation

| CWSI | Stress Level | What To Do |
|------|--------------|------------|
| 0.0-0.2 | 🟢 No Stress | Healthy, monitor normally |
| 0.2-0.4 | 🟡 Mild Stress | Monitor closely |
| 0.4-0.6 | 🟠 Moderate Stress | Irrigation recommended |
| 0.6-0.8 | 🔴 High Stress | Irrigate immediately |
| 0.8-1.0 | 🔴 Severe Stress | CRITICAL - Act now |

## Test Without Camera

```bash
cd backend
python test_thermal.py
```

This verifies the thermal analysis is working with synthetic data.

## Using with Flask API

The thermal analysis is already integrated with your Flask backend (`app.py`):

```bash
# Start Flask server
python app.py

# Upload thermal image
curl -X POST http://localhost:5001/api/thermal/upload \
     -F "file=@thermal_image.jpg"

# Get results
curl http://localhost:5001/api/thermal/{session_id}/analysis
```

## What It Does

1. **Reads your thermal stream** (the colored thermal image with temperature overlay)
2. **Converts colors to temperatures** (purple=cold, red=hot)
3. **Calculates CWSI** using the formula: `CWSI = (Tc - Tw) / (Td - Tw)`
4. **Shows stress level** with color-coded indicators
5. **Tracks trends** over time
6. **Exports data** to CSV for analysis

## Notes

- Works with the thermal display from your HikVision camera app
- No special hardware needed - just the video stream
- Temperature extraction from color is calibrated for thermal cameras
- ROI selection lets you focus on specific plant areas
- All calculations happen in real-time

## Support

- Full docs: `backend/THERMAL_ANALYSIS.md`
- Test script: `backend/test_thermal.py`
- Main script: `backend/thermal_monitor.py`

---

**You're all set! Just run the thermal_monitor.py script with your stream URL.** 🚀

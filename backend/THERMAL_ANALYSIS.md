# Thermal Analysis for Plant Stress Monitoring

## Overview

FarmWatch includes comprehensive thermal analysis capabilities for monitoring plant water stress using the **Crop Water Stress Index (CWSI)** and other thermal indices. This module supports real-time streaming thermal cameras (like HikVision thermal cams) as well as static thermal image analysis.

## Features

### Core Capabilities
- **Real-time CWSI Calculation**: Continuous water stress monitoring from thermal streams
- **ROI Selection**: Target specific canopy regions for precise analysis
- **Multiple Thermal Indices**: CWSI, Ig Index, CATD
- **Historical Trend Analysis**: Track stress levels over time
- **Session Statistics**: Min/max/average tracking across monitoring sessions
- **Professional UI**: Clean, informative real-time display

### Supported Hardware
- HikVision thermal cameras (via USB Camera app streaming)
- FLIR thermal cameras (with radiometric data)
- Generic thermal cameras with RGB thermal display
- USB thermal cameras
- Standard webcams (for testing with pseudo-thermal conversion)

## Quick Start

### 1. Setup Thermal Camera Stream

#### HikVision Thermal Camera (Phone Streaming)

1. **Install USB Camera App** on Android (from Play Store)
2. **Enable Video Streaming**:
   - Open app settings (three dots, top right)
   - Enable "IP camera server"
   - Configure FLV streaming
   - Set credentials (e.g., user: `admin`, password: `12345`)
3. **Press Connect** in the app
4. **Note the Stream URL** (e.g., `http://192.168.1.90:8081/live.flv`)

### 2. Install Dependencies

```bash
cd backend
pip install opencv-python numpy requests
```

### 3. Run Thermal Monitor

```bash
python thermal_monitor.py --url "http://admin:12345@192.168.1.90:8081/live.flv"
```

**With custom baselines:**
```bash
python thermal_monitor.py \
    --url "http://admin:12345@192.168.1.90:8081/live.flv" \
    --t_wet 23.0 \
    --t_dry 38.0 \
    --output ./thermal_results
```

**Using webcam for testing:**
```bash
python thermal_monitor.py --url 0
```

## Thermal Indices

### CWSI (Crop Water Stress Index)

**Formula:**
```
CWSI = (Tc - Tw) / (Td - Tw)
```

Where:
- `Tc` = Canopy temperature (measured)
- `Tw` = Wet baseline (well-watered reference, default 25°C)
- `Td` = Dry baseline (water-stressed reference, default 35°C)

**Interpretation:**

| CWSI Range | Stress Level | Description | Action Required |
|------------|--------------|-------------|-----------------|
| 0.0 - 0.2 | **No Stress** | Healthy, well-watered | Monitor normally |
| 0.2 - 0.4 | **Mild Stress** | Slight water deficit | Monitor closely |
| 0.4 - 0.6 | **Moderate Stress** | Canopy warming | Irrigation recommended |
| 0.6 - 0.8 | **High Stress** | Significant deficit | Irrigate immediately |
| 0.8 - 1.0 | **Severe Stress** | Crop damage likely | CRITICAL - Act now |

### Ig Index (Temperature Variability)

**Formula:**
```
Ig = σ(T) / T_mean
```

Where:
- `σ(T)` = Standard deviation of temperature
- `T_mean` = Mean temperature

Higher Ig indicates more temperature heterogeneity, potentially revealing:
- Uneven water stress distribution
- Canopy structure irregularities
- Disease or pest hotspots

### CATD (Canopy-Air Temperature Difference)

**Formula:**
```
CATD = Tc - Ta
```

Where:
- `Tc` = Canopy temperature
- `Ta` = Ambient air temperature

**Interpretation:**
- **Negative values**: Transpirational cooling (healthy plants)
- **Positive values**: Reduced transpiration (water stress)

## API Reference

### ThermalAnalyzer

For static thermal image analysis:

```python
from processing.thermal import ThermalAnalyzer

analyzer = ThermalAnalyzer(
    t_min=20.0,
    t_max=45.0,
    t_wet=25.0,
    t_dry=35.0
)

# Analyze single image
results = analyzer.analyze("thermal_image.jpg")

# Analyze with ROI
results = analyzer.analyze_frame(
    frame,
    roi=(x1, y1, x2, y2),
    t_air=28.5  # Optional ambient temp
)

print(f"CWSI: {results['indices']['cwsi']:.4f}")
print(f"Stress: {results['stress']['level']}")
```

### ThermalStreamAnalyzer

For real-time stream analysis:

```python
from processing.thermal_stream import (
    ThermalStreamAnalyzer,
    StreamConfig
)

# Configure
config = StreamConfig(
    t_min=20.0,
    t_max=45.0,
    t_wet=25.0,
    t_dry=35.0,
    history_size=60
)

# Initialize
analyzer = ThermalStreamAnalyzer(config)

# Analyze frame
cap = cv2.VideoCapture(stream_url)
ret, frame = cap.read()

analysis = analyzer.analyze_frame(frame, roi=(x1, y1, x2, y2))

print(f"Canopy temp: {analysis.canopy_temp:.2f}°C")
print(f"CWSI: {analysis.cwsi:.4f}")
print(f"Stress: {analysis.stress_level}")

# Get session statistics
stats = analyzer.get_statistics()
print(f"Avg CWSI: {stats['avg_cwsi']:.4f}")

# Export history
analyzer.export_history_csv("analysis.csv")
```

## UI Controls

When running the thermal monitor:

| Key | Action |
|-----|--------|
| **Mouse Click & Drag** | Select Region of Interest (ROI) |
| **R** | Reset session and clear ROI |
| **S** | Save current analysis to CSV |
| **Q** | Quit application |

## Configuration Options

### Command Line Arguments

```bash
python thermal_monitor.py \
    --url "STREAM_URL" \
    --output ./results \
    --t_min 20.0 \
    --t_max 45.0 \
    --t_wet 25.0 \
    --t_dry 35.0 \
    --history_size 60
```

| Parameter | Default | Description |
|-----------|---------|-------------|
| `--url` | (required) | Camera stream URL or device ID |
| `--output` | None | Output directory for CSV exports |
| `--t_min` | 20.0 | Minimum temperature scale (°C) |
| `--t_max` | 45.0 | Maximum temperature scale (°C) |
| `--t_wet` | 25.0 | Wet baseline - well-watered (°C) |
| `--t_dry` | 35.0 | Dry baseline - stressed (°C) |
| `--history_size` | 60 | Number of frames to track |

### Baseline Calibration

For accurate CWSI, calibrate baselines to your specific conditions:

#### Wet Baseline (Tw)
1. Measure well-watered reference plants
2. Take thermal readings shortly after irrigation
3. Use the canopy temperature as `t_wet`

#### Dry Baseline (Td)
1. Measure non-transpiring reference (e.g., dry leaf)
2. Or measure visibly stressed plants
3. Use the canopy temperature as `t_dry`

**Example for tomatoes in greenhouse:**
```bash
--t_wet 22.0 --t_dry 36.0
```

**Example for wheat in field:**
```bash
--t_wet 24.0 --t_dry 38.0
```

## Integration with Flask API

The thermal analysis is integrated into the FarmWatch backend API:

### Upload Thermal Image

```bash
curl -X POST http://localhost:5001/api/thermal/upload \
     -F "file=@thermal_image.jpg"
```

Response:
```json
{
  "message": "Thermal upload successful",
  "session_id": "abc123..."
}
```

### Get Analysis Results

```bash
curl http://localhost:5001/api/thermal/{session_id}/analysis
```

Response:
```json
{
  "metrics": {
    "t_min": 22.5,
    "t_max": 36.2,
    "t_mean": 28.4,
    "t_std": 2.3,
    "cwsi": 0.34,
    "ig_index": 0.081
  },
  "stress": {
    "level": "MILD STRESS",
    "color_rgb": [250, 204, 21],
    "action": "Monitor closely",
    "irrigation_needed": false
  },
  "hotspots_count": 3
}
```

## Output Files

### CSV Export Format

When you press 'S' or at session end, analysis is exported to CSV:

```csv
frame,timestamp,cwsi,ig_index,canopy_temp,temp_mean,temp_min,temp_max,temp_std,roi_temp_mean,stress_level
1,0.00,0.3200,0.0821,28.40,28.10,22.50,34.80,2.31,28.40,MILD STRESS
2,1.00,0.3180,0.0819,28.38,28.05,22.45,34.75,2.29,28.38,MILD STRESS
...
```

## Scientific Background

### Physiological Basis

Plant water stress affects:
1. **Stomatal Conductance**: Water-stressed plants close stomata to conserve water
2. **Transpiration**: Reduced transpiration means less evaporative cooling
3. **Canopy Temperature**: Stressed plants become warmer than well-watered plants

### CWSI Advantages

- **Non-invasive**: No contact with plants required
- **Real-time**: Instant feedback on stress levels
- **Spatial**: Identify stress patterns across fields
- **Early Detection**: Detect stress before visible symptoms

### Limitations

- **Environmental Dependence**: Affected by solar radiation, wind, humidity
- **Baseline Requirements**: Needs proper wet/dry reference calibration
- **RGB Cameras**: Pseudo-thermal conversion less accurate than true thermal sensors
- **Time of Day**: Best measurements during stable midday conditions

## Best Practices

### Measurement Timing
- **Ideal**: 11 AM - 2 PM (solar noon period)
- **Avoid**: Early morning, late evening, or cloudy conditions
- **Consistency**: Same time daily for trend analysis

### Camera Positioning
- **Height**: 1-2 meters above canopy
- **Angle**: 30-45° oblique or nadir (top-down)
- **Distance**: 2-5 meters from target plants
- **Stability**: Minimize movement/vibration

### ROI Selection
- **Target**: Select representative canopy area
- **Avoid**: Soil, shadows, non-plant material
- **Size**: Enough pixels for statistical significance (>100 pixels)
- **Consistency**: Use same ROI location for trend tracking

### Baseline Updates
- **Frequency**: Weekly or with changing weather
- **Conditions**: Calibrate under typical growth conditions
- **Documentation**: Record baseline values and conditions

## Troubleshooting

### Camera Connection Issues

**Problem**: "Failed to open stream"

**Solutions:**
- Check stream URL format: `http://user:pass@ip:port/path`
- Verify camera is streaming (check in browser)
- Ensure network connectivity
- Try different streaming protocols (FLV, MJPEG, RTSP)

### Inaccurate CWSI Values

**Problem**: CWSI always near 0 or 1

**Solutions:**
- Recalibrate `t_wet` and `t_dry` baselines
- Check temperature scale (`t_min`, `t_max`) matches camera
- Verify camera is showing actual thermal data (not just RGB)
- Ensure ROI is on plant canopy, not background

### Poor Performance

**Problem**: Low FPS or lag

**Solutions:**
- Reduce stream resolution in camera settings
- Decrease `history_size` parameter
- Close other applications
- Use wired network connection (not WiFi)

## References

1. **Jackson, R. D., et al. (1981).** "Canopy temperature as a crop water stress indicator." Water Resources Research, 17(4), 1133-1138.

2. **Idso, S. B., et al. (1981).** "Normalizing the stress-degree-day parameter for environmental variability." Agricultural Meteorology, 24, 45-55.

3. **Jones, H. G. (2004).** "Irrigation scheduling: advantages and pitfalls of plant-based methods." Journal of Experimental Botany, 55(407), 2427-2436.

4. **Maes, W. H., & Steppe, K. (2012).** "Estimating evapotranspiration and drought stress with ground-based thermal remote sensing in agriculture: a review." Journal of Experimental Botany, 63(13), 4671-4712.

## License

This thermal analysis module is part of FarmWatch and is licensed under the MIT License.

## Support

For issues, questions, or contributions:
- GitHub Issues: [Build-Nepal-2026 Issues](https://github.com/BuildNepal-2026/FarmWatch/issues)
- Documentation: This file
- Example code: See `thermal_monitor.py` and test scripts

---

**Note**: For best results with actual thermal cameras (FLIR, etc.), install the optional `flirimageextractor` package:

```bash
pip install flirimageextractor
```

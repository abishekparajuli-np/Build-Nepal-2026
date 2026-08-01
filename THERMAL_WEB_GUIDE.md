# Thermal Monitor - Web Interface Guide

## Quick Start

### 1. Start the Flask Server

```bash
cd backend
python app.py
```

Server will start on: `http://localhost:5001`

### 2. Open Thermal Monitor

Open your browser and go to:
```
http://localhost:5001/thermal-monitor
```

### 3. Configure and Start

1. **Enter Stream URL**: 
   ```
   http://admin:12345@192.168.1.90:8081/live.flv
   ```

2. **Set Baselines** (optional):
   - Wet Baseline: 25.0°C (well-watered)
   - Dry Baseline: 35.0°C (water-stressed)

3. **Click "Start Stream"**

That's it! The thermal analysis will start streaming in your browser.

## Features

### Live Monitoring
- ✅ Real-time CWSI calculation
- ✅ Temperature statistics
- ✅ Stress level indicators
- ✅ FPS counter
- ✅ Frame count

### Controls
- 📊 **Export CSV**: Download analysis data
- 🎯 **Reset ROI**: Clear region of interest
- ⏹️ **Stop Stream**: Stop monitoring

### Display
The video stream shows:
- Live thermal feed
- Temperature overlays
- CWSI visualization
- Stress indicators
- ROI selection (if set)

## API Endpoints

All endpoints are integrated into the Flask app:

### Start Stream
```bash
POST /api/thermal-stream/start
Content-Type: application/json

{
  "stream_url": "http://admin:12345@192.168.1.90:8081/live.flv",
  "t_wet": 25.0,
  "t_dry": 35.0
}
```

### Get Statistics
```bash
GET /api/thermal-stream/{stream_id}/stats
```

Returns:
```json
{
  "stats": {
    "frames_analyzed": 120,
    "fps": 10.5,
    "avg_cwsi": 0.3456,
    "min_cwsi": 0.2100,
    "max_cwsi": 0.4800
  },
  "latest": {
    "canopy_temp": 28.5,
    "cwsi": 0.35,
    "stress_level": "MILD STRESS"
  }
}
```

### Export Data
```bash
GET /api/thermal-stream/{stream_id}/export
```

Downloads CSV file with all analysis data.

### Stop Stream
```bash
POST /api/thermal-stream/{stream_id}/stop
```

### Video Stream
```bash
GET /api/thermal-stream/{stream_id}/video
```

Returns MJPEG stream with thermal analysis overlay.

## Integration with Frontend

### Direct Link
Add a link to your main frontend:

```html
<a href="http://localhost:5001/thermal-monitor">
  🌡️ Thermal Monitor
</a>
```

### Iframe Integration
Embed in your frontend:

```html
<iframe 
  src="http://localhost:5001/thermal-monitor" 
  width="100%" 
  height="800px"
  frameborder="0">
</iframe>
```

### Custom Frontend
Use the API endpoints to build your own UI:

```javascript
// Start stream
const response = await fetch('/api/thermal-stream/start', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    stream_url: 'YOUR_STREAM_URL',
    t_wet: 25.0,
    t_dry: 35.0
  })
});

const { stream_id } = await response.json();

// Display video
document.getElementById('video').src = 
  `/api/thermal-stream/${stream_id}/video`;

// Poll for stats
setInterval(async () => {
  const stats = await fetch(`/api/thermal-stream/${stream_id}/stats`)
    .then(r => r.json());
  
  console.log('CWSI:', stats.latest.cwsi);
  console.log('Stress:', stats.latest.stress_level);
}, 1000);
```

## File Structure

```
backend/
├── app.py                          # Flask app with thermal endpoints
├── templates/
│   └── thermal_monitor.html        # Web interface
├── processing/
│   ├── thermal.py                  # Core thermal analysis
│   ├── thermal_stream.py           # Stream analyzer
│   └── thermal_ui.py               # UI rendering
└── thermal_monitor.py              # Standalone script (optional)
```

## Usage Examples

### Example 1: Basic Monitoring
1. Start Flask: `python app.py`
2. Open: `http://localhost:5001/thermal-monitor`
3. Enter stream URL and click Start
4. Monitor CWSI in real-time

### Example 2: Export Data
1. Start monitoring as above
2. Let it run for a few minutes
3. Click "Export CSV"
4. Analyze data in Excel/Python

### Example 3: API Integration
```python
import requests

# Start stream
r = requests.post('http://localhost:5001/api/thermal-stream/start', json={
    'stream_url': 'YOUR_URL',
    't_wet': 25.0,
    't_dry': 35.0
})
stream_id = r.json()['stream_id']

# Get stats
stats = requests.get(f'http://localhost:5001/api/thermal-stream/{stream_id}/stats').json()
print(f"Current CWSI: {stats['latest']['cwsi']}")

# Export data
csv_data = requests.get(f'http://localhost:5001/api/thermal-stream/{stream_id}/export').content
with open('thermal_data.csv', 'wb') as f:
    f.write(csv_data)

# Stop
requests.post(f'http://localhost:5001/api/thermal-stream/{stream_id}/stop')
```

## Troubleshooting

### Stream Won't Start
- Check stream URL is correct
- Verify camera is streaming (test in VLC or browser)
- Check network connectivity
- Look at Flask console for error messages

### No Video Displayed
- Check browser console for errors
- Try refreshing the page
- Verify stream_id is valid
- Check Flask is running with `threaded=True`

### Stats Not Updating
- Check browser console
- Verify stream is active
- Refresh the page
- Check network tab for failed requests

## Notes

- Stream processing is done server-side
- Multiple users can monitor different streams
- Each stream session has a unique ID
- Data is stored in memory (cleared on stop)
- CSV export available anytime during monitoring

---

**You can now access thermal monitoring directly from your web browser!** 🎉

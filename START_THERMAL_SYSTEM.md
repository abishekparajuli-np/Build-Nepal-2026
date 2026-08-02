# 🚀 Quick Start Guide - Thermal Monitoring System

## Prerequisites

Make sure you have:
- Python 3.8+ with pip
- Node.js 16+ with npm
- (Optional) Thermal camera for live streaming

## Step 1: Start Backend Server

```bash
cd backend
python app.py
```

You should see:
```
Starting KOSERO API server on http://0.0.0.0:5001
```

**Backend runs on**: `http://localhost:5001`

## Step 2: Start Frontend

Open a NEW terminal:

```bash
cd frontend
npm run dev
```

You should see:
```
  VITE v5.x.x  ready in xxx ms

  ➜  Local:   http://localhost:5173/
```

**Frontend runs on**: `http://localhost:5173`

## Step 3: Test Upload Mode (No Camera Needed)

1. Open browser: `http://localhost:5173/thermal`
2. Click "📁 Upload Thermal"
3. Upload any thermal image (or use sample from `backend/processed/`)
4. Wait for analysis
5. Click "🎯 Interactive Mode"
6. Draw ROI by clicking and dragging on image
7. See real-time CWSI analysis!

## Step 4: Test Live Stream Mode (Requires Camera)

1. Open browser: `http://localhost:5173/thermal/stream`
2. Enter your camera URL:
   - **HikVision**: `http://admin:password@192.168.1.90:8081/live.flv`
   - **FLIR RTSP**: `rtsp://192.168.1.100:554/stream`
   - **USB Camera**: `0` or `/dev/video0`
3. Adjust baselines if needed:
   - T_wet: `25.0°C` (healthy crop)
   - T_dry: `35.0°C` (stressed crop)
4. Click "🎥 Start Live Stream"
5. Watch real-time CWSI monitoring!
6. Click "⏹️ Stop Stream" when done

## 🎯 Features to Demo

### Interactive Upload Mode
✅ ROI selection (click & drag)
✅ CWSI gauge with stress colors
✅ Temperature statistics table
✅ 5-level stress ladder
✅ Formula display
✅ Hotspot detection

### Live Streaming Mode
✅ Real-time video feed
✅ Live CWSI computation (updates every second)
✅ Stress level monitoring
✅ Session statistics (FPS, frames analyzed)
✅ Min/Max/Avg CWSI tracking

## 🐛 Troubleshooting

### Backend won't start
```bash
# Install missing dependencies
cd backend
pip install flask flask-cors opencv-python numpy pillow groq
```

### Frontend won't start
```bash
# Install missing dependencies
cd frontend
npm install
```

### "CORS error" in browser console
- Make sure backend is running on port 5001
- Check `backend/app.py` has `CORS(app)` enabled

### Live stream "Failed to start"
- **Check camera is powered on and connected**
- **Ping camera IP**: `ping 192.168.1.90`
- **Test camera URL in VLC** first
- **Check firewall** allows connection to camera port

### Video shows but no analysis
- Check backend terminal for errors
- Ensure OpenCV can decode your camera format
- Try different stream URL format (RTSP vs HTTP-FLV)

## 📹 Testing Without Physical Camera

### Option 1: Use Upload Mode
- Just use `/thermal` page
- Upload test thermal images
- Show interactive features

### Option 2: Use Video File as Stream
```bash
# Install ffmpeg
sudo apt install ffmpeg

# Stream a video file
ffmpeg -re -i sample_thermal.mp4 -f flv rtmp://localhost/live/test

# Then use: rtmp://localhost/live/test as stream URL
```

### Option 3: Demo Mode
- Show upload mode for analysis
- Show live stream page UI
- Explain how it works with real camera
- Show the beautiful dashboard interface!

## 📊 System Status Checks

### Check Backend Health
```bash
curl http://localhost:5001/
```

### Check Thermal Upload Endpoint
```bash
curl http://localhost:5001/api/thermal/upload
```

### Check Stream Endpoints
```bash
curl http://localhost:5001/api/thermal-stream/start
```

## 🎉 You're Ready!

**Access the system:**
- Main Landing: `http://localhost:5173/`
- Upload Thermal: `http://localhost:5173/thermal`
- Live Stream: `http://localhost:5173/thermal/stream`

**Both modes work independently:**
1. **Upload Mode** - Works immediately, no camera needed
2. **Stream Mode** - Needs thermal camera connection

**For Build Nepal 2026 demo, you can:**
- Show upload mode with sample images ✅
- Show live stream UI and explain functionality ✅
- Connect real camera if available ✅

Enjoy your thermal monitoring system! 🌡️🚀

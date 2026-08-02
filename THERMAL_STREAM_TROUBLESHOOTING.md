# Thermal Stream Troubleshooting Guide

## Issue: Stream not displaying in web interface

### Changes Made:

1. **Added missing `thermal_streams` dictionary** in `backend/app.py`
   - This was causing the stream endpoints to fail

2. **Updated default camera IP** to `172.18.0.60:8081`

3. **Improved error handling** in frontend with console logging

4. **Theme matching** - Updated thermal monitor page to match app theme

### To Fix the Stream Issue:

#### Step 1: Check if Backend is Running

```bash
# Check if backend is accessible
curl http://localhost:5001/api/thermal/monitor

# Or check if it's running in Docker
docker ps | grep backend
```

#### Step 2: Start the Backend (if not running)

**Option A: Using Docker (Recommended)**
```bash
cd /home/abishek/Build-Nepal-2026
docker-compose up -d backend
# or
docker-compose up backend
```

**Option B: Direct Python (requires dependencies)**
```bash
cd /home/abishek/Build-Nepal-2026/backend
pip install flask flask-cors opencv-python numpy
python3 app.py
```

#### Step 3: Test the Thermal Stream API

```bash
# Start a stream
curl -X POST http://localhost:5001/api/thermal-stream/start \
  -H "Content-Type: application/json" \
  -d '{
    "stream_url": "http://admin:12345@172.18.0.60:8081/live.flv",
    "t_wet": 25.0,
    "t_dry": 35.0
  }'

# This should return a stream_id
# Then test the video endpoint:
# http://localhost:5001/api/thermal-stream/<stream_id>/video
```

#### Step 4: Check Browser Console

Open browser DevTools (F12) and check:
- Console for error messages
- Network tab to see if requests are being made
- Look for CORS errors or 404 responses

### Common Issues:

1. **Backend not running**
   - Solution: Start backend using Docker or Python

2. **CORS errors**
   - Check that CORS_ORIGINS in backend/config.py includes your frontend URL
   - Verify CORS headers are set properly

3. **Camera not accessible**
   - Verify camera IP: `172.18.0.60:8081`
   - Check camera credentials
   - Test FLV stream: `http://172.18.0.60:8081/live.flv`

4. **Missing Python modules**
   - Solution: Install required packages (opencv-python, numpy, flask, etc.)

### Network Architecture:

```
Browser (Frontend)
  ↓ HTTP request
localhost:5001 (Backend API)
  ↓ FLV stream capture
172.18.0.60:8081 (Camera in Docker network)
```

### Debug the Frontend:

Check the browser console after clicking "START LIVE STREAM". You should see:
- "Stream loaded successfully" - if working
- "Stream error:" - if failing
- Network requests to `/api/thermal-stream/start` and `/api/thermal-stream/<id>/video`

### Required Python Modules:

The backend requires these modules to be installed:
```
flask
flask-cors
opencv-python
numpy
pillow
```

Install with:
```bash
pip install flask flask-cors opencv-python numpy pillow
```

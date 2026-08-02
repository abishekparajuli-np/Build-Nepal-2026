# Fixing "Failed to generate report" Error

## ✅ Changes Made

The report system has been updated with:
1. **Better error logging** - Now shows exactly what's failing
2. **Absolute template paths** - Fixed path resolution issues
3. **Validation checks** - Verifies files exist before generating
4. **Side-by-side gallery view** - Added to MapView.jsx

## 🔧 To Fix the Error

### Step 1: Restart the Backend Server

The backend needs to be restarted to pick up the code changes.

**If running manually:**
```bash
# Stop the current server (Ctrl+C)
cd /home/abishek/Build-Nepal-2026/backend
python app.py
```

**If running as a service:**
```bash
# Restart the service
sudo systemctl restart kosero-backend
```

### Step 2: Check the Logs

After restarting, the logs will now show detailed information:
```
Starting report generation for session: xxx
Loading VARI summary from: /path/to/summary.json
Found X original frames, Y heatmaps
Prepared Z frame comparisons
Template directory: /path/to/templates
Initializing report generator...
Generating report...
Report generated successfully: XXXXX bytes
Report type: HTML
```

If there's an error, you'll see exactly what failed.

### Step 3: Test the Report

Navigate to: `http://localhost:5001/api/video/<session-id>/report`

Where `<session-id>` is one from your processed directory:
```bash
ls backend/processed/
```

Example:
```
http://localhost:5001/api/video/0690db6e-e163-456f-95b9-574543cee6c7/report
```

## 🐛 Common Issues & Solutions

### Issue: "Template directory not found"
**Solution**: The template path is now absolute, but check:
```bash
ls -la /home/abishek/Build-Nepal-2026/backend/templates/farmer_report.html
```

### Issue: "VARI summary not found"
**Solution**: Wait for video processing to complete first
```bash
# Check if processing is done
ls backend/processed/<session-id>/vari/vari_summary.json
```

### Issue: Still getting generic error
**Solution**: Check Python logs for the detailed error:
```bash
# If logs are going to stdout
tail -f backend/app.log

# Or check terminal where server is running
```

## ✅ What the Report Contains Now

When working, the report will show:

1. **Executive Summary** - Health scores and metrics
2. **Health Assessment** - Plain language interpretation
3. **Field Maps** - Representative VARI heatmap  
4. **Frame-by-Frame Comparisons** - Up to 5 original vs analyzed frames side-by-side
5. **Action Plan** - Prioritized recommendations
6. **Technical Data** - VARI measurements explained
7. **Educational Content** - Understanding the technology

## 🖼️ Gallery Comparison Feature

The heatmap gallery now has a **"Show Original"** toggle button:
- Click it to see original frames next to heatmaps
- Works in both thumbnail grid and full-size view
- Shows "ORIGINAL" vs "ANALYZED" labels

## 📝 Quick Test Checklist

- [ ] Backend server restarted
- [ ] No errors in logs on startup
- [ ] Session ID exists in `backend/processed/`
- [ ] VARI summary exists for that session
- [ ] Report URL returns HTML (not error JSON)
- [ ] Gallery shows "Show Original" button
- [ ] Clicking button shows side-by-side view

## 🚀 Next Steps If Still Failing

1. **Copy the error from logs** - Look for the detailed log messages
2. **Check template exists**:
   ```bash
   cat /home/abishek/Build-Nepal-2026/backend/templates/farmer_report.html | head -5
   ```
3. **Verify imports work**:
   ```bash
   cd /home/abishek/Build-Nepal-2026/backend
   python -c "from processing.report import ReportGenerator; print('OK')"
   ```
4. **Test with test script**:
   ```bash
   cd /home/abishek/Build-Nepal-2026/backend
   python test_report.py
   ```

## 📞 Debug Commands

```bash
# Check if template exists
ls -la backend/templates/farmer_report.html

# Check if processed sessions exist
ls backend/processed/

# Check if VARI data exists for a session
ls backend/processed/0690db6e-e163-456f-95b9-574543cee6c7/vari/

# Test report generation
cd backend && python test_report.py

# Check backend logs
tail -50 backend/app.log  # or wherever logs are

# Test API endpoint (with backend running)
curl http://localhost:5001/api/video/0690db6e-e163-456f-95b9-574543cee6c7/report
```

---

**The most likely fix**: Just restart the backend server to load the updated code!

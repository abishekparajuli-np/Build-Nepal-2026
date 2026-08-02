# Installing KOSERO Report System

## Current Status ✅

The report system is **fully functional** and generates HTML reports that can be:
- Viewed in any web browser
- Printed to PDF from the browser (File → Print → Save as PDF)
- Downloaded and shared

## Optional: PDF Generation

For direct PDF generation (instead of HTML), install WeasyPrint:

### Ubuntu/Debian
```bash
# Install system dependencies
sudo apt-get update
sudo apt-get install -y \
    python3-pip \
    python3-cffi \
    python3-brotli \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf2.0-0 \
    libffi-dev \
    shared-mime-info

# Install WeasyPrint
pip install weasyprint
```

### macOS
```bash
# Install dependencies via Homebrew
brew install python cairo pango gdk-pixbuf libffi

# Install WeasyPrint
pip install weasyprint
```

### Testing

Run the test script to verify everything works:
```bash
cd backend
python test_report.py
```

You should see:
```
✅ All tests passed! Report generation system is working.
```

## How It Works

### Without WeasyPrint (Current)
- Reports generate as HTML files
- Can be opened in any browser
- Users can print to PDF from browser
- All styling and images included via base64 encoding

### With WeasyPrint (Optional)
- Reports generate as native PDF files
- Better for archiving and printing
- Professional PDF metadata

## Features Working Now

✅ **Farmer-friendly reports** with plain language
✅ **Health status interpretation** (Excellent → Critical)
✅ **Frame-by-frame comparisons** (Original vs Analyzed)
✅ **Visual heatmaps** embedded in report
✅ **Prioritized recommendations** (High/Medium/Low)
✅ **Technical data** with explanations
✅ **Educational content** about VARI and CWSI
✅ **Base64 image embedding** (works without file paths)

## API Usage

### Generate Report
```bash
GET /api/video/<session_id>/report
```

### From Frontend
```javascript
// Download button
<button onClick={() => window.open(`/api/video/${sessionId}/report`, '_blank')}>
  📄 Download Farmer Report
</button>
```

### From Command Line
```bash
# Generate report for a session
curl http://localhost:5001/api/video/abc123/report -o report.html

# Open in browser
xdg-open report.html  # Linux
open report.html      # macOS
start report.html     # Windows
```

## Report Structure

1. **Executive Summary** - Health score, coverage, frame count
2. **Health Assessment** - Status badge with interpretation
3. **Visual Maps** - Representative VARI heatmap
4. **Frame Comparisons** - 5 side-by-side original vs analyzed frames
5. **Action Plan** - Prioritized recommendations
6. **Technical Data** - VARI and CWSI measurements with explanations
7. **Educational Content** - Understanding VARI, CWSI, best practices

## Customization

### Change Number of Frame Comparisons

Edit `backend/app.py`, line ~580:
```python
step = max(1, len(original_frames) // 5)  # Change 5 to desired number
```

### Modify Health Thresholds

Edit `backend/processing/report.py`:
```python
def interpret_vari_score(vari: float):
    if vari >= 0.4:  # Adjust threshold
        return {"status": "Excellent", ...}
```

### Update Report Styling

Edit `backend/templates/farmer_report.html` CSS section

## Troubleshooting

### "Failed to generate report"
**Solution**: Check backend logs. Most likely:
- VARI summary JSON missing (wait for processing)
- Template file missing
- Frames directory missing

### Images Not Showing
**Solution**: Report uses base64 encoding, so images are embedded. If missing:
- Check frame extraction completed
- Check heatmap generation completed
- Verify file permissions

### Report Opens as Download Instead of View
**Solution**: This is normal for HTML reports. Either:
- Save and open the .html file in browser
- Install WeasyPrint for native PDF generation

## Performance Notes

- **Report generation**: 2-5 seconds per report
- **File size**: 500KB - 5MB depending on frame count
- **Base64 encoding**: Adds ~33% to image sizes but ensures portability

## Next Steps

1. **Try it out**: Upload a video and generate a report
2. **Optional**: Install WeasyPrint for PDF output
3. **Share with farmers**: Get feedback on clarity and usefulness
4. **Customize**: Adjust thresholds and styling for your use case

---

**Note**: The HTML report format works perfectly for the hackathon demo and real-world use. PDF generation is purely optional for convenience.

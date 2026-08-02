# 📄 KOSERO Farmer-Friendly Report System

## Overview

KOSERO now generates comprehensive, easy-to-understand PDF reports specifically designed for farmers. These reports translate complex technical data into actionable insights with clear explanations and visual aids.

## Key Features

### 🎯 Farmer-Focused Design
- **Plain Language**: Technical terms explained in simple, everyday language
- **Visual Priority**: Large, clear maps and charts with color-coded health indicators
- **Actionable Recommendations**: Specific steps farmers should take, prioritized by urgency
- **Educational Content**: Built-in explanations of VARI, CWSI, and other metrics

### 📊 Report Sections

1. **Executive Summary**
   - Overall health score (0-100 scale)
   - Vegetation coverage percentage
   - Number of frames analyzed
   
2. **Health Status Interpretation**
   - Color-coded status badge (Excellent, Good, Fair, Poor, Critical)
   - Plain-language description of field condition
   - Immediate action recommendations

3. **Visual Field Maps**
   - VARI vegetation health heatmap
   - Thermal water stress map (if available)
   - Color legend for easy interpretation
   - Instructions on how to read the maps

4. **Personalized Action Plan**
   - Priority-sorted recommendations (High, Medium, Low)
   - Specific actions for crop health, water management, and coverage
   - Detailed explanations for each recommendation
   - Timeline for when to take action

5. **Technical Measurements**
   - VARI statistics with explanations
   - CWSI water stress data (if thermal analysis available)
   - Progress tracking metrics
   - Comparison benchmarks

6. **Educational Content**
   - "What is VARI?" section
   - "What is CWSI?" section
   - Monitoring frequency recommendations
   - Best practices for field management

## How It Works

### Backend Processing

The report generation system uses:
- **Python Module**: `backend/processing/report.py`
- **HTML Template**: `backend/templates/farmer_report.html`
- **PDF Engine**: WeasyPrint for HTML-to-PDF conversion

### Data Interpretation Engine

```python
# Automatic VARI score interpretation
VARI >= 0.4  → Excellent (Continue current practices)
VARI >= 0.2  → Good (Maintain schedule)
VARI >= 0.0  → Fair (Check for issues)
VARI >= -0.2 → Poor (Immediate attention needed)
VARI < -0.2  → Critical (Urgent intervention)

# CWSI water stress interpretation
CWSI <= 0.2  → Well Watered
CWSI <= 0.4  → Mild Stress
CWSI <= 0.6  → Moderate Stress
CWSI > 0.6   → Severe Stress
```

### Recommendation Generation

The system automatically generates recommendations based on:
- VARI average and variance
- Vegetation coverage ratio
- CWSI water stress index
- Number and location of hot spots
- Historical comparison (future feature)

## API Endpoint

```
GET /api/video/<session_id>/report
```

**Response**: PDF file (downloadable)

**Example**:
```bash
curl http://localhost:5001/api/video/abc123/report -o field_report.pdf
```

## Frontend Integration

The Report page includes a "Download Farmer Report" button:

```javascript
const handleDownloadFarmerReport = () => {
  window.open(`/api/video/${fieldId}/report`, '_blank');
};
```

## Report Generation Flow

1. **User Uploads Video** → Video processing pipeline runs
2. **VARI Analysis Complete** → Summary JSON saved
3. **User Clicks "Download Report"** → Backend generates PDF
4. **Report Generator**:
   - Loads VARI summary JSON
   - Finds representative heatmap image
   - Loads thermal data (if available)
   - Interprets raw data into farmer-friendly insights
   - Generates prioritized recommendations
   - Renders HTML template with enriched data
   - Converts to professional PDF
5. **User Downloads PDF** → Report saved to device

## Customization

### Adding New Recommendations

Edit `backend/processing/report.py`:

```python
def generate_recommendations(vari_summary, thermal_data):
    recommendations = []
    
    # Add your custom logic
    if custom_condition:
        recommendations.append({
            "priority": "High",
            "category": "Custom Category",
            "icon": "🌱",
            "recommendation": "Your recommendation text",
            "details": "Detailed explanation"
        })
    
    return recommendations
```

### Modifying Report Layout

Edit `backend/templates/farmer_report.html`:
- HTML structure defines sections
- CSS in `<style>` controls appearance
- Jinja2 templates for dynamic content

### Changing Interpretation Thresholds

Edit the interpretation functions in `backend/processing/report.py`:

```python
def interpret_vari_score(vari: float) -> Dict[str, str]:
    # Modify thresholds here
    if vari >= 0.5:  # Changed from 0.4
        return {
            "status": "Excellent",
            # ...
        }
```

## Sample Report Content

### Executive Summary Example
```
Overall Health Score: 78/100
Vegetation Coverage: 82.5%
Frames Analyzed: 15 images

Status: Good
Your crops are healthy with good vegetation cover.
What to Do: Maintain regular watering and fertilization schedule.
```

### Recommendation Example
```
💧 Water Management [HIGH PRIORITY]
Water stress detected. Increase irrigation schedule.

Details: CWSI value of 0.52 indicates crops need more water. 
Irrigate within 24-48 hours. Focus on red zones in thermal map.
```

## Best Practices

### For Farmers
1. **Generate reports every 7-10 days** during growing season
2. **Compare reports over time** to track progress
3. **Act on HIGH priority items** within 24-48 hours
4. **Keep printed copies** for field reference
5. **Share with advisors** for professional consultation

### For Developers
1. **Keep language simple** - avoid jargon
2. **Prioritize visuals** over text
3. **Make recommendations specific** - not general advice
4. **Include context** - explain why, not just what
5. **Test with real farmers** - get feedback on clarity

## Dependencies

```bash
pip install weasyprint jinja2
```

WeasyPrint requires system libraries:
```bash
# Ubuntu/Debian
sudo apt-get install python3-cffi python3-brotli libpango-1.0-0 libpangoft2-1.0-0

# macOS
brew install python cairo pango gdk-pixbuf libffi
```

## Troubleshooting

### "Failed to generate report"
- Check WeasyPrint installation
- Verify template file exists at `backend/templates/farmer_report.html`
- Ensure VARI summary JSON exists

### Missing Images in PDF
- Verify image paths are absolute
- Use `file://` prefix for local images
- Check image file permissions

### Report Shows "No Data"
- Wait for video processing to complete
- Verify `vari_summary.json` exists in session directory
- Check logs for processing errors

## Future Enhancements

- [ ] Multi-language support (Nepali, Hindi, etc.)
- [ ] Historical trend comparison across multiple scans
- [ ] Weather data integration
- [ ] Crop-specific recommendations
- [ ] SMS/WhatsApp report delivery
- [ ] Voice narration for audio reports
- [ ] Soil health integration
- [ ] Yield prediction modeling

## Example Output

The generated PDF includes:
- **8-10 pages** of comprehensive analysis
- **Full-color** heatmaps and charts
- **Professional formatting** for printing
- **Page numbering** and headers
- **Contact information** for support

Perfect for:
- Field reference during inspections
- Sharing with agricultural extension officers
- Loan applications (crop health documentation)
- Insurance claims
- Record keeping for compliance

---

**Support**: For questions about report generation, contact the KOSERO team at support@kosero.com

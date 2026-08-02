"""
PDF Report generation module for KOSERO.
Generates comprehensive, farmer-friendly PDF reports with visual aids and actionable recommendations.
"""
import logging
import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import base64

from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger(__name__)


def encode_image_to_base64(image_path: str) -> str:
    """Convert image file to base64 data URI for embedding in HTML/PDF."""
    try:
        with open(image_path, 'rb') as f:
            image_data = f.read()
        ext = os.path.splitext(image_path)[1].lower()
        mime_type = 'image/png' if ext == '.png' else 'image/jpeg'
        b64_data = base64.b64encode(image_data).decode('utf-8')
        return f"data:{mime_type};base64,{b64_data}"
    except Exception as e:
        logger.error(f"Failed to encode image {image_path}: {e}")
        return ""


def interpret_vari_score(vari: float) -> Dict[str, str]:
    """Convert VARI score to farmer-friendly interpretation."""
    if vari >= 0.4:
        return {
            "status": "Excellent",
            "color": "#2ecc71",
            "description": "Your crops are very healthy with dense, green vegetation.",
            "action": "Continue current practices. This is optimal crop health."
        }
    elif vari >= 0.2:
        return {
            "status": "Good",
            "color": "#27ae60",
            "description": "Crops are healthy with good vegetation cover.",
            "action": "Maintain regular watering and fertilization schedule."
        }
    elif vari >= 0.0:
        return {
            "status": "Fair",
            "color": "#f39c12",
            "description": "Crops show moderate health. Some areas may need attention.",
            "action": "Check for water stress or nutrient deficiency. Consider targeted treatment."
        }
    elif vari >= -0.2:
        return {
            "status": "Poor",
            "color": "#e67e22",
            "description": "Crops are stressed. Immediate attention needed.",
            "action": "Inspect field for disease, pests, or irrigation issues. Apply treatment promptly."
        }
    else:
        return {
            "status": "Critical",
            "color": "#e74c3c",
            "description": "Severe crop stress detected. Urgent action required.",
            "action": "Immediate intervention needed. Check for disease outbreak, severe water stress, or pest infestation."
        }


def interpret_cwsi(cwsi: float) -> Dict[str, str]:
    """Convert CWSI (Crop Water Stress Index) to farmer-friendly interpretation."""
    if cwsi <= 0.2:
        return {
            "status": "Well Watered",
            "color": "#3498db",
            "description": "Crops have adequate water. No water stress detected.",
            "action": "Current irrigation schedule is sufficient."
        }
    elif cwsi <= 0.4:
        return {
            "status": "Mild Stress",
            "color": "#f39c12",
            "description": "Slight water stress beginning to appear.",
            "action": "Consider increasing irrigation frequency or duration slightly."
        }
    elif cwsi <= 0.6:
        return {
            "status": "Moderate Stress",
            "color": "#e67e22",
            "description": "Significant water stress affecting crop growth.",
            "action": "Increase irrigation immediately. Check for irrigation system problems."
        }
    else:
        return {
            "status": "Severe Stress",
            "color": "#e74c3c",
            "description": "Critical water shortage. Crop damage likely.",
            "action": "Emergency irrigation required. Inspect entire field for dry zones."
        }


def generate_recommendations(vari_summary: Dict, thermal_data: Optional[Dict] = None) -> List[Dict[str, str]]:
    """Generate actionable recommendations based on analysis."""
    recommendations = []
    
    # VARI-based recommendations
    avg_vari = vari_summary.get('overall_vari_mean', 0)
    veg_ratio = vari_summary.get('avg_vegetation_ratio', 0)
    
    if avg_vari < 0.2:
        recommendations.append({
            "priority": "High",
            "category": "Crop Health",
            "icon": "⚠️",
            "recommendation": "Low vegetation health detected. Inspect field for disease, nutrient deficiency, or pest damage.",
            "details": "Consider soil testing and apply appropriate fertilizers or pesticides based on findings."
        })
    
    if veg_ratio < 0.5:
        recommendations.append({
            "priority": "Medium",
            "category": "Coverage",
            "icon": "📊",
            "recommendation": f"Vegetation coverage is {veg_ratio*100:.1f}%. Consider replanting sparse areas.",
            "details": "Low coverage may indicate poor germination, seedling disease, or uneven planting."
        })
    
    # Thermal-based recommendations
    if thermal_data:
        cwsi = thermal_data.get('metrics', {}).get('cwsi', 0)
        if cwsi > 0.4:
            recommendations.append({
                "priority": "High",
                "category": "Water Management",
                "icon": "💧",
                "recommendation": "Water stress detected. Increase irrigation schedule.",
                "details": f"CWSI value of {cwsi:.2f} indicates crops need more water. Irrigate within 24-48 hours."
            })
        
        hotspots = thermal_data.get('hotspots_count', 0)
        if hotspots > 5:
            recommendations.append({
                "priority": "Medium",
                "category": "Hot Zones",
                "icon": "🌡️",
                "recommendation": f"{hotspots} hot zones identified requiring targeted irrigation.",
                "details": "Focus irrigation efforts on marked hot zones to prevent crop stress and yield loss."
            })
    
    # General best practices
    if not recommendations or avg_vari > 0.3:
        recommendations.append({
            "priority": "Low",
            "category": "Maintenance",
            "icon": "✅",
            "recommendation": "Field shows good health. Continue current management practices.",
            "details": "Regular monitoring recommended every 7-10 days to catch any emerging issues early."
        })
    
    return recommendations


class ReportGenerator:
    """Generates comprehensive, farmer-friendly PDF reports."""
    
    def __init__(self, template_dir: str):
        self.template_dir = Path(template_dir)
        self.env = Environment(loader=FileSystemLoader(str(self.template_dir)))
        
    def generate(self, data: Dict[str, Any], output_pdf: str) -> bytes:
        """
        Renders HTML and converts to PDF using WeasyPrint.
        
        Args:
            data: Dictionary containing:
                - field_id: Unique field identifier
                - date: Analysis date
                - vari_summary: VARI analysis summary
                - thermal_data: Optional thermal analysis data
                - map_images: List of map/heatmap image paths
                - frame_count: Number of frames analyzed
                - frame_comparisons: List of (original, heatmap) pairs
                
        Returns:
            PDF as bytes
        """
        try:
            # Check if WeasyPrint is available
            try:
                import weasyprint
                has_weasyprint = True
            except ImportError:
                logger.warning("WeasyPrint not installed. Install with: pip install weasyprint")
                has_weasyprint = False
            
            # Enrich data with interpretations
            enriched_data = self._enrich_data(data)
            
            template = self.env.get_template('farmer_report.html')
            html_out = template.render(enriched_data)
            
            if has_weasyprint:
                try:
                    pdf_bytes = weasyprint.HTML(
                        string=html_out,
                        base_url=str(self.template_dir)
                    ).write_pdf()
                    
                    with open(output_pdf, 'wb') as f:
                        f.write(pdf_bytes)
                    
                    logger.info(f"Generated farmer-friendly PDF report: {output_pdf}")
                    return pdf_bytes
                except Exception as wp_error:
                    logger.error(f"WeasyPrint PDF generation failed: {wp_error}")
                    # Fall back to HTML
                    has_weasyprint = False
            
            # Fallback: Save as HTML if WeasyPrint fails
            if not has_weasyprint:
                html_path = output_pdf.replace('.pdf', '.html')
                with open(html_path, 'w', encoding='utf-8') as f:
                    f.write(html_out)
                logger.info(f"Saved report as HTML (WeasyPrint unavailable): {html_path}")
                
                # Also save a copy as .pdf extension (still HTML) for compatibility
                with open(output_pdf, 'w', encoding='utf-8') as f:
                    f.write(html_out)
                
                return html_out.encode('utf-8')
            
        except Exception as e:
            logger.exception("Failed to generate report")
            return b""
    
    def _enrich_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Add farmer-friendly interpretations to raw data."""
        enriched = data.copy()
        
        # Add generation timestamp
        enriched['generated_at'] = datetime.now().strftime("%B %d, %Y at %I:%M %p")
        
        # Add VARI interpretation
        vari_summary = data.get('vari_summary', {})
        avg_vari = vari_summary.get('overall_vari_mean', 0)
        enriched['vari_interpretation'] = interpret_vari_score(avg_vari)
        
        # Add CWSI interpretation
        thermal_data = data.get('thermal_data')
        if thermal_data:
            cwsi = thermal_data.get('metrics', {}).get('cwsi', 0)
            enriched['cwsi_interpretation'] = interpret_cwsi(cwsi)
        
        # Generate recommendations
        enriched['recommendations'] = generate_recommendations(vari_summary, thermal_data)
        
        # Add field statistics summary
        enriched['field_stats'] = {
            'total_area_analyzed': vari_summary.get('frame_count', 0),
            'healthy_percentage': vari_summary.get('avg_vegetation_ratio', 0) * 100,
            'average_health_score': (avg_vari + 1) * 50,  # Convert -1 to 1 scale to 0-100
        }
        
        # Convert image paths to base64 data URIs for embedding
        if enriched.get('vari_heatmap'):
            enriched['vari_heatmap_b64'] = encode_image_to_base64(enriched['vari_heatmap'])
        
        if enriched.get('thermal_map'):
            enriched['thermal_map_b64'] = encode_image_to_base64(enriched['thermal_map'])
        
        # Encode frame comparisons
        if enriched.get('frame_comparisons'):
            for frame_comp in enriched['frame_comparisons']:
                if frame_comp.get('original'):
                    frame_comp['original_b64'] = encode_image_to_base64(frame_comp['original'])
                if frame_comp.get('heatmap'):
                    frame_comp['heatmap_b64'] = encode_image_to_base64(frame_comp['heatmap'])
        
        return enriched


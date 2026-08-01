"""
PDF Report generation module for FarmWatch.
"""
import logging
from pathlib import Path
from typing import Dict, Any

from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger(__name__)

class ReportGenerator:
    """Generates PDF reports from jinja2 HTML templates."""
    
    def __init__(self, template_dir: str):
        self.template_dir = Path(template_dir)
        self.env = Environment(loader=FileSystemLoader(str(self.template_dir)))
        
    def generate(self, data: Dict[str, Any], output_pdf: str) -> bytes:
        """Renders HTML and converts to PDF using WeasyPrint."""
        try:
            import weasyprint
            
            template = self.env.get_template('report.html')
            html_out = template.render(data)
            
            pdf_bytes = weasyprint.HTML(string=html_out, base_url=str(self.template_dir)).write_pdf()
            
            with open(output_pdf, 'wb') as f:
                f.write(pdf_bytes)
                
            logger.info(f"Generated PDF report: {output_pdf}")
            return pdf_bytes
            
        except Exception as e:
            logger.exception("Failed to generate PDF report")
            return b""

"""
Thermal analysis module for FarmWatch.
"""
import logging
import base64
from typing import Dict, Any

import cv2
import numpy as np

logger = logging.getLogger(__name__)

class ThermalAnalyzer:
    """Analyzes thermal images for hot spots and water stress."""
    
    def __init__(self):
        pass

    def load_thermal_image(self, path: str) -> np.ndarray:
        """Parses FLIR radiometric image or 16-bit TIFF."""
        try:
            import flirimageextractor
            flir = flirimageextractor.FlirImageExtractor()
            flir.process_image(path)
            return flir.get_thermal_np()
        except ImportError:
            logger.warning("flirimageextractor not found. Falling back to cv2 16-bit.")
            img = cv2.imread(path, cv2.IMREAD_ANYDEPTH)
            if img is not None:
                return img.astype(np.float32) / 100.0 # arbitrary scaling for mockup
            return np.zeros((100, 100), dtype=np.float32)

    def analyze(self, image_path: str, t_wet: float = 20.0, t_dry: float = 35.0) -> Dict[str, Any]:
        """Performs thermal analysis (Otsu, CWSI, hotspots)."""
        temp_data = self.load_thermal_image(image_path)
        
        # Normalize for 8-bit operations (e.g. Otsu)
        temp_min = np.min(temp_data)
        temp_max = np.max(temp_data)
        norm_img = np.uint8(255 * (temp_data - temp_min) / (temp_max - temp_min + 1e-6))
        
        # Background segmentation
        _, thresh = cv2.threshold(norm_img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Masked data (foreground)
        fg_mask = thresh > 0
        if not np.any(fg_mask):
            fg_mask = np.ones_like(temp_data, dtype=bool)
            
        fg_temps = temp_data[fg_mask]
        mean_t = np.mean(fg_temps)
        
        # Hotspot detection (>1.5C above mean)
        hotspot_mask = (temp_data > mean_t + 1.5) & fg_mask
        hotspots = np.uint8(hotspot_mask * 255)
        contours, _ = cv2.findContours(hotspots, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        bounding_boxes = [cv2.boundingRect(c) for c in contours if cv2.contourArea(c) > 5]
        
        # CWSI = (T - T_wet) / (T_dry - T_wet)
        cwsi = (mean_t - t_wet) / (t_dry - t_wet)
        cwsi = max(0.0, min(1.0, float(cwsi)))
        
        # False color map
        color_map = cv2.applyColorMap(norm_img, cv2.COLORMAP_INFERNO)
        for (x, y, w, h) in bounding_boxes:
            cv2.rectangle(color_map, (x, y), (x+w, y+h), (0, 0, 255), 2)
            
        _, buffer = cv2.imencode('.png', color_map)
        b64_img = base64.b64encode(buffer).decode('utf-8')
        
        return {
            "metrics": {
                "t_min": float(temp_min),
                "t_max": float(temp_max),
                "t_mean": float(mean_t),
                "cwsi": cwsi,
                "mtd": float(temp_max - temp_min)
            },
            "hotspots_count": len(bounding_boxes),
            "false_color_png": f"data:image/png;base64,{b64_img}"
        }

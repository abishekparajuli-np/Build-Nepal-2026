"""
Thermal analysis module for FarmWatch.
Supports CWSI calculation and other plant thermal indices from thermal camera streams.
"""
import logging
import base64
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass

import cv2
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class ThermalStats:
    """Container for thermal statistics of a region."""
    mean: float
    min: float
    max: float
    std: float
    median: float
    
    def to_dict(self) -> Dict[str, float]:
        return {
            "mean": self.mean,
            "min": self.min,
            "max": self.max,
            "std": self.std,
            "median": self.median,
        }


class ThermalAnalyzer:
    """
    Analyzes thermal images for plant water stress and health monitoring.
    
    Computes multiple thermal indices:
    - CWSI (Crop Water Stress Index)
    - IG (Ig index - temperature variability)
    - TCWSI (Temperature-based CWSI)
    - Canopy-Air Temperature Difference (CATD)
    """
    
    def __init__(self, t_min: float = 20.0, t_max: float = 45.0, 
                 t_wet: float = 25.0, t_dry: float = 35.0):
        """
        Initialize thermal analyzer.
        
        Args:
            t_min: Minimum temperature for scale (°C)
            t_max: Maximum temperature for scale (°C)
            t_wet: Baseline wet reference temperature (°C) - well-watered crop
            t_dry: Baseline dry reference temperature (°C) - water-stressed crop
        """
        self.t_min = t_min
        self.t_max = t_max
        self.t_wet = t_wet
        self.t_dry = t_dry
        
    def load_thermal_image(self, path: str) -> np.ndarray:
        """
        Load thermal image from file.
        
        Supports:
        - FLIR radiometric images (requires flirimageextractor)
        - 16-bit TIFF thermal images
        - Standard RGB images (will be converted to pseudo-thermal)
        
        Args:
            path: Path to thermal image file
            
        Returns:
            Temperature data as numpy array (°C)
        """
        try:
            import flirimageextractor
            flir = flirimageextractor.FlirImageExtractor()
            flir.process_image(path)
            return flir.get_thermal_np()
        except ImportError:
            logger.warning("flirimageextractor not found. Falling back to cv2.")
            img = cv2.imread(path, cv2.IMREAD_ANYDEPTH)
            if img is not None and img.dtype == np.uint16:
                # 16-bit thermal image
                return img.astype(np.float32) / 100.0
            
            # Standard RGB image - convert using pseudo-thermal mapping
            logger.info("Loading as RGB image, converting to pseudo-thermal")
            return self.rgb_to_temperature(path)
    
    def rgb_to_temperature(self, frame_or_path) -> np.ndarray:
        """
        Convert RGB image to pseudo-temperature map based on hue.
        
        This is useful for thermal cameras that display temperature as color
        (like HikVision thermal cams showing temperature overlays).
        
        Mapping: Blue (cold) -> Red (hot)
        HSV Hue: 120° (blue/green) = T_MIN, 0° (red) = T_MAX
        
        Args:
            frame_or_path: OpenCV image array or path to image file
            
        Returns:
            Temperature map (°C)
        """
        if isinstance(frame_or_path, str):
            frame = cv2.imread(frame_or_path)
        else:
            frame = frame_or_path
            
        if frame is None:
            logger.error("Failed to load frame for temperature conversion")
            return np.zeros((100, 100), dtype=np.float32)
        
        # Convert BGR to HSV
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        hue = hsv[:, :, 0].astype(np.float32)
        
        # Map hue to temperature
        # Hue in OpenCV: 0-179 (scaled from 0-360°)
        # Blue-green (high hue ~120°) = cold
        # Red (low hue ~0°) = hot
        hue_normalized = np.clip(hue / 120.0, 0, 1)  # Normalize to [0, 1]
        temp_map = self.t_min + (1.0 - hue_normalized) * (self.t_max - self.t_min)
        
        return temp_map

    def extract_roi_stats(self, temp_map: np.ndarray, 
                          roi: Optional[Tuple[int, int, int, int]] = None) -> ThermalStats:
        """
        Extract thermal statistics from a region of interest.
        
        Args:
            temp_map: Temperature data array (°C)
            roi: (x1, y1, x2, y2) bounding box, or None for full image
            
        Returns:
            ThermalStats object
        """
        if roi is not None:
            x1, y1, x2, y2 = roi
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(temp_map.shape[1], x2), min(temp_map.shape[0], y2)
            if x2 > x1 and y2 > y1:
                patch = temp_map[y1:y2, x1:x2]
            else:
                patch = temp_map
        else:
            patch = temp_map
        
        return ThermalStats(
            mean=float(np.mean(patch)),
            min=float(np.min(patch)),
            max=float(np.max(patch)),
            std=float(np.std(patch)),
            median=float(np.median(patch)),
        )
    
    def compute_cwsi(self, t_canopy: float, t_wet: Optional[float] = None, 
                     t_dry: Optional[float] = None) -> float:
        """
        Compute Crop Water Stress Index (CWSI).
        
        CWSI = (Tc - Tw) / (Td - Tw)
        
        Where:
        - Tc = Canopy temperature
        - Tw = Wet baseline (well-watered reference)
        - Td = Dry baseline (water-stressed reference)
        
        CWSI interpretation:
        - 0.0 - 0.2: No stress (well-watered)
        - 0.2 - 0.4: Mild stress
        - 0.4 - 0.6: Moderate stress
        - 0.6 - 0.8: High stress
        - 0.8 - 1.0: Severe stress
        
        Args:
            t_canopy: Measured canopy temperature (°C)
            t_wet: Wet baseline override (uses self.t_wet if None)
            t_dry: Dry baseline override (uses self.t_dry if None)
            
        Returns:
            CWSI value [0, 1]
        """
        tw = t_wet if t_wet is not None else self.t_wet
        td = t_dry if t_dry is not None else self.t_dry
        
        if td - tw == 0:
            logger.warning("t_dry equals t_wet, cannot compute CWSI")
            return 0.0
        
        cwsi = (t_canopy - tw) / (td - tw)
        return float(np.clip(cwsi, 0.0, 1.0))
    
    def compute_ig_index(self, temp_map: np.ndarray, 
                         roi: Optional[Tuple[int, int, int, int]] = None) -> float:
        """
        Compute Ig index (temperature variability index).
        
        Ig = σ(T) / T_mean
        
        Higher Ig indicates more temperature heterogeneity, potentially
        indicating uneven water stress or canopy structure issues.
        
        Args:
            temp_map: Temperature data array (°C)
            roi: Optional region of interest
            
        Returns:
            Ig index value
        """
        stats = self.extract_roi_stats(temp_map, roi)
        if stats.mean == 0:
            return 0.0
        return stats.std / stats.mean
    
    def compute_catd(self, t_canopy: float, t_air: float) -> float:
        """
        Compute Canopy-Air Temperature Difference (CATD).
        
        CATD = Tc - Ta
        
        Negative values indicate transpirational cooling (healthy).
        Positive values indicate reduced transpiration (stress).
        
        Args:
            t_canopy: Canopy temperature (°C)
            t_air: Ambient air temperature (°C)
            
        Returns:
            CATD value (°C)
        """
        return t_canopy - t_air
    
    def assess_stress_level(self, cwsi: float) -> Dict[str, Any]:
        """
        Assess plant stress level based on CWSI value.
        
        Args:
            cwsi: CWSI value [0, 1]
            
        Returns:
            Dict with stress assessment details
        """
        if cwsi < 0.2:
            return {
                "level": "NO STRESS",
                "color_rgb": (34, 197, 94),  # Green
                "action": "Crop is healthy & well-watered",
                "description": "Stomata fully open · Transpiration normal",
                "irrigation_needed": False,
            }
        elif cwsi < 0.4:
            return {
                "level": "MILD STRESS",
                "color_rgb": (250, 204, 21),  # Yellow
                "action": "Monitor closely",
                "description": "Slight water deficit · Stomata partially open",
                "irrigation_needed": False,
            }
        elif cwsi < 0.6:
            return {
                "level": "MODERATE STRESS",
                "color_rgb": (249, 115, 22),  # Orange
                "action": "Irrigation recommended",
                "description": "Canopy warming · Stomata closing",
                "irrigation_needed": True,
            }
        elif cwsi < 0.8:
            return {
                "level": "HIGH STRESS",
                "color_rgb": (239, 68, 68),  # Red
                "action": "Irrigate immediately",
                "description": "Significant deficit · Yield at risk",
                "irrigation_needed": True,
            }
        else:
            return {
                "level": "SEVERE STRESS",
                "color_rgb": (185, 28, 28),  # Dark red
                "action": "CRITICAL — Act now",
                "description": "Stomata closed · Crop damage likely",
                "irrigation_needed": True,
            }
    
    def analyze_frame(self, frame_or_path, 
                     roi: Optional[Tuple[int, int, int, int]] = None,
                     t_air: Optional[float] = None) -> Dict[str, Any]:
        """
        Analyze a single thermal frame with comprehensive indices.
        
        Args:
            frame_or_path: OpenCV frame array or path to image
            roi: Optional (x1, y1, x2, y2) region of interest
            t_air: Optional ambient air temperature (°C)
            
        Returns:
            Dict with complete thermal analysis results
        """
        # Load/convert frame
        if isinstance(frame_or_path, str):
            temp_map = self.load_thermal_image(frame_or_path)
        else:
            temp_map = self.rgb_to_temperature(frame_or_path)
        
        # Extract statistics
        frame_stats = self.extract_roi_stats(temp_map, roi=None)
        roi_stats = self.extract_roi_stats(temp_map, roi=roi) if roi else frame_stats
        
        # Compute indices
        t_canopy = roi_stats.mean
        cwsi = self.compute_cwsi(t_canopy)
        ig_index = self.compute_ig_index(temp_map, roi=roi)
        stress_assessment = self.assess_stress_level(cwsi)
        
        results = {
            "temperature": {
                "frame": frame_stats.to_dict(),
                "roi": roi_stats.to_dict() if roi else None,
                "canopy": t_canopy,
            },
            "indices": {
                "cwsi": cwsi,
                "ig_index": ig_index,
            },
            "stress": stress_assessment,
            "baselines": {
                "t_wet": self.t_wet,
                "t_dry": self.t_dry,
            },
        }
        
        # Add CATD if air temperature provided
        if t_air is not None:
            catd = self.compute_catd(t_canopy, t_air)
            results["indices"]["catd"] = catd
            results["temperature"]["air"] = t_air
        
        return results
    
    def analyze(self, image_path: str, t_wet: Optional[float] = None, 
                t_dry: Optional[float] = None) -> Dict[str, Any]:
        """
        Backward-compatible analysis method (legacy API).
        
        Performs thermal analysis with hotspot detection.
        
        Args:
            image_path: Path to thermal image
            t_wet: Wet baseline override
            t_dry: Dry baseline override
            
        Returns:
            Dict with metrics and visualization
        """
        if t_wet is not None:
            self.t_wet = t_wet
        if t_dry is not None:
            self.t_dry = t_dry
            
        temp_data = self.load_thermal_image(image_path)
        
        # Normalize for visualization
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
        
        # Hotspot detection (>1.5°C above mean)
        hotspot_mask = (temp_data > mean_t + 1.5) & fg_mask
        hotspots = np.uint8(hotspot_mask * 255)
        contours, _ = cv2.findContours(hotspots, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        bounding_boxes = [cv2.boundingRect(c) for c in contours if cv2.contourArea(c) > 5]
        
        # Compute CWSI
        cwsi = self.compute_cwsi(mean_t)
        stress = self.assess_stress_level(cwsi)
        
        # Compute additional indices
        ig_index = self.compute_ig_index(temp_data)
        
        # False color map with hotspots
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
                "t_std": float(np.std(fg_temps)),
                "cwsi": cwsi,
                "ig_index": ig_index,
                "mtd": float(temp_max - temp_min),
            },
            "stress": stress,
            "hotspots_count": len(bounding_boxes),
            "hotspot_boxes": bounding_boxes,
            "false_color_png": f"data:image/png;base64,{b64_img}",
        }

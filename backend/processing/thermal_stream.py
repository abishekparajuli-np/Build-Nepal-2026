"""
Real-time thermal camera stream analyzer with CWSI monitoring.

Supports streaming thermal cameras including:
- HikVision thermal cameras (via IP camera server app)
- FLIR cameras
- USB thermal cameras

Computes CWSI and other plant thermal stress indices in real-time.
"""
import logging
import os
import time
from typing import Dict, Any, List, Optional, Tuple, Deque
from collections import deque
from dataclasses import dataclass, field

import cv2
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class StreamConfig:
    """Configuration for thermal stream analysis."""
    # Temperature range
    t_min: float = 20.0
    t_max: float = 45.0
    
    # CWSI baselines
    t_wet: float = 25.0  # Well-watered baseline (°C)
    t_dry: float = 35.0  # Water-stressed baseline (°C)
    
    # History settings
    history_size: int = 60  # Number of frames to keep in history
    
    # ROI settings
    roi: Optional[Tuple[int, int, int, int]] = None  # (x1, y1, x2, y2)


@dataclass
class FrameAnalysis:
    """Results from analyzing a single frame."""
    frame_number: int
    timestamp: float
    
    # Temperature data
    temp_mean: float
    temp_min: float
    temp_max: float
    temp_std: float
    
    # ROI temperature (if ROI selected)
    roi_temp_mean: Optional[float] = None
    roi_temp_min: Optional[float] = None
    roi_temp_max: Optional[float] = None
    roi_temp_std: Optional[float] = None
    
    # Canopy temperature (ROI if available, else frame)
    canopy_temp: float = 0.0
    
    # Indices
    cwsi: float = 0.0
    ig_index: float = 0.0
    
    # Stress assessment
    stress_level: str = "UNKNOWN"
    stress_color: Tuple[int, int, int] = (128, 128, 128)
    
    def __post_init__(self):
        """Set canopy temp to ROI mean if available, else frame mean."""
        if self.roi_temp_mean is not None:
            self.canopy_temp = self.roi_temp_mean
        else:
            self.canopy_temp = self.temp_mean


class ThermalStreamAnalyzer:
    """
    Real-time thermal stream analyzer with CWSI computation.
    
    Features:
    - Real-time CWSI calculation
    - ROI selection for targeted analysis
    - Historical trend tracking
    - Session statistics (min/max/avg)
    - Multiple vegetation stress indices
    """
    
    def __init__(self, config: Optional[StreamConfig] = None):
        """
        Initialize thermal stream analyzer.
        
        Args:
            config: Stream configuration (uses defaults if None)
        """
        self.config = config or StreamConfig()
        
        # Analysis history
        self.history: Deque[FrameAnalysis] = deque(maxlen=self.config.history_size)
        
        # Session statistics
        self.session_cwsi_min = 1.0
        self.session_cwsi_max = 0.0
        self.frame_count = 0
        self.start_time = time.time()
        
    def rgb_to_temperature(self, frame: np.ndarray) -> np.ndarray:
        """
        Convert RGB thermal camera display to temperature map.
        
        Maps color hue to temperature:
        - Blue/Cyan (cool) -> T_MIN
        - Red/Magenta (hot) -> T_MAX
        
        Args:
            frame: BGR frame from thermal camera
            
        Returns:
            Temperature map in °C
        """
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        hue = hsv[:, :, 0].astype(np.float32)
        
        # HSV hue range: 0-179 in OpenCV (scaled from 0-360°)
        # Blue-green hue ~120° = cold, Red hue ~0° = hot
        hue_normalized = np.clip(hue / 120.0, 0, 1)
        temp_map = self.config.t_min + (1.0 - hue_normalized) * (self.config.t_max - self.config.t_min)
        
        return temp_map
    
    def compute_cwsi(self, t_canopy: float) -> float:
        """
        Compute Crop Water Stress Index.
        
        CWSI = (Tc - Tw) / (Td - Tw)
        
        Args:
            t_canopy: Measured canopy temperature (°C)
            
        Returns:
            CWSI value [0, 1]
        """
        denom = self.config.t_dry - self.config.t_wet
        if denom == 0:
            return 0.0
        
        cwsi = (t_canopy - self.config.t_wet) / denom
        return float(np.clip(cwsi, 0.0, 1.0))
    
    def compute_ig_index(self, temp_std: float, temp_mean: float) -> float:
        """
        Compute Ig index (temperature variability).
        
        Ig = σ(T) / T_mean
        
        Args:
            temp_std: Standard deviation of temperature
            temp_mean: Mean temperature
            
        Returns:
            Ig index value
        """
        if temp_mean == 0:
            return 0.0
        return temp_std / temp_mean
    
    def assess_stress(self, cwsi: float) -> Tuple[str, Tuple[int, int, int], str, str]:
        """
        Assess stress level from CWSI value.
        
        Args:
            cwsi: CWSI value [0, 1]
            
        Returns:
            Tuple of (level, color_rgb, action, description)
        """
        if cwsi < 0.2:
            return (
                "NO STRESS",
                (34, 197, 94),
                "Crop is healthy & well-watered",
                "Stomata fully open · Transpiration normal"
            )
        elif cwsi < 0.4:
            return (
                "MILD STRESS",
                (250, 204, 21),
                "Monitor closely",
                "Slight water deficit · Stomata partially open"
            )
        elif cwsi < 0.6:
            return (
                "MODERATE STRESS",
                (249, 115, 22),
                "Irrigation recommended",
                "Canopy warming · Stomata closing"
            )
        elif cwsi < 0.8:
            return (
                "HIGH STRESS",
                (239, 68, 68),
                "Irrigate immediately",
                "Significant deficit · Yield at risk"
            )
        else:
            return (
                "SEVERE STRESS",
                (185, 28, 28),
                "CRITICAL — Act now",
                "Stomata closed · Crop damage likely"
            )
    
    def analyze_frame(self, frame: np.ndarray, 
                     roi: Optional[Tuple[int, int, int, int]] = None) -> FrameAnalysis:
        """
        Analyze a single frame from thermal stream.
        
        Args:
            frame: BGR frame from camera
            roi: Optional (x1, y1, x2, y2) region of interest
            
        Returns:
            FrameAnalysis object with complete results
        """
        self.frame_count += 1
        timestamp = time.time() - self.start_time
        
        # Convert to temperature map
        temp_map = self.rgb_to_temperature(frame)
        
        # Frame statistics
        temp_mean = float(np.mean(temp_map))
        temp_min = float(np.min(temp_map))
        temp_max = float(np.max(temp_map))
        temp_std = float(np.std(temp_map))
        
        # ROI statistics if provided
        roi_temp_mean = None
        roi_temp_min = None
        roi_temp_max = None
        roi_temp_std = None
        
        if roi is not None:
            x1, y1, x2, y2 = roi
            h, w = temp_map.shape[:2]
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)
            
            if x2 > x1 and y2 > y1:
                roi_patch = temp_map[y1:y2, x1:x2]
                roi_temp_mean = float(np.mean(roi_patch))
                roi_temp_min = float(np.min(roi_patch))
                roi_temp_max = float(np.max(roi_patch))
                roi_temp_std = float(np.std(roi_patch))
        
        # Determine canopy temperature (ROI takes precedence)
        canopy_temp = roi_temp_mean if roi_temp_mean is not None else temp_mean
        canopy_std = roi_temp_std if roi_temp_std is not None else temp_std
        
        # Compute indices
        cwsi = self.compute_cwsi(canopy_temp)
        ig_index = self.compute_ig_index(canopy_std, canopy_temp)
        
        # Assess stress
        stress_level, stress_color, _, _ = self.assess_stress(cwsi)
        
        # Update session stats
        self.session_cwsi_min = min(self.session_cwsi_min, cwsi)
        self.session_cwsi_max = max(self.session_cwsi_max, cwsi)
        
        # Create analysis result
        analysis = FrameAnalysis(
            frame_number=self.frame_count,
            timestamp=timestamp,
            temp_mean=temp_mean,
            temp_min=temp_min,
            temp_max=temp_max,
            temp_std=temp_std,
            roi_temp_mean=roi_temp_mean,
            roi_temp_min=roi_temp_min,
            roi_temp_max=roi_temp_max,
            roi_temp_std=roi_temp_std,
            canopy_temp=canopy_temp,
            cwsi=cwsi,
            ig_index=ig_index,
            stress_level=stress_level,
            stress_color=stress_color,
        )
        
        # Add to history
        self.history.append(analysis)
        
        return analysis
    
    def get_trend(self) -> Tuple[str, Tuple[int, int, int]]:
        """
        Compute CWSI trend from recent history.
        
        Returns:
            Tuple of (trend_label, trend_color)
        """
        if len(self.history) < 20:
            return "Calculating...", (148, 163, 184)
        
        recent_avg = np.mean([h.cwsi for h in list(self.history)[-10:]])
        older_avg = np.mean([h.cwsi for h in list(self.history)[:10]])
        trend_val = recent_avg - older_avg
        
        if trend_val < -0.02:
            return "↓ Improving", (34, 197, 94)
        elif trend_val > 0.02:
            return "↑ Worsening", (239, 68, 68)
        else:
            return "→ Stable", (148, 163, 184)
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get current session statistics.
        
        Returns:
            Dict with aggregated stats
        """
        if not self.history:
            return {
                "frames_analyzed": 0,
                "elapsed_seconds": time.time() - self.start_time,
                "avg_cwsi": 0.0,
                "min_cwsi": 0.0,
                "max_cwsi": 0.0,
            }
        
        cwsi_values = [h.cwsi for h in self.history]
        
        return {
            "frames_analyzed": self.frame_count,
            "elapsed_seconds": time.time() - self.start_time,
            "fps": self.frame_count / (time.time() - self.start_time),
            "avg_cwsi": float(np.mean(cwsi_values)),
            "min_cwsi": self.session_cwsi_min,
            "max_cwsi": self.session_cwsi_max,
            "current_cwsi": cwsi_values[-1] if cwsi_values else 0.0,
        }
    
    def export_history_csv(self, output_path: str) -> None:
        """
        Export analysis history to CSV file.
        
        Args:
            output_path: Path to save CSV file
        """
        if not self.history:
            logger.warning("No history to export")
            return
        
        import csv
        
        with open(output_path, 'w', newline='') as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow([
                "frame", "timestamp", "cwsi", "ig_index",
                "canopy_temp", "temp_mean", "temp_min", "temp_max", "temp_std",
                "roi_temp_mean", "stress_level"
            ])
            
            # Data
            for h in self.history:
                writer.writerow([
                    h.frame_number,
                    f"{h.timestamp:.2f}",
                    f"{h.cwsi:.4f}",
                    f"{h.ig_index:.4f}",
                    f"{h.canopy_temp:.2f}",
                    f"{h.temp_mean:.2f}",
                    f"{h.temp_min:.2f}",
                    f"{h.temp_max:.2f}",
                    f"{h.temp_std:.2f}",
                    f"{h.roi_temp_mean:.2f}" if h.roi_temp_mean else "",
                    h.stress_level,
                ])
        
        logger.info(f"Exported {len(self.history)} frames to {output_path}")
    
    def reset_session(self) -> None:
        """Reset session statistics and history."""
        self.history.clear()
        self.session_cwsi_min = 1.0
        self.session_cwsi_max = 0.0
        self.frame_count = 0
        self.start_time = time.time()


def run_thermal_stream_monitor(stream_url: str, 
                               output_dir: Optional[str] = None,
                               config: Optional[StreamConfig] = None) -> None:
    """
    Run real-time thermal stream monitor with GUI.
    
    This is the main entry point for thermal stream analysis.
    
    Args:
        stream_url: Camera stream URL (e.g., "http://admin:12345@192.168.1.90:8081/live.flv")
        output_dir: Optional directory to save analysis results
        config: Optional stream configuration
    """
    from processing.thermal_ui import ThermalMonitorUI
    
    analyzer = ThermalStreamAnalyzer(config)
    ui = ThermalMonitorUI(analyzer)
    
    # Connect to stream
    cap = cv2.VideoCapture(stream_url)
    if not cap.isOpened():
        logger.error(f"Failed to open stream: {stream_url}")
        return
    
    logger.info(f"Connected to thermal stream: {stream_url}")
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logger.warning("Failed to read frame, retrying...")
                time.sleep(0.1)
                continue
            
            # Analyze frame
            analysis = analyzer.analyze_frame(frame, roi=ui.roi)
            
            # Render UI
            display_frame = ui.render(frame, analysis)
            
            # Show
            cv2.imshow("CWSI Thermal Monitor", display_frame)
            
            # Handle keyboard
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                break
            elif key == ord('r'):
                ui.roi = None
                analyzer.reset_session()
                logger.info("Session reset")
            elif key == ord('s') and output_dir:
                # Save snapshot
                os.makedirs(output_dir, exist_ok=True)
                csv_path = os.path.join(output_dir, "thermal_analysis.csv")
                analyzer.export_history_csv(csv_path)
                logger.info(f"Saved analysis to {csv_path}")
    
    except KeyboardInterrupt:
        logger.info("Stream monitoring interrupted by user")
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
        
        # Save final results
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            csv_path = os.path.join(output_dir, "thermal_analysis_final.csv")
            analyzer.export_history_csv(csv_path)
            logger.info(f"Final analysis saved to {csv_path}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Real-time thermal stream analyzer")
    parser.add_argument("--url", type=str, required=True,
                       help="Thermal camera stream URL")
    parser.add_argument("--output", type=str, default="./thermal_output",
                       help="Output directory for results")
    parser.add_argument("--t_wet", type=float, default=25.0,
                       help="Wet baseline temperature (°C)")
    parser.add_argument("--t_dry", type=float, default=35.0,
                       help="Dry baseline temperature (°C)")
    parser.add_argument("--t_min", type=float, default=20.0,
                       help="Minimum temperature scale (°C)")
    parser.add_argument("--t_max", type=float, default=45.0,
                       help="Maximum temperature scale (°C)")
    
    args = parser.parse_args()
    
    config = StreamConfig(
        t_min=args.t_min,
        t_max=args.t_max,
        t_wet=args.t_wet,
        t_dry=args.t_dry,
    )
    
    run_thermal_stream_monitor(args.url, args.output, config)

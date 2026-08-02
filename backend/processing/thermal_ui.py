"""
Thermal Monitor UI with CWSI display.

Provides a professional real-time monitoring interface for thermal analysis.
"""
import logging
import cv2
import numpy as np
from typing import Optional, Tuple

from processing.thermal_stream import ThermalStreamAnalyzer, FrameAnalysis

logger = logging.getLogger(__name__)


# UI Color Scheme (BGR format)
BG = (15, 15, 18)
CARD = (28, 28, 33)
BORDER = (48, 48, 56)
TEXT_PRI = (240, 240, 245)
TEXT_SEC = (120, 120, 135)
TEXT_DIM = (70, 70, 82)
ACCENT = (139, 92, 246)  # Purple accent


def bgr(r: int, g: int, b: int) -> Tuple[int, int, int]:
    """Convert RGB to BGR."""
    return (b, g, r)


class ThermalMonitorUI:
    """
    Real-time thermal monitoring UI with CWSI visualization.
    
    Features:
    - Live temperature display
    - CWSI gauge with stress levels
    - ROI selection
    - Historical trend chart
    - Session statistics
    """
    
    def __init__(self, analyzer: ThermalStreamAnalyzer):
        """
        Initialize UI.
        
        Args:
            analyzer: ThermalStreamAnalyzer instance
        """
        self.analyzer = analyzer
        self.roi: Optional[Tuple[int, int, int, int]] = None
        self.roi_start: Tuple[int, int] = (0, 0)
        self.is_selecting = False
        
        # UI dimensions
        self.panel_width = 300
        self.frame_width = 320
        self.frame_height = 260
        
        # Setup mouse callback (wrap in try/except for headless servers)
        try:
            cv2.namedWindow("CWSI Thermal Monitor")
            cv2.setMouseCallback("CWSI Thermal Monitor", self._mouse_callback)
        except Exception as e:
            logger.warning(f"Could not initialize GUI window: {e}. Running in headless mode.")
    
    def _mouse_callback(self, event, x, y, flags, param):
        """Handle mouse events for ROI selection."""
        if x >= self.frame_width:
            return  # Ignore clicks on panel
        
        if event == cv2.EVENT_LBUTTONDOWN:
            self.roi_start = (x, y)
            self.roi = None
            self.is_selecting = True
        elif event == cv2.EVENT_LBUTTONUP:
            x1, y1 = self.roi_start
            self.roi = (min(x1, x), min(y1, y), max(x1, x), max(y1, y))
            self.is_selecting = False
    
    def _put_text(self, img: np.ndarray, text: str, pos: Tuple[int, int],
                  scale: float = 0.38, color: Tuple[int, int, int] = TEXT_PRI,
                  bold: bool = False):
        """Draw text on image."""
        cv2.putText(img, text, pos, cv2.FONT_HERSHEY_SIMPLEX,
                   scale, color, 2 if bold else 1, cv2.LINE_AA)
    
    def _draw_card(self, img: np.ndarray, x1: int, y1: int, x2: int, y2: int,
                   fill: Tuple[int, int, int] = CARD,
                   border: Tuple[int, int, int] = BORDER):
        """Draw a card background."""
        cv2.rectangle(img, (x1, y1), (x2, y2), fill, -1)
        cv2.rectangle(img, (x1, y1), (x2, y2), border, 1)
    
    def _draw_hline(self, img: np.ndarray, y: int, x1: int, x2: int,
                    col: Tuple[int, int, int] = BORDER):
        """Draw horizontal line."""
        cv2.line(img, (x1, y), (x2, y), col, 1)
    
    def _draw_dot(self, img: np.ndarray, x: int, y: int, r: int,
                  col: Tuple[int, int, int]):
        """Draw filled circle."""
        cv2.circle(img, (x, y), r, col, -1)
    
    def _draw_roi_overlay(self, frame: np.ndarray):
        """Draw ROI selection overlay on frame."""
        if self.roi is not None:
            x1, y1, x2, y2 = self.roi
            # ROI box
            cv2.rectangle(frame, (x1, y1), (x2, y2), bgr(139, 92, 246), 1)
            
            # Corner accents
            cs = 6
            for cx, cy in [(x1, y1), (x2, y1), (x1, y2), (x2, y2)]:
                dx = 1 if cx == x1 else -1
                dy = 1 if cy == y1 else -1
                cv2.line(frame, (cx, cy), (cx + dx * cs, cy), bgr(139, 92, 246), 2)
                cv2.line(frame, (cx, cy), (cx, cy + dy * cs), bgr(139, 92, 246), 2)
            
            # Temperature label
            if self.analyzer.history:
                last = self.analyzer.history[-1]
                if last.roi_temp_mean is not None:
                    self._put_text(frame, f"{last.roi_temp_mean:.1f}°C",
                                 (x1 + 3, max(y1 - 4, 10)), 0.33, bgr(139, 92, 246))
    
    def _draw_panel(self, analysis: FrameAnalysis, stats: dict) -> np.ndarray:
        """
        Draw the info panel.
        
        Args:
            analysis: Latest frame analysis
            stats: Session statistics
            
        Returns:
            Panel image
        """
        panel = np.full((self.frame_height, self.panel_width, 3), BG, dtype=np.uint8)
        W = self.panel_width
        PAD = 8
        y = 0
        
        # ── TOP BAR ──
        cv2.rectangle(panel, (0, 0), (W, 22), CARD, -1)
        self._draw_hline(panel, 22, 0, W)
        
        src_txt = "ROI" if self.roi is not None else "FRAME"
        fps = stats.get("fps", 0)
        frame_num = analysis.frame_number
        
        self._put_text(panel, "CWSI", (PAD, 15), 0.38, bgr(139, 92, 246), bold=True)
        self._put_text(panel, "MONITOR", (48, 15), 0.38, TEXT_PRI)
        self._put_text(panel, f"{src_txt}  {fps:.0f}fps  #{frame_num}",
                      (W - 120, 15), 0.33, TEXT_SEC)
        y = 30
        
        # ── STRESS BADGE ──
        level, action, desc = (
            analysis.stress_level,
            self.analyzer.assess_stress(analysis.cwsi)[2],
            self.analyzer.assess_stress(analysis.cwsi)[3]
        )
        s_col = bgr(*analysis.stress_color)
        
        bh = 36
        self._draw_card(panel, PAD, y, W - PAD, y + bh, fill=(35, 35, 40), border=s_col)
        cv2.rectangle(panel, (PAD, y), (PAD + 3, y + bh), s_col, -1)
        self._draw_dot(panel, PAD + 3 + 10, y + bh // 2, 4, s_col)
        
        lx = PAD + 22
        self._put_text(panel, level, (lx, y + 13), 0.52, s_col, bold=True)
        self._put_text(panel, action, (lx, y + 27), 0.33, TEXT_SEC)
        y += bh + 6
        
        self._put_text(panel, desc, (PAD, y + 8), 0.32, TEXT_DIM)
        y += 18
        self._draw_hline(panel, y, PAD, W - PAD)
        y += 8
        
        # ── CWSI VALUE BLOCK ──
        trend, trend_col = self.analyzer.get_trend()
        
        self._put_text(panel, "CWSI INDEX", (PAD, y + 8), 0.33, TEXT_SEC)
        self._put_text(panel, trend, (W - 90, y + 8), 0.33, bgr(*trend_col))
        y += 14
        
        # Big CWSI number
        cwsi_str = f"{analysis.cwsi:.4f}"
        cv2.putText(panel, cwsi_str, (PAD, y + 32), cv2.FONT_HERSHEY_SIMPLEX,
                   0.95, s_col, 2, cv2.LINE_AA)
        
        # Mini stats
        mx = PAD + 90
        avg_cwsi = stats.get("avg_cwsi", 0)
        max_cwsi = stats.get("max_cwsi", 0)
        min_cwsi = stats.get("min_cwsi", 0)
        
        self._put_text(panel, f"AVG   {avg_cwsi:.4f}", (mx, y + 10), 0.33, TEXT_SEC)
        self._put_text(panel, f"HI    {max_cwsi:.4f}", (mx, y + 22), 0.33, bgr(239, 68, 68))
        self._put_text(panel, f"LO    {min_cwsi:.4f}", (mx, y + 34), 0.33, bgr(34, 197, 94))
        y += 42
        
        # ── CWSI BAR ──
        bx1, bx2, by = PAD, W - PAD, y + 4
        bw = bx2 - bx1
        
        # Background track
        cv2.rectangle(panel, (bx1, by), (bx2, by + 8), (35, 35, 42), -1)
        cv2.rectangle(panel, (bx1, by), (bx2, by + 8), BORDER, 1)
        
        # Gradient fill
        fill_w = int(analysis.cwsi * bw)
        for i in range(fill_w):
            t_ratio = i / bw
            if t_ratio < 0.33:
                c = bgr(
                    int(34 + (250 - 34) * t_ratio * 3),
                    int(197 + (204 - 197) * t_ratio * 3),
                    int(94 + (21 - 94) * t_ratio * 3)
                )
            elif t_ratio < 0.66:
                c = bgr(
                    int(250 + (249 - 250) * (t_ratio - 0.33) * 3),
                    int(204 + (115 - 204) * (t_ratio - 0.33) * 3),
                    int(21 + (22 - 21) * (t_ratio - 0.33) * 3)
                )
            else:
                c = bgr(
                    int(249 + (185 - 249) * (t_ratio - 0.66) * 3),
                    int(115 + (28 - 115) * (t_ratio - 0.66) * 3),
                    int(22 + (28 - 22) * (t_ratio - 0.66) * 3)
                )
            cv2.line(panel, (bx1 + i, by + 1), (bx1 + i, by + 7), c, 1)
        
        # Thumb
        tx = bx1 + fill_w
        self._draw_dot(panel, tx, by + 4, 5, TEXT_PRI)
        cv2.circle(panel, (tx, by + 4), 5, s_col, 1)
        y += 16
        
        # Tick labels
        for val, lbl in [(0.0, "0"), (0.2, "0.2"), (0.4, "0.4"),
                        (0.6, "0.6"), (0.8, "0.8"), (1.0, "1")]:
            tx2 = bx1 + int(val * bw)
            cv2.line(panel, (tx2, y), (tx2, y + 3), TEXT_DIM, 1)
            self._put_text(panel, lbl, (tx2 - 6, y + 10), 0.28, TEXT_DIM)
        y += 16
        self._draw_hline(panel, y, PAD, W - PAD)
        y += 8
        
        # ── FORMULA ──
        self._put_text(panel, "FORMULA", (PAD, y + 8), 0.33, TEXT_SEC)
        y += 14
        
        self._put_text(panel, "CWSI = (Tc - Tw) / (Td - Tw)", (PAD, y + 8), 0.34, TEXT_DIM)
        y += 14
        
        Tc = analysis.canopy_temp
        Tw = self.analyzer.config.t_wet
        Td = self.analyzer.config.t_dry
        formula_result = f"     = ({Tc:.1f} - {Tw:.0f}) / ({Td:.0f} - {Tw:.0f}) = {analysis.cwsi:.3f}"
        self._put_text(panel, formula_result, (PAD, y + 8), 0.34, bgr(250, 204, 21))
        y += 18
        self._draw_hline(panel, y, PAD, W - PAD)
        y += 8
        
        # ── TEMPERATURE TABLE ──
        self._put_text(panel, "TEMPERATURE  (°C)", (PAD, y + 8), 0.33, TEXT_SEC)
        y += 14
        
        # Header
        cols = [PAD, PAD + 60, PAD + 110, PAD + 160, PAD + 210]
        self._put_text(panel, "", (cols[0], y + 8), 0.3, TEXT_DIM)
        self._put_text(panel, "MEAN", (cols[1], y + 8), 0.3, TEXT_DIM)
        self._put_text(panel, "MIN", (cols[2], y + 8), 0.3, TEXT_DIM)
        self._put_text(panel, "MAX", (cols[3], y + 8), 0.3, TEXT_DIM)
        self._put_text(panel, "STD", (cols[4], y + 8), 0.3, TEXT_DIM)
        y += 12
        self._draw_hline(panel, y, PAD, W - PAD, TEXT_DIM)
        y += 6
        
        # Frame row
        highlight_frame = self.roi is None
        if highlight_frame:
            cv2.rectangle(panel, (PAD - 2, y - 8), (W - PAD + 2, y + 4), (38, 38, 48), -1)
        
        self._put_text(panel, "Frame", (cols[0], y), 0.32,
                      bgr(139, 92, 246) if highlight_frame else TEXT_DIM,
                      bold=highlight_frame)
        self._put_text(panel, f"{analysis.temp_mean:.1f}", (cols[1], y), 0.32,
                      TEXT_PRI if highlight_frame else TEXT_SEC)
        self._put_text(panel, f"{analysis.temp_min:.1f}", (cols[2], y), 0.32, bgr(34, 197, 94))
        self._put_text(panel, f"{analysis.temp_max:.1f}", (cols[3], y), 0.32, bgr(239, 68, 68))
        self._put_text(panel, f"{analysis.temp_std:.1f}", (cols[4], y), 0.32, TEXT_DIM)
        y += 16
        
        # ROI row (if active)
        if self.roi is not None and analysis.roi_temp_mean is not None:
            cv2.rectangle(panel, (PAD - 2, y - 8), (W - PAD + 2, y + 4), (38, 38, 48), -1)
            
            self._put_text(panel, "ROI", (cols[0], y), 0.32, bgr(139, 92, 246), bold=True)
            self._put_text(panel, f"{analysis.roi_temp_mean:.1f}", (cols[1], y), 0.32, TEXT_PRI)
            self._put_text(panel, f"{analysis.roi_temp_min:.1f}", (cols[2], y), 0.32, bgr(34, 197, 94))
            self._put_text(panel, f"{analysis.roi_temp_max:.1f}", (cols[3], y), 0.32, bgr(239, 68, 68))
            self._put_text(panel, f"{analysis.roi_temp_std:.1f}", (cols[4], y), 0.32, TEXT_DIM)
            y += 16
        
        self._draw_hline(panel, y, PAD, W - PAD)
        y += 8
        
        # ── BASELINES ──
        self._put_text(panel, "BASELINES", (PAD, y + 8), 0.33, TEXT_SEC)
        y += 14
        
        # Tw
        cv2.rectangle(panel, (PAD, y), (PAD + 3, y + 20), bgr(34, 197, 94), -1)
        self._put_text(panel, f"Tw  (wet / healthy)    {Tw:.1f}°C",
                      (PAD + 8, y + 12), 0.33, bgr(34, 197, 94))
        y += 22
        
        # Td
        cv2.rectangle(panel, (PAD, y), (PAD + 3, y + 20), bgr(239, 68, 68), -1)
        self._put_text(panel, f"Td  (dry / stressed)   {Td:.1f}°C",
                      (PAD + 8, y + 12), 0.33, bgr(239, 68, 68))
        y += 22
        self._draw_hline(panel, y, PAD, W - PAD)
        y += 8
        
        # ── STRESS LADDER ──
        self._put_text(panel, "STRESS SCALE", (PAD, y + 8), 0.33, TEXT_SEC)
        y += 14
        
        levels = [
            ("No Stress", 0.0, 0.2, bgr(34, 197, 94)),
            ("Mild", 0.2, 0.4, bgr(250, 204, 21)),
            ("Moderate", 0.4, 0.6, bgr(249, 115, 22)),
            ("High", 0.6, 0.8, bgr(239, 68, 68)),
            ("Severe", 0.8, 1.0, bgr(185, 28, 28)),
        ]
        
        lh = 14
        for nm, lo, hi, lc in levels:
            active = lo <= analysis.cwsi < hi or (analysis.cwsi >= 0.8 and hi == 1.0)
            if active:
                cv2.rectangle(panel, (PAD - 2, y - 1), (W - PAD + 2, y + lh - 2), (42, 42, 52), -1)
            
            self._draw_dot(panel, PAD + 4, y + 5, 3, lc if active else TEXT_DIM)
            self._put_text(panel, nm, (PAD + 12, y + 9), 0.32,
                          lc if active else TEXT_DIM, bold=active)
            self._put_text(panel, f"{lo:.1f}–{hi:.1f}", (W - 50, y + 9), 0.3,
                          lc if active else TEXT_DIM)
            
            if active:
                self._put_text(panel, "◀", (W - PAD - 22, y + 9), 0.3, TEXT_PRI)
            
            y += lh
        
        # ── FOOTER ──
        cv2.rectangle(panel, (0, self.frame_height - 16), (W, self.frame_height), CARD, -1)
        self._draw_hline(panel, self.frame_height - 16, 0, W)
        self._put_text(panel, "Draw box to select ROI   ·   R reset   ·   Q quit",
                      (PAD, self.frame_height - 5), 0.29, TEXT_DIM)
        
        return panel
    
    def render_frame_only(self, frame: np.ndarray, analysis: FrameAnalysis) -> np.ndarray:
        """
        Render only the video frame with ROI overlay (no side panel).
        
        Used by the web streaming endpoint where the React frontend
        renders the monitor data in its own side panel.
        
        Args:
            frame: Camera frame
            analysis: Latest frame analysis
            
        Returns:
            Frame with ROI overlay only (no panel)
        """
        # Keep original resolution for web streaming
        frame_display = frame.copy()
        
        # Draw ROI overlay if set
        self._draw_roi_overlay(frame_display)
        
        return frame_display

    def render(self, frame: np.ndarray, analysis: FrameAnalysis) -> np.ndarray:
        """
        Render complete UI (frame + panel).
        
        Used by the standalone desktop thermal_monitor.py.
        
        Args:
            frame: Camera frame
            analysis: Latest frame analysis
            
        Returns:
            Combined display frame
        """
        # Resize frame to standard size
        frame_display = cv2.resize(frame, (self.frame_width, self.frame_height))
        
        # Draw ROI overlay
        self._draw_roi_overlay(frame_display)
        
        # Get session stats
        stats = self.analyzer.get_statistics()
        
        # Build panel
        panel = self._draw_panel(analysis, stats)
        
        # Border strip between frame and panel
        border_strip = np.full((self.frame_height, 2, 3), BORDER, dtype=np.uint8)
        
        # Combine
        combined = np.hstack([frame_display, border_strip, panel])
        
        return combined

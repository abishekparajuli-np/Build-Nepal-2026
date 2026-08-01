"""
Vegetation index computation module for FarmWatch.

Contains two classes:
  - VegetationIndexCalculator: rasterio-based index computation from GeoTIFF
    (used by the orthomosaic pipeline)
  - VARIVideoAnalyzer: per-frame VARI computation from raw BGR images
    (used by the video analysis pipeline)
"""
import csv
import logging
import os
from pathlib import Path
from typing import Dict, Optional, Tuple, Any, List

import cv2
import numpy as np

logger = logging.getLogger(__name__)


# ============================================================================
# VegetationIndexCalculator — GeoTIFF-based (existing orthomosaic workflow)
# ============================================================================

class VegetationIndexCalculator:
    """Computes various vegetation indices from multi-band GeoTIFF."""
    
    def __init__(self, input_tif: str, output_dir: str):
        self.input_tif = Path(input_tif)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def _read_bands(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, dict, Any]:
        """Reads RGB bands and returns as float32."""
        import rasterio
        from rasterio.transform import Affine
        with rasterio.open(self.input_tif) as src:
            r = src.read(1).astype(np.float32)
            g = src.read(2).astype(np.float32)
            b = src.read(3).astype(np.float32)
            meta = src.meta.copy()
            transform = src.transform
            return r, g, b, meta, transform

    def compute_index(self, index_name: str) -> Optional[str]:
        """Computes selected index and saves to GeoTIFF."""
        try:
            import rasterio
            r, g, b, meta, transform = self._read_bands()
            epsilon = 1e-6
            
            if index_name.lower() == 'vari':
                denom = (g + r - b + epsilon)
                idx = (g - r) / denom
            elif index_name.lower() == 'exg':
                idx = 2 * g - r - b
            elif index_name.lower() == 'mgrvi':
                denom = (g**2 + r**2 + epsilon)
                idx = (g**2 - r**2) / denom
            elif index_name.lower() == 'gli':
                denom = (2 * g + r + b + epsilon)
                idx = (2 * g - r - b) / denom
            else:
                logger.error(f"Unknown index {index_name}")
                return None
                
            idx = np.nan_to_num(idx, nan=0.0, posinf=1.0, neginf=-1.0)
            
            meta.update({
                'count': 1,
                'dtype': 'float32',
                'driver': 'GTiff'
            })
            
            out_path = self.output_dir / f"{index_name.lower()}_map.tif"
            with rasterio.open(out_path, 'w', **meta) as dst:
                dst.write(idx, 1)
                
            logger.info(f"Successfully computed {index_name} index")
            return str(out_path)
            
        except Exception as e:
            logger.exception("Failed to compute index")
            return None
            
    def compute_stats(self, index_tif: str) -> Dict[str, Any]:
        """Computes statistical summary of the index map."""
        try:
            import rasterio
            with rasterio.open(index_tif) as src:
                data = src.read(1)
                
            valid_data = data[~np.isnan(data) & (data != 0)]
            
            if valid_data.size == 0:
                return {}
                
            stats = {
                'mean': float(np.mean(valid_data)),
                'std': float(np.std(valid_data)),
                'min': float(np.min(valid_data)),
                'max': float(np.max(valid_data)),
                'p25': float(np.percentile(valid_data, 25)),
                'p50': float(np.percentile(valid_data, 50)),
                'p75': float(np.percentile(valid_data, 75)),
            }
            return stats
            
        except Exception as e:
            logger.exception("Failed to compute stats")
            return {}


# ============================================================================
# VARIVideoAnalyzer — Per-frame VARI from raw BGR images (video pipeline)
# ============================================================================

class VARIVideoAnalyzer:
    """
    Computes VARI (Visible Atmospherically Resistant Index) per frame
    from raw BGR images. Produces heatmaps, raw arrays, CSV aggregate,
    and trend plots.
    
    VARI = (G - R) / (G + R - B + ε)
    
    Range: approximately [-1, 1]
    Interpretation: higher values = denser vegetation
    """
    
    def __init__(self, output_dir: str):
        """
        Initialize VARIVideoAnalyzer.
        
        Args:
            output_dir: Directory to save VARI outputs.
        """
        self.output_dir = Path(output_dir)
        self.heatmap_dir = self.output_dir / "vari_heatmaps"
        self.npy_dir = self.output_dir / "vari_npy"
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.heatmap_dir.mkdir(parents=True, exist_ok=True)
        self.npy_dir.mkdir(parents=True, exist_ok=True)
        
        # Per-frame stats collected during analysis
        self.frame_stats: List[Dict[str, Any]] = []
        # Raw VARI arrays indexed by frame number
        self.vari_arrays: Dict[int, np.ndarray] = {}
    
    def compute_vari(self, image: np.ndarray) -> np.ndarray:
        """
        Compute per-pixel VARI from a BGR image.
        
        Args:
            image: BGR image (uint8, shape HxWx3).
            
        Returns:
            2D float32 array of VARI values.
        """
        # Normalize channels to [0, 1] float32
        img_f = image.astype(np.float32) / 255.0
        
        b = img_f[:, :, 0]  # OpenCV BGR order
        g = img_f[:, :, 1]
        r = img_f[:, :, 2]
        
        epsilon = 1e-6
        denominator = g + r - b + epsilon
        vari = (g - r) / denominator
        
        # Clamp to valid range and handle edge cases
        vari = np.nan_to_num(vari, nan=0.0, posinf=1.0, neginf=-1.0)
        vari = np.clip(vari, -1.0, 1.0)
        
        return vari
    
    def _create_heatmap(self, vari: np.ndarray, frame_idx: int) -> str:
        """
        Create a colorized VARI heatmap using RdYlGn colormap.
        
        Args:
            vari: 2D float32 VARI array.
            frame_idx: Frame index for naming.
            
        Returns:
            Path to saved heatmap image.
        """
        try:
            import matplotlib
            matplotlib.use('Agg')  # Non-interactive backend
            import matplotlib.pyplot as plt
            
            # Normalize VARI to [0, 1] for colormap
            normalized = np.clip((vari + 1.0) / 2.0, 0, 1)
            
            # Apply RdYlGn colormap (use colormaps[] API for matplotlib 3.9+)
            cmap = matplotlib.colormaps['RdYlGn']
            rgba = cmap(normalized)
            rgb = (rgba[:, :, :3] * 255).astype(np.uint8)
            
            # Save with matplotlib for proper colorbar
            fig, ax = plt.subplots(1, 1, figsize=(10, 8))
            im = ax.imshow(vari, cmap='RdYlGn', vmin=-0.5, vmax=0.5)
            ax.set_title(f'VARI Heatmap — Frame {frame_idx}', fontsize=14,
                         fontweight='bold')
            ax.axis('off')
            plt.colorbar(im, ax=ax, label='VARI', shrink=0.8)
            
            out_path = str(self.heatmap_dir / f"vari_frame_{frame_idx:05d}.png")
            fig.savefig(out_path, dpi=100, bbox_inches='tight',
                        facecolor='white', edgecolor='none')
            plt.close(fig)
            
            return out_path
            
        except ImportError:
            # Fallback: OpenCV colormap
            normalized = np.clip((vari + 1.0) / 2.0 * 255, 0, 255).astype(np.uint8)
            colored = cv2.applyColorMap(normalized, cv2.COLORMAP_SUMMER)
            out_path = str(self.heatmap_dir / f"vari_frame_{frame_idx:05d}.png")
            cv2.imwrite(out_path, colored)
            return out_path
    
    def analyze_frame(self, image: np.ndarray, frame_idx: int,
                      save_heatmap: bool = True,
                      save_npy: bool = True) -> Dict[str, Any]:
        """
        Analyze a single frame: compute VARI, generate heatmap, save raw array.
        
        Args:
            image: BGR image (uint8).
            frame_idx: Frame index (for naming and tracking).
            save_heatmap: Whether to save a colorized heatmap.
            save_npy: Whether to save the raw VARI array as .npy.
            
        Returns:
            Dict with per-frame statistics.
        """
        vari = self.compute_vari(image)
        self.vari_arrays[frame_idx] = vari
        
        # Compute stats (ignore near-zero pixels that are likely background)
        valid_mask = np.abs(vari) > 0.001
        valid_pixels = vari[valid_mask]
        
        if valid_pixels.size > 0:
            stats = {
                'frame_idx': frame_idx,
                'mean': float(np.mean(valid_pixels)),
                'median': float(np.median(valid_pixels)),
                'std': float(np.std(valid_pixels)),
                'min': float(np.min(valid_pixels)),
                'max': float(np.max(valid_pixels)),
                'p25': float(np.percentile(valid_pixels, 25)),
                'p75': float(np.percentile(valid_pixels, 75)),
                'valid_pixel_ratio': float(valid_mask.sum() / vari.size),
                'vegetation_ratio': float((vari > 0.1).sum() / vari.size),
            }
        else:
            stats = {
                'frame_idx': frame_idx,
                'mean': 0.0, 'median': 0.0, 'std': 0.0,
                'min': 0.0, 'max': 0.0,
                'p25': 0.0, 'p75': 0.0,
                'valid_pixel_ratio': 0.0,
                'vegetation_ratio': 0.0,
            }
        
        # Save outputs
        if save_heatmap:
            stats['heatmap_path'] = self._create_heatmap(vari, frame_idx)
        
        if save_npy:
            npy_path = str(self.npy_dir / f"vari_frame_{frame_idx:05d}.npy")
            np.save(npy_path, vari)
            stats['npy_path'] = npy_path
        
        self.frame_stats.append(stats)
        return stats
    
    def analyze_frames(self, frame_paths: List[str],
                       save_heatmaps: bool = True,
                       save_npy: bool = True) -> List[Dict[str, Any]]:
        """
        Analyze multiple frames sequentially.
        
        Args:
            frame_paths: List of paths to frame images.
            save_heatmaps: Whether to save colorized heatmaps.
            save_npy: Whether to save raw VARI arrays.
            
        Returns:
            List of per-frame statistics dicts.
        """
        self.frame_stats = []
        self.vari_arrays = {}
        
        for idx, path in enumerate(frame_paths):
            image = cv2.imread(path)
            if image is None:
                logger.warning(f"Cannot read frame: {path}")
                continue
            
            stats = self.analyze_frame(image, idx, save_heatmaps, save_npy)
            logger.debug(f"Frame {idx}: VARI mean={stats['mean']:.4f}, "
                         f"vegetation={stats['vegetation_ratio']:.2%}")
        
        logger.info(f"VARI analysis complete: {len(self.frame_stats)} frames processed")
        return self.frame_stats
    
    def export_csv(self, output_path: Optional[str] = None) -> str:
        """
        Export per-frame VARI statistics to CSV.
        
        Args:
            output_path: Custom output path. Defaults to output_dir/vari_stats.csv.
            
        Returns:
            Path to the CSV file.
        """
        if not self.frame_stats:
            logger.warning("No frame stats to export")
            return ""
        
        if output_path is None:
            output_path = str(self.output_dir / "vari_stats.csv")
        
        # Determine fields (exclude paths for cleaner CSV)
        exclude_keys = {'heatmap_path', 'npy_path'}
        fieldnames = [k for k in self.frame_stats[0].keys()
                      if k not in exclude_keys]
        
        with open(output_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames,
                                    extrasaction='ignore')
            writer.writeheader()
            for row in self.frame_stats:
                writer.writerow({k: v for k, v in row.items()
                                 if k not in exclude_keys})
        
        logger.info(f"Exported VARI stats CSV: {output_path}")
        return output_path
    
    def export_trend_plot(self, output_path: Optional[str] = None) -> str:
        """
        Generate a line plot of VARI trend over frame index.
        
        Args:
            output_path: Custom output path. Defaults to output_dir/vari_trend.png.
            
        Returns:
            Path to the plot image.
        """
        if not self.frame_stats:
            logger.warning("No frame stats to plot")
            return ""
        
        if output_path is None:
            output_path = str(self.output_dir / "vari_trend.png")
        
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            
            frames = [s['frame_idx'] for s in self.frame_stats]
            means = [s['mean'] for s in self.frame_stats]
            medians = [s['median'] for s in self.frame_stats]
            p25s = [s['p25'] for s in self.frame_stats]
            p75s = [s['p75'] for s in self.frame_stats]
            veg_ratios = [s['vegetation_ratio'] for s in self.frame_stats]
            
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
            fig.suptitle('VARI Analysis — Frame-by-Frame Trend',
                         fontsize=16, fontweight='bold')
            
            # Upper plot: VARI values
            ax1.fill_between(frames, p25s, p75s, alpha=0.2, color='green',
                             label='P25-P75 range')
            ax1.plot(frames, means, 'g-', linewidth=2, label='Mean VARI',
                     marker='o', markersize=3)
            ax1.plot(frames, medians, 'g--', linewidth=1, alpha=0.7,
                     label='Median VARI')
            ax1.axhline(y=0.1, color='orange', linestyle=':', alpha=0.5,
                        label='Vegetation threshold (0.1)')
            ax1.axhline(y=0.0, color='gray', linestyle='-', alpha=0.3)
            ax1.set_ylabel('VARI Value')
            ax1.legend(loc='upper right', fontsize=9)
            ax1.grid(True, alpha=0.3)
            ax1.set_ylim(-0.5, 0.5)
            
            # Lower plot: vegetation coverage
            ax2.bar(frames, veg_ratios, color='forestgreen', alpha=0.7,
                    label='Vegetation ratio (VARI > 0.1)')
            ax2.set_xlabel('Frame Index')
            ax2.set_ylabel('Vegetation Coverage')
            ax2.legend(loc='upper right', fontsize=9)
            ax2.grid(True, alpha=0.3)
            ax2.set_ylim(0, 1)
            
            plt.tight_layout()
            fig.savefig(output_path, dpi=150, bbox_inches='tight',
                        facecolor='white', edgecolor='none')
            plt.close(fig)
            
            logger.info(f"Exported VARI trend plot: {output_path}")
            return output_path
            
        except ImportError:
            logger.warning("matplotlib not available, skipping trend plot")
            return ""
    
    def compute_summary(self) -> Dict[str, Any]:
        """
        Compute aggregate summary statistics across all analyzed frames.
        
        Returns:
            Dict with summary statistics.
        """
        if not self.frame_stats:
            return {}
        
        all_means = [s['mean'] for s in self.frame_stats]
        all_veg = [s['vegetation_ratio'] for s in self.frame_stats]
        
        summary = {
            'num_frames': len(self.frame_stats),
            'overall_vari_mean': float(np.mean(all_means)),
            'overall_vari_std': float(np.std(all_means)),
            'overall_vari_min': float(np.min(all_means)),
            'overall_vari_max': float(np.max(all_means)),
            'overall_vari_median': float(np.median(all_means)),
            'avg_vegetation_ratio': float(np.mean(all_veg)),
            'min_vegetation_ratio': float(np.min(all_veg)),
            'max_vegetation_ratio': float(np.max(all_veg)),
            'health_assessment': self._assess_health(float(np.mean(all_means)),
                                                      float(np.mean(all_veg))),
        }
        
        return summary
    
    def _assess_health(self, mean_vari: float,
                       avg_vegetation: float) -> str:
        """Simple text-based health assessment."""
        if mean_vari > 0.2 and avg_vegetation > 0.5:
            return "Healthy — Dense vegetation with strong VARI signal"
        elif mean_vari > 0.1 and avg_vegetation > 0.3:
            return "Moderate — Vegetation present but may show stress"
        elif mean_vari > 0.05:
            return "Stressed — Low vegetation index, possible drought/nutrient deficiency"
        else:
            return "Critical — Very low vegetation signal, significant stress or bare soil"

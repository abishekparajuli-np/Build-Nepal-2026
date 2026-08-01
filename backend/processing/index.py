"""
Vegetation index computation module for FarmWatch.
"""
import logging
from pathlib import Path
from typing import Dict, Optional, Tuple, Any

import numpy as np
import rasterio
from rasterio.transform import Affine

logger = logging.getLogger(__name__)

class VegetationIndexCalculator:
    """Computes various vegetation indices from multi-band GeoTIFF."""
    
    def __init__(self, input_tif: str, output_dir: str):
        self.input_tif = Path(input_tif)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def _read_bands(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, dict, Affine]:
        """Reads RGB bands and returns as float32."""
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

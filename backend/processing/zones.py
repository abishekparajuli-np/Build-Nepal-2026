"""
Zone classification module for FarmWatch.
"""
import logging
import uuid
from pathlib import Path
from typing import Dict, Any

import numpy as np
import rasterio
from rasterio.features import shapes
import geopandas as gpd
from shapely.geometry import shape

logger = logging.getLogger(__name__)

class ZoneClassifier:
    """Classifies vegetation indices into healthy/moderate/stressed zones."""
    
    def __init__(self, index_tif: str, output_dir: str):
        self.index_tif = Path(index_tif)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def classify(self) -> str:
        """Threshold classification and polygonization."""
        try:
            with rasterio.open(self.index_tif) as src:
                data = src.read(1)
                transform = src.transform
                crs = src.crs

            # Classification rules (example values for VARI)
            # stressed (<0.05), moderate (0.05-0.20), healthy (>=0.20)
            classes = np.zeros_like(data, dtype=np.uint8)
            classes[(data < 0.05)] = 1  # stressed
            classes[(data >= 0.05) & (data < 0.20)] = 2  # moderate
            classes[(data >= 0.20)] = 3  # healthy
            
            # Mask out 0 (background)
            mask = data != 0
            
            results = []
            for geom, val in shapes(classes, mask=mask, transform=transform, connectivity=8):
                class_id = int(val)
                class_name = {1: 'stressed', 2: 'moderate', 3: 'healthy'}.get(class_id, 'unknown')
                poly = shape(geom)
                
                # Filter small artifacts
                if poly.area < 1.0: # Minimum area in square meters (depends on projection)
                    continue
                    
                convex_hull_ratio = poly.area / poly.convex_hull.area if poly.convex_hull.area > 0 else 1.0
                
                results.append({
                    'zone_id': str(uuid.uuid4()),
                    'class': class_name,
                    'area_m2': poly.area,
                    'convex_hull_ratio': convex_hull_ratio,
                    'geometry': poly
                })
                
            gdf = gpd.GeoDataFrame(results, crs=crs)
            # Centroid calculations might require projected CRS, suppress warning or reproject
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                gdf['centroid'] = gdf.geometry.centroid.apply(lambda p: f"{p.x},{p.y}")

            out_file = self.output_dir / "zones.geojson"
            gdf.to_file(out_file, driver='GeoJSON')
            logger.info(f"Exported {len(gdf)} zones to {out_file}")
            
            return str(out_file)
            
        except Exception as e:
            logger.exception("Failed to classify zones")
            return ""

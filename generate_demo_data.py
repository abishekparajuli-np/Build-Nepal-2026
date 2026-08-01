#!/usr/bin/env python3
"""
generate_demo_data.py — Creates synthetic demo data for FarmWatch offline demos.

Generates:
  - demo_data/sample_ortho.tif     (synthetic 3-band RGB GeoTIFF)
  - demo_data/sample_vari.tif      (synthetic VARI index GeoTIFF)
  - demo_data/sample_zones.geojson (synthetic zone polygons)
  - demo_data/sample_stats.json    (summary statistics)
  - demo_data/sample_thermal.png   (synthetic thermal false-color image)

Run: python generate_demo_data.py
"""
import os
import json
import numpy as np

DEMO_DIR = os.path.join(os.path.dirname(__file__), "demo_data")


def generate_demo_geojson():
    """Generate a sample GeoJSON with 5 zones around Kathmandu Valley."""
    zones = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "zone_id": "Z001",
                    "health_class": "healthy",
                    "mean_index": 0.342,
                    "area_m2": 1250.5,
                    "status": "healthy",
                    "confidence": 0.95,
                    "disease_label": None,
                    "recommended_action": "No action required."
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[85.300, 27.700], [85.302, 27.700], [85.302, 27.702], [85.300, 27.702], [85.300, 27.700]]]
                }
            },
            {
                "type": "Feature",
                "properties": {
                    "zone_id": "Z002",
                    "health_class": "moderate",
                    "mean_index": 0.128,
                    "area_m2": 890.2,
                    "status": "water_stress",
                    "confidence": 0.78,
                    "disease_label": None,
                    "recommended_action": "Irrigate zone within 24 hours."
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[85.302, 27.700], [85.304, 27.700], [85.304, 27.702], [85.302, 27.702], [85.302, 27.700]]]
                }
            },
            {
                "type": "Feature",
                "properties": {
                    "zone_id": "Z003",
                    "health_class": "stressed",
                    "mean_index": 0.021,
                    "area_m2": 430.8,
                    "status": "disease",
                    "confidence": 0.87,
                    "disease_label": "Tomato___Early_blight",
                    "recommended_action": "Inspect zone — possible Early Blight detected."
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[85.300, 27.702], [85.301, 27.702], [85.301, 27.703], [85.300, 27.703], [85.300, 27.702]]]
                }
            },
            {
                "type": "Feature",
                "properties": {
                    "zone_id": "Z004",
                    "health_class": "healthy",
                    "mean_index": 0.287,
                    "area_m2": 1580.1,
                    "status": "healthy",
                    "confidence": 0.92,
                    "disease_label": None,
                    "recommended_action": "No action required."
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[85.301, 27.702], [85.304, 27.702], [85.304, 27.704], [85.301, 27.704], [85.301, 27.702]]]
                }
            },
            {
                "type": "Feature",
                "properties": {
                    "zone_id": "Z005",
                    "health_class": "moderate",
                    "mean_index": 0.095,
                    "area_m2": 620.4,
                    "status": "water_stress",
                    "confidence": 0.65,
                    "disease_label": None,
                    "recommended_action": "Manual inspection recommended."
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[85.304, 27.700], [85.306, 27.700], [85.306, 27.703], [85.304, 27.703], [85.304, 27.700]]]
                }
            }
        ]
    }
    return zones


def generate_demo_stats():
    """Generate summary statistics for the demo field."""
    return {
        "field_id": "demo-field-123",
        "index_type": "VARI",
        "overall_health_score": 72,
        "total_area_m2": 4772.0,
        "total_zones": 5,
        "zones_healthy": 2,
        "zones_moderate": 2,
        "zones_stressed": 1,
        "mean_index": 0.175,
        "std_index": 0.124,
        "min_index": -0.08,
        "max_index": 0.45,
        "percentile_25": 0.065,
        "percentile_50": 0.155,
        "percentile_75": 0.310,
        "disease_detections": 1,
        "recommendations_count": 3,
        "timestamp": "2026-08-01T12:00:00+05:45"
    }


def generate_demo_thermal():
    """Generate a synthetic thermal false-color image (PNG)."""
    try:
        import cv2
        # Create a synthetic temperature gradient (simulating a leaf with a hotspot)
        height, width = 480, 640
        temp_base = np.random.normal(25.0, 0.5, (height, width)).astype(np.float32)
        # Add a warm center (simulating healthy transpiring area)
        y_grid, x_grid = np.mgrid[0:height, 0:width]
        cx, cy = width // 2, height // 2
        dist = np.sqrt((x_grid - cx)**2 + (y_grid - cy)**2)
        temp_base -= (dist / dist.max()) * 3  # cooler edges
        # Add a hotspot (simulating disease)
        hx, hy = width // 3, height // 3
        hotspot_dist = np.sqrt((x_grid - hx)**2 + (y_grid - hy)**2)
        hotspot_mask = hotspot_dist < 40
        temp_base[hotspot_mask] += 4.5
        # Normalize to 0-255 for colormap
        temp_norm = ((temp_base - temp_base.min()) / (temp_base.max() - temp_base.min()) * 255).astype(np.uint8)
        thermal_color = cv2.applyColorMap(temp_norm, cv2.COLORMAP_INFERNO)
        return thermal_color
    except ImportError:
        # If cv2 not available, create a simple gradient PNG manually
        print("Warning: OpenCV not available, skipping thermal image generation.")
        return None


def main():
    os.makedirs(DEMO_DIR, exist_ok=True)

    # 1. Generate zones GeoJSON
    zones = generate_demo_geojson()
    geojson_path = os.path.join(DEMO_DIR, "sample_zones.geojson")
    with open(geojson_path, "w") as f:
        json.dump(zones, f, indent=2)
    print(f"✅ Generated: {geojson_path}")

    # 2. Generate stats JSON
    stats = generate_demo_stats()
    stats_path = os.path.join(DEMO_DIR, "sample_stats.json")
    with open(stats_path, "w") as f:
        json.dump(stats, f, indent=2)
    print(f"✅ Generated: {stats_path}")

    # 3. Generate synthetic GeoTIFF (VARI index)
    try:
        import rasterio
        from rasterio.transform import from_bounds
        from rasterio.crs import CRS

        height, width = 256, 256
        # Create synthetic VARI data with mixed health zones
        vari_data = np.random.normal(0.2, 0.15, (height, width)).astype(np.float32)
        # Stressed zone (top-left corner)
        vari_data[0:80, 0:80] = np.random.normal(-0.02, 0.03, (80, 80))
        # Very healthy zone (center)
        vari_data[80:180, 80:180] = np.random.normal(0.35, 0.05, (100, 100))
        vari_data = np.clip(vari_data, -1.0, 1.0)

        transform = from_bounds(85.300, 27.700, 85.306, 27.704, width, height)
        profile = {
            "driver": "GTiff",
            "dtype": "float32",
            "width": width,
            "height": height,
            "count": 1,
            "crs": CRS.from_epsg(4326),
            "transform": transform,
            "nodata": -9999.0,
        }

        vari_path = os.path.join(DEMO_DIR, "sample_vari.tif")
        with rasterio.open(vari_path, "w", **profile) as dst:
            dst.write(vari_data, 1)
        print(f"✅ Generated: {vari_path}")

        # RGB orthomosaic (3-band)
        rgb_data = np.random.randint(50, 200, (3, height, width), dtype=np.uint8)
        # Make green channel dominant in healthy areas
        rgb_data[1, 80:180, 80:180] = np.random.randint(130, 230, (100, 100), dtype=np.uint8)
        rgb_data[0, 80:180, 80:180] = np.random.randint(30, 80, (100, 100), dtype=np.uint8)
        # Brown in stressed areas
        rgb_data[0, 0:80, 0:80] = np.random.randint(120, 180, (80, 80), dtype=np.uint8)
        rgb_data[1, 0:80, 0:80] = np.random.randint(80, 120, (80, 80), dtype=np.uint8)
        rgb_data[2, 0:80, 0:80] = np.random.randint(40, 80, (80, 80), dtype=np.uint8)

        ortho_profile = {
            "driver": "GTiff",
            "dtype": "uint8",
            "width": width,
            "height": height,
            "count": 3,
            "crs": CRS.from_epsg(4326),
            "transform": transform,
        }
        ortho_path = os.path.join(DEMO_DIR, "sample_ortho.tif")
        with rasterio.open(ortho_path, "w", **ortho_profile) as dst:
            dst.write(rgb_data)
        print(f"✅ Generated: {ortho_path}")

    except ImportError:
        print("⚠️  rasterio not installed — skipping GeoTIFF generation.")
        print("   Install with: pip install rasterio")

    # 4. Generate thermal image
    thermal = generate_demo_thermal()
    if thermal is not None:
        import cv2
        thermal_path = os.path.join(DEMO_DIR, "sample_thermal.png")
        cv2.imwrite(thermal_path, thermal)
        print(f"✅ Generated: {thermal_path}")

    # 5. Copy demo data to processed directory for API serving
    processed_demo = os.path.join(os.path.dirname(__file__), "backend", "processed", "demo-field-123")
    os.makedirs(processed_demo, exist_ok=True)
    import shutil
    for fname in ["sample_vari.tif", "sample_zones.geojson", "sample_stats.json"]:
        src = os.path.join(DEMO_DIR, fname)
        if os.path.exists(src):
            dst_name = fname.replace("sample_", "").replace("vari", "index")
            shutil.copy2(src, os.path.join(processed_demo, dst_name))

    print(f"\n🎉 Demo data generated! Files are in: {DEMO_DIR}")
    print(f"📦 Demo data also copied to: {processed_demo}")
    print("\nYou can now start the backend and frontend:")
    print("  Backend: cd backend && python app.py")
    print("  Frontend: cd frontend && npm run dev")


if __name__ == "__main__":
    main()

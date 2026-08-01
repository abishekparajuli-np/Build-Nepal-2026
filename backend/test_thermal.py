#!/usr/bin/env python3
"""
Test script for thermal analysis module.

Tests basic functionality without requiring a live camera stream.
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2
import numpy as np
from processing.thermal import ThermalAnalyzer
from processing.thermal_stream import ThermalStreamAnalyzer, StreamConfig


def create_synthetic_thermal_frame(width=320, height=240, base_temp=28.0, variation=5.0):
    """
    Create a synthetic thermal frame for testing.
    
    Args:
        width: Frame width
        height: Frame height
        base_temp: Base temperature in °C
        variation: Temperature variation range
        
    Returns:
        BGR frame with thermal colormap
    """
    # Create temperature gradient
    temp_map = np.zeros((height, width), dtype=np.float32)
    
    # Add some spatial variation (simulate canopy hotspots)
    y_coords, x_coords = np.mgrid[0:height, 0:width]
    
    # Gradient + noise
    temp_map = base_temp + (y_coords / height) * variation
    temp_map += np.random.randn(height, width) * 0.5
    
    # Add a "hotspot" in the center
    center_y, center_x = height // 2, width // 2
    y_dist = (y_coords - center_y) ** 2
    x_dist = (x_coords - center_x) ** 2
    dist = np.sqrt(y_dist + x_dist)
    hotspot = 3.0 * np.exp(-dist / 30.0)
    temp_map += hotspot
    
    # Convert to color using HSV colormap
    t_min, t_max = 20.0, 45.0
    normalized = np.clip((temp_map - t_min) / (t_max - t_min), 0, 1)
    
    # Create HSV image (hue from blue to red)
    hue = (1.0 - normalized) * 120  # 120° (blue/green) to 0° (red)
    hsv = np.zeros((height, width, 3), dtype=np.uint8)
    hsv[:, :, 0] = hue.astype(np.uint8)
    hsv[:, :, 1] = 255  # Full saturation
    hsv[:, :, 2] = 255  # Full value
    
    # Convert to BGR
    bgr = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    
    return bgr, temp_map


def test_thermal_analyzer():
    """Test basic ThermalAnalyzer functionality."""
    print("=" * 60)
    print("Testing ThermalAnalyzer")
    print("=" * 60)
    
    analyzer = ThermalAnalyzer(t_min=20.0, t_max=45.0, t_wet=25.0, t_dry=35.0)
    
    # Create synthetic frame
    frame, temp_map = create_synthetic_thermal_frame(base_temp=30.0)
    
    # Test rgb_to_temperature
    print("\n1. Testing RGB to temperature conversion...")
    converted_temp = analyzer.rgb_to_temperature(frame)
    print(f"   Temperature range: {np.min(converted_temp):.2f}°C - {np.max(converted_temp):.2f}°C")
    print(f"   Mean temperature: {np.mean(converted_temp):.2f}°C")
    
    # Test analyze_frame
    print("\n2. Testing frame analysis...")
    results = analyzer.analyze_frame(frame)
    print(f"   Canopy temperature: {results['temperature']['canopy']:.2f}°C")
    print(f"   CWSI: {results['indices']['cwsi']:.4f}")
    print(f"   Ig Index: {results['indices']['ig_index']:.4f}")
    print(f"   Stress level: {results['stress']['level']}")
    print(f"   Action: {results['stress']['action']}")
    
    # Test with ROI
    print("\n3. Testing with ROI...")
    roi = (80, 60, 240, 180)  # Center region
    results_roi = analyzer.analyze_frame(frame, roi=roi)
    print(f"   ROI canopy temperature: {results_roi['temperature']['roi']['mean']:.2f}°C")
    print(f"   ROI CWSI: {results_roi['indices']['cwsi']:.4f}")
    
    print("\n✓ ThermalAnalyzer tests passed")


def test_stream_analyzer():
    """Test ThermalStreamAnalyzer functionality."""
    print("\n" + "=" * 60)
    print("Testing ThermalStreamAnalyzer")
    print("=" * 60)
    
    config = StreamConfig(
        t_min=20.0,
        t_max=45.0,
        t_wet=25.0,
        t_dry=35.0,
        history_size=10
    )
    
    analyzer = ThermalStreamAnalyzer(config)
    
    print("\n1. Analyzing multiple frames...")
    
    # Simulate stream with varying stress levels
    stress_levels = [28.0, 28.5, 29.0, 30.0, 31.0, 32.0, 31.5, 31.0, 30.5, 30.0]
    
    for i, temp in enumerate(stress_levels):
        frame, _ = create_synthetic_thermal_frame(base_temp=temp)
        analysis = analyzer.analyze_frame(frame)
        
        print(f"   Frame {i+1}: T={analysis.canopy_temp:.2f}°C, "
              f"CWSI={analysis.cwsi:.4f}, {analysis.stress_level}")
    
    # Test trend analysis
    print("\n2. Testing trend analysis...")
    trend, trend_color = analyzer.get_trend()
    print(f"   Trend: {trend}")
    
    # Test statistics
    print("\n3. Testing statistics...")
    stats = analyzer.get_statistics()
    print(f"   Frames analyzed: {stats['frames_analyzed']}")
    print(f"   Average CWSI: {stats['avg_cwsi']:.4f}")
    print(f"   CWSI range: {stats['min_cwsi']:.4f} - {stats['max_cwsi']:.4f}")
    
    # Test CSV export
    print("\n4. Testing CSV export...")
    output_path = "/tmp/test_thermal_analysis.csv"
    analyzer.export_history_csv(output_path)
    if os.path.exists(output_path):
        print(f"   ✓ CSV exported to {output_path}")
        # Show first few lines
        with open(output_path, 'r') as f:
            lines = f.readlines()[:3]
            print("   CSV preview:")
            for line in lines:
                print(f"   {line.strip()}")
    
    print("\n✓ ThermalStreamAnalyzer tests passed")


def test_stress_assessment():
    """Test stress level assessment across CWSI range."""
    print("\n" + "=" * 60)
    print("Testing Stress Assessment")
    print("=" * 60)
    
    analyzer = ThermalAnalyzer()
    
    print("\n CWSI | Stress Level     | Action")
    print("-" * 60)
    
    test_cwsi_values = [0.0, 0.1, 0.3, 0.5, 0.7, 0.9]
    
    for cwsi in test_cwsi_values:
        stress = analyzer.assess_stress_level(cwsi)
        print(f" {cwsi:.1f}  | {stress['level']:16s} | {stress['action']}")
    
    print("\n✓ Stress assessment tests passed")


def main():
    """Run all tests."""
    print("\n" + "█" * 60)
    print("█  THERMAL ANALYSIS MODULE TEST SUITE")
    print("█" * 60)
    
    try:
        test_thermal_analyzer()
        test_stream_analyzer()
        test_stress_assessment()
        
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED ✓")
        print("=" * 60)
        
        print("\nTo test with real thermal camera stream:")
        print("  python thermal_monitor.py --url 'YOUR_STREAM_URL'")
        print("\nTo test with webcam:")
        print("  python thermal_monitor.py --url 0")
        
    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

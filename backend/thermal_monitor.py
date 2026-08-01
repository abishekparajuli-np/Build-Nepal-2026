#!/usr/bin/env python3
"""
Thermal Stream Monitor for Plant Stress Analysis.

Real-time CWSI (Crop Water Stress Index) monitoring from thermal camera streams.

Usage:
    python thermal_monitor.py --url "http://admin:12345@192.168.1.90:8081/live.flv"
    python thermal_monitor.py --url "http://admin:12345@192.168.1.90:8081/live.flv" --output ./results
    python thermal_monitor.py --url 0  # Use webcam for testing

Features:
    - Real-time CWSI calculation
    - ROI selection for targeted canopy analysis
    - Historical trend tracking
    - Session statistics export
    - Multiple thermal stress indices

Controls:
    - Click and drag: Select ROI
    - R: Reset session and ROI
    - S: Save analysis to CSV
    - Q: Quit

Thermal Camera Setup:
    For HikVision thermal cameras with phone streaming:
    1. Install "USB Camera" app on Android
    2. Enable IP camera server in app settings
    3. Set FLV streaming, user: admin, password: 12345
    4. Connect and get the stream URL
    5. Use that URL with this script
"""
import argparse
import logging
import os
import sys
import time

import cv2

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from processing.thermal_stream import ThermalStreamAnalyzer, StreamConfig
from processing.thermal_ui import ThermalMonitorUI

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("thermal_monitor")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Real-time thermal stream monitor with CWSI analysis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    # Stream settings
    parser.add_argument("--url", type=str, required=True,
                       help="Camera stream URL or device ID (0 for webcam)")
    parser.add_argument("--output", type=str, default=None,
                       help="Output directory for analysis results (optional)")
    
    # Temperature calibration
    parser.add_argument("--t_min", type=float, default=20.0,
                       help="Minimum temperature for scale (°C, default: 20.0)")
    parser.add_argument("--t_max", type=float, default=45.0,
                       help="Maximum temperature for scale (°C, default: 45.0)")
    parser.add_argument("--t_wet", type=float, default=25.0,
                       help="Wet baseline temperature (°C, well-watered, default: 25.0)")
    parser.add_argument("--t_dry", type=float, default=35.0,
                       help="Dry baseline temperature (°C, water-stressed, default: 35.0)")
    
    # Analysis settings
    parser.add_argument("--history_size", type=int, default=60,
                       help="Number of frames to keep in history (default: 60)")
    
    args = parser.parse_args()
    
    # Validate parameters
    if args.t_wet >= args.t_dry:
        logger.error("t_wet must be less than t_dry")
        sys.exit(1)
    
    # Setup configuration
    config = StreamConfig(
        t_min=args.t_min,
        t_max=args.t_max,
        t_wet=args.t_wet,
        t_dry=args.t_dry,
        history_size=args.history_size,
    )
    
    # Initialize analyzer and UI
    analyzer = ThermalStreamAnalyzer(config)
    ui = ThermalMonitorUI(analyzer)
    
    # Parse stream URL
    stream_url = args.url
    if stream_url.isdigit():
        stream_url = int(stream_url)
        logger.info(f"Using camera device: {stream_url}")
    else:
        logger.info(f"Connecting to stream: {stream_url}")
    
    # Connect to stream
    cap = cv2.VideoCapture(stream_url)
    if not cap.isOpened():
        logger.error(f"Failed to open stream: {stream_url}")
        sys.exit(1)
    
    logger.info("=" * 60)
    logger.info("Thermal Stream Monitor - CWSI Analysis")
    logger.info("=" * 60)
    logger.info(f"Temperature range: {config.t_min:.1f}°C - {config.t_max:.1f}°C")
    logger.info(f"CWSI baselines: Tw={config.t_wet:.1f}°C, Td={config.t_dry:.1f}°C")
    logger.info("")
    logger.info("Controls:")
    logger.info("  Click & Drag : Select ROI")
    logger.info("  R            : Reset session")
    logger.info("  S            : Save analysis to CSV")
    logger.info("  Q            : Quit")
    logger.info("=" * 60)
    
    frame_count = 0
    start_time = time.time()
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logger.warning("Failed to read frame, retrying...")
                time.sleep(0.1)
                continue
            
            frame_count += 1
            
            # Analyze frame
            analysis = analyzer.analyze_frame(frame, roi=ui.roi)
            
            # Render UI
            display_frame = ui.render(frame, analysis)
            
            # Show
            cv2.imshow("CWSI Thermal Monitor", display_frame)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                logger.info("Quit requested")
                break
            
            elif key == ord('r'):
                ui.roi = None
                analyzer.reset_session()
                logger.info("Session reset")
            
            elif key == ord('s'):
                if args.output:
                    os.makedirs(args.output, exist_ok=True)
                    timestamp = time.strftime("%Y%m%d_%H%M%S")
                    csv_path = os.path.join(args.output, f"thermal_analysis_{timestamp}.csv")
                    analyzer.export_history_csv(csv_path)
                    logger.info(f"Analysis saved to: {csv_path}")
                else:
                    logger.warning("No output directory specified (use --output)")
    
    except KeyboardInterrupt:
        logger.info("\nStream monitoring interrupted by user")
    
    except Exception as e:
        logger.exception(f"Error during monitoring: {e}")
    
    finally:
        # Cleanup
        elapsed = time.time() - start_time
        stats = analyzer.get_statistics()
        
        logger.info("\n" + "=" * 60)
        logger.info("Session Summary")
        logger.info("=" * 60)
        logger.info(f"Duration: {elapsed:.1f}s")
        logger.info(f"Frames analyzed: {frame_count}")
        logger.info(f"Average FPS: {frame_count / elapsed:.1f}")
        logger.info(f"Average CWSI: {stats.get('avg_cwsi', 0):.4f}")
        logger.info(f"CWSI range: {stats.get('min_cwsi', 0):.4f} - {stats.get('max_cwsi', 0):.4f}")
        
        # Save final results
        if args.output:
            os.makedirs(args.output, exist_ok=True)
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            csv_path = os.path.join(args.output, f"thermal_analysis_final_{timestamp}.csv")
            analyzer.export_history_csv(csv_path)
            logger.info(f"Final analysis saved to: {csv_path}")
        
        cap.release()
        cv2.destroyAllWindows()
        logger.info("Shutdown complete")


if __name__ == "__main__":
    main()

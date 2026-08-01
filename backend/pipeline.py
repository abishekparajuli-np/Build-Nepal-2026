"""
FarmWatch Video Analysis Pipeline Orchestrator.

Processes drone video footage through:
  1. Frame extraction (with blur/duplicate rejection)
  2. 3D point cloud reconstruction (SfM via OpenCV or pycolmap)
  3. VARI vegetation index analysis (per-frame + aggregates)
  4. VARI-colored point cloud projection (bonus)

Usage:
  python pipeline.py --input video.mp4 --output_dir ./results
  python pipeline.py --input ./frames_dir --output_dir ./results --mode both
  python pipeline.py --help
"""
import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Dict, Any, Optional

# Conditional tqdm import
try:
    from tqdm import tqdm
except ImportError:
    # Fallback: simple progress indicator
    class tqdm:
        def __init__(self, total=0, desc="", **kwargs):
            self.total = total
            self.desc = desc
            self.n = 0
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def update(self, n=1):
            self.n += n
            print(f"  [{self.n}/{self.total}] {self.desc}")
        def set_postfix_str(self, s): self.desc = s

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("pipeline")


def is_video_file(path: str) -> bool:
    """Check if a file is a video based on extension."""
    video_exts = {'.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm', '.m4v'}
    return os.path.isfile(path) and os.path.splitext(path)[1].lower() in video_exts


def run_pipeline(args) -> Dict[str, Any]:
    """
    Execute the full video analysis pipeline.
    
    Args:
        args: Parsed argparse namespace.
        
    Returns:
        Dict with pipeline results and output paths.
    """
    input_path = os.path.abspath(args.input)
    output_dir = os.path.abspath(args.output_dir)
    os.makedirs(output_dir, exist_ok=True)
    
    results: Dict[str, Any] = {
        "input": input_path,
        "output_dir": output_dir,
        "status": "running",
        "stages": {},
    }
    
    # Determine pipeline stages based on mode
    stages = ["Frame Extraction"]
    if args.mode in ('3d', 'both'):
        stages.append("3D Reconstruction")
    stages.append("VARI Analysis")
    if args.mode in ('3d', 'both'):
        stages.append("VARI Point Cloud Projection")
    stages.append("Summary Report")
    
    logger.info("=" * 60)
    logger.info("FarmWatch Video Analysis Pipeline")
    logger.info("=" * 60)
    logger.info(f"Input: {input_path}")
    logger.info(f"Output: {output_dir}")
    logger.info(f"Mode: {args.mode}")
    logger.info(f"Stages: {', '.join(stages)}")
    logger.info("=" * 60)
    
    frame_paths = []
    reconstruction_ply = ""
    reconstructor = None
    vari_analyzer = None
    
    with tqdm(total=len(stages), desc="Pipeline Progress") as pbar:
        
        # ====================================================================
        # Stage 1: Frame Extraction
        # ====================================================================
        pbar.set_postfix_str(stages[0])
        logger.info(f"\n{'='*40}\nStage 1: {stages[0]}\n{'='*40}")
        
        try:
            from drone.frame_extract import FrameExtractor
            
            frames_dir = os.path.join(output_dir, "frames")
            extractor = FrameExtractor(
                output_dir=frames_dir,
                blur_threshold=args.blur_threshold,
                ssim_threshold=args.ssim_threshold,
            )
            
            if is_video_file(input_path):
                frame_paths, extract_meta = extractor.extract_from_video(
                    input_path, fps=args.fps)
            elif os.path.isdir(input_path):
                frame_paths, extract_meta = extractor.extract_from_images(input_path)
            else:
                logger.error(f"Input is neither a video file nor a directory: {input_path}")
                results["status"] = "failed"
                results["error"] = "Invalid input path"
                return results
            
            if not frame_paths:
                logger.error("Zero usable frames after extraction and filtering")
                results["status"] = "failed"
                results["error"] = "No usable frames extracted"
                return results
            
            results["stages"]["frame_extraction"] = {
                "status": "complete",
                "num_frames": len(frame_paths),
                "metadata": extract_meta,
            }
            logger.info(f"✓ Frame extraction: {len(frame_paths)} usable frames")
            
        except Exception as e:
            logger.exception("Frame extraction failed")
            results["status"] = "failed"
            results["stages"]["frame_extraction"] = {
                "status": "failed", "error": str(e)
            }
            return results
        
        pbar.update(1)
        
        # ====================================================================
        # Stage 2: 3D Reconstruction (if mode is 3d or both)
        # ====================================================================
        if args.mode in ('3d', 'both'):
            pbar.set_postfix_str("3D Reconstruction")
            logger.info(f"\n{'='*40}\nStage 2: 3D Reconstruction\n{'='*40}")
            
            try:
                from processing.reconstruct import Reconstructor
                
                recon_dir = os.path.join(output_dir, "reconstruction")
                os.makedirs(recon_dir, exist_ok=True)
                
                reconstructor = Reconstructor(
                    output_dir=recon_dir,
                    fov_degrees=args.fov,
                )
                
                if len(frame_paths) < 2:
                    logger.warning("Need at least 2 frames for 3D reconstruction")
                    results["stages"]["reconstruction"] = {
                        "status": "skipped",
                        "reason": "Need at least 2 frames",
                    }
                else:
                    # Try pycolmap first, then fall back to OpenCV SfM
                    frames_image_dir = os.path.dirname(frame_paths[0])
                    reconstruction_ply = reconstructor.run_pycolmap(frames_image_dir)
                    
                    if not reconstruction_ply:
                        logger.info("pycolmap not available, using OpenCV SfM fallback")
                        reconstruction_ply = reconstructor.run_sfm(
                            frame_paths,
                            feature_type=args.feature_type,
                            match_type="sequential",
                        )
                    
                    if reconstruction_ply:
                        results["stages"]["reconstruction"] = {
                            "status": "complete",
                            "ply_path": reconstruction_ply,
                            "num_cameras": len(reconstructor.camera_poses),
                            "num_points": len(reconstructor.points_3d) if reconstructor.points_3d is not None else 0,
                        }
                        logger.info(f"✓ 3D reconstruction: {reconstruction_ply}")
                    else:
                        results["stages"]["reconstruction"] = {
                            "status": "failed",
                            "reason": "Both pycolmap and OpenCV SfM failed",
                        }
                        logger.warning("✗ 3D reconstruction failed — continuing with VARI analysis")
                
            except Exception as e:
                logger.exception("3D reconstruction failed")
                results["stages"]["reconstruction"] = {
                    "status": "failed", "error": str(e)
                }
            
            pbar.update(1)
        
        # ====================================================================
        # Stage 3: VARI Vegetation Index Analysis
        # ====================================================================
        pbar.set_postfix_str("VARI Analysis")
        logger.info(f"\n{'='*40}\nStage 3: VARI Analysis\n{'='*40}")
        
        try:
            from processing.index import VARIVideoAnalyzer
            
            vari_dir = os.path.join(output_dir, "vari")
            vari_analyzer = VARIVideoAnalyzer(output_dir=vari_dir)
            
            # Analyze all frames
            frame_stats = vari_analyzer.analyze_frames(
                frame_paths,
                save_heatmaps=True,
                save_npy=args.save_npy,
            )
            
            # Export CSV
            csv_path = vari_analyzer.export_csv()
            
            # Export trend plot
            plot_path = vari_analyzer.export_trend_plot()
            
            # Compute summary
            summary = vari_analyzer.compute_summary()
            
            # Save summary JSON
            summary_path = os.path.join(vari_dir, "vari_summary.json")
            with open(summary_path, 'w') as f:
                json.dump(summary, f, indent=2)
            
            results["stages"]["vari_analysis"] = {
                "status": "complete",
                "num_frames_analyzed": len(frame_stats),
                "csv_path": csv_path,
                "plot_path": plot_path,
                "summary": summary,
            }
            
            logger.info(f"✓ VARI analysis: {len(frame_stats)} frames")
            logger.info(f"  Mean VARI: {summary.get('overall_vari_mean', 0):.4f}")
            logger.info(f"  Avg vegetation coverage: {summary.get('avg_vegetation_ratio', 0):.1%}")
            logger.info(f"  Assessment: {summary.get('health_assessment', 'N/A')}")
            
        except Exception as e:
            logger.exception("VARI analysis failed")
            results["stages"]["vari_analysis"] = {
                "status": "failed", "error": str(e)
            }
        
        pbar.update(1)
        
        # ====================================================================
        # Stage 4: VARI Point Cloud Projection (if 3D was successful)
        # ====================================================================
        if args.mode in ('3d', 'both') and reconstruction_ply and vari_analyzer:
            pbar.set_postfix_str("VARI Point Cloud Projection")
            logger.info(f"\n{'='*40}\nStage 4: VARI Point Cloud Projection\n{'='*40}")
            
            try:
                if (reconstructor is not None and
                    reconstructor.points_3d is not None and
                    len(reconstructor.points_3d) > 0 and
                    vari_analyzer.vari_arrays):
                    
                    colored_ply = reconstructor.project_vari_to_3d(
                        reconstruction_ply,
                        vari_analyzer.vari_arrays,
                    )
                    
                    if colored_ply:
                        results["stages"]["vari_projection"] = {
                            "status": "complete",
                            "colored_ply_path": colored_ply,
                        }
                        logger.info(f"✓ VARI projection: {colored_ply}")
                    else:
                        results["stages"]["vari_projection"] = {
                            "status": "failed",
                            "reason": "Projection returned empty result",
                        }
                else:
                    results["stages"]["vari_projection"] = {
                        "status": "skipped",
                        "reason": "No 3D points or VARI data available",
                    }
                    
            except Exception as e:
                logger.exception("VARI projection failed")
                results["stages"]["vari_projection"] = {
                    "status": "failed", "error": str(e)
                }
            
            pbar.update(1)
        
        # ====================================================================
        # Stage 5: Summary Report
        # ====================================================================
        pbar.set_postfix_str("Summary Report")
        logger.info(f"\n{'='*40}\nStage 5: Summary Report\n{'='*40}")
        
        results["status"] = "complete"
        
        # Save full results JSON
        results_path = os.path.join(output_dir, "pipeline_results.json")
        with open(results_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        # Print summary
        logger.info("\n" + "=" * 60)
        logger.info("Pipeline Complete — Summary")
        logger.info("=" * 60)
        
        for stage_name, stage_result in results["stages"].items():
            status = stage_result.get("status", "unknown")
            icon = "✓" if status == "complete" else "✗" if status == "failed" else "⊘"
            logger.info(f"  {icon} {stage_name}: {status}")
        
        logger.info(f"\nResults saved to: {output_dir}")
        logger.info(f"Full results JSON: {results_path}")
        
        # List output files
        logger.info("\nOutput files:")
        for root, dirs, files in os.walk(output_dir):
            level = root.replace(output_dir, "").count(os.sep)
            indent = "  " * (level + 1)
            logger.info(f"{indent}{os.path.basename(root)}/")
            sub_indent = "  " * (level + 2)
            for file in sorted(files)[:20]:  # Limit output
                size_kb = os.path.getsize(os.path.join(root, file)) / 1024
                logger.info(f"{sub_indent}{file} ({size_kb:.1f} KB)")
            if len(files) > 20:
                logger.info(f"{sub_indent}... and {len(files) - 20} more files")
        
        pbar.update(1)
    
    return results


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="FarmWatch Video Analysis Pipeline — "
                    "3D Reconstruction + VARI Vegetation Analysis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze drone video (VARI only)
  python pipeline.py --input footage.mp4 --output_dir ./results --mode 2d

  # Full pipeline: 3D reconstruction + VARI + projection
  python pipeline.py --input footage.mp4 --output_dir ./results --mode both

  # Analyze pre-extracted frames
  python pipeline.py --input ./frames/ --output_dir ./results --mode 3d

  # Custom extraction settings
  python pipeline.py --input footage.mp4 --output_dir ./results \\
      --fps 2 --blur_threshold 50 --ssim_threshold 0.90
        """
    )
    
    parser.add_argument("--input", type=str, required=True,
                        help="Input video file path or directory of images")
    parser.add_argument("--output_dir", type=str, default="./results",
                        help="Output directory for all results (default: ./results)")
    parser.add_argument("--mode", choices=['2d', '3d', 'both'], default='both',
                        help="Pipeline mode: '2d' (VARI only), '3d' (reconstruction only), "
                             "'both' (full pipeline) (default: both)")
    
    # Frame extraction options
    extract_group = parser.add_argument_group("Frame Extraction")
    extract_group.add_argument("--fps", type=int, default=1,
                               help="Frames per second to extract from video (default: 1)")
    extract_group.add_argument("--blur_threshold", type=float, default=100.0,
                               help="Laplacian variance threshold for blur detection "
                                    "(lower = stricter, default: 100.0)")
    extract_group.add_argument("--ssim_threshold", type=float, default=0.95,
                               help="SSIM threshold for duplicate rejection "
                                    "(lower = keep more frames, default: 0.95)")
    
    # Reconstruction options
    recon_group = parser.add_argument_group("3D Reconstruction")
    recon_group.add_argument("--fov", type=float, default=60.0,
                             help="Assumed camera horizontal FOV in degrees "
                                  "(default: 60.0, DJI Tello ~82.6°)")
    recon_group.add_argument("--feature_type", choices=['sift', 'orb'],
                             default='sift',
                             help="Feature detector type (default: sift)")
    
    # VARI options
    vari_group = parser.add_argument_group("VARI Analysis")
    vari_group.add_argument("--index", choices=['vari', 'exg', 'mgrvi', 'gli'],
                            default='vari',
                            help="Vegetation index to compute (default: vari)")
    vari_group.add_argument("--save_npy", action='store_true', default=False,
                            help="Save raw VARI arrays as .npy files (default: False)")
    
    args = parser.parse_args()
    
    # Validate input
    if not os.path.exists(args.input):
        logger.error(f"Input path does not exist: {args.input}")
        sys.exit(1)
    
    start_time = time.time()
    
    try:
        results = run_pipeline(args)
        elapsed = time.time() - start_time
        
        logger.info(f"\nTotal pipeline time: {elapsed:.1f}s")
        
        if results["status"] == "complete":
            logger.info("Pipeline completed successfully ✓")
            sys.exit(0)
        else:
            logger.error(f"Pipeline failed: {results.get('error', 'unknown')}")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("\nPipeline interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.exception(f"Unhandled pipeline error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

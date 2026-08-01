"""
Orthomosaic stitching module for FarmWatch.
"""
import os
import subprocess
import logging
from pathlib import Path
from typing import Callable, Optional, List
import cv2

logger = logging.getLogger(__name__)

class OrthoStitcher:
    """Handles orthomosaic stitching using ODM or OpenCV fallback."""
    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def run_odm(self, image_dir: str, progress_callback: Optional[Callable[[float], None]] = None) -> Optional[str]:
        """Runs OpenDroneMap via Docker subprocess."""
        logger.info(f"Starting ODM stitching from {image_dir}")
        output_tif = self.output_dir / "odm_orthophoto" / "orthophoto.tif"
        
        cmd = [
            "docker", "run", "--rm",
            "-v", f"{Path(image_dir).absolute()}:/datasets/images",
            "-v", f"{self.output_dir.absolute()}:/datasets/odm_orthophoto",
            "opendronemap/odm",
            "--project-path", "/datasets",
            "--fast-orthophoto",
            "--feature-quality", "high",
            "--orthophoto-resolution", "2.0"
        ]
        
        try:
            if progress_callback:
                progress_callback(10.0)
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if process.stdout:
                for line in process.stdout:
                    logger.debug(f"ODM: {line.strip()}")
                
            process.wait()
            if process.returncode != 0:
                logger.error(f"ODM failed with return code {process.returncode}")
                return None
                
            if progress_callback:
                progress_callback(100.0)
                
            if output_tif.exists():
                return str(output_tif)
            else:
                logger.error("ODM succeeded but output tif not found.")
                return None
        except Exception as e:
            logger.exception("Error running ODM: %s", e)
            return None

    def run_opencv_fallback(self, image_paths: List[str]) -> Optional[str]:
        """Fallback to OpenCV stitching."""
        logger.info("Running OpenCV fallback stitching")
        images = []
        for p in image_paths:
            img = cv2.imread(p)
            if img is not None:
                images.append(img)
                
        if len(images) < 2:
            logger.error("Not enough images for OpenCV stitching")
            return None
            
        stitcher = cv2.Stitcher_create(cv2.Stitcher_SCANS)
        status, stitched = stitcher.stitch(images)
        
        if status != cv2.Stitcher_OK:
            logger.error(f"OpenCV stitching failed with status {status}")
            return None
            
        out_path = self.output_dir / "orthophoto_cv2.jpg"
        cv2.imwrite(str(out_path), stitched)
        return str(out_path)

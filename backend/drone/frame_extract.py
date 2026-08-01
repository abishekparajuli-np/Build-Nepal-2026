"""
Frame extraction module for FarmWatch.
Extracts frames from drone video, rejects blurry and near-duplicate frames.
"""
import os
import json
import logging
import subprocess
from typing import List, Dict, Any, Tuple
import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim

logger = logging.getLogger(__name__)

class FrameExtractor:
    """Extracts and filters frames from video files."""
    
    def __init__(self, output_dir: str):
        """
        Initialize FrameExtractor.
        
        Args:
            output_dir (str): Directory to save extracted frames.
        """
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        
    def _is_blurry(self, image: np.ndarray, threshold: float = 100.0) -> bool:
        """
        Check if an image is blurry using variance of Laplacian.
        
        Args:
            image (np.ndarray): BGR image.
            threshold (float): Blur threshold.
            
        Returns:
            bool: True if blurry, False otherwise.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        variance = cv2.Laplacian(gray, cv2.CV_64F).var()
        return variance < threshold

    def _is_duplicate(self, image1: np.ndarray, image2: np.ndarray, threshold: float = 0.95) -> bool:
        """
        Check if two images are near-duplicates using SSIM.
        
        Args:
            image1 (np.ndarray): First BGR image.
            image2 (np.ndarray): Second BGR image.
            threshold (float): SSIM threshold for similarity.
            
        Returns:
            bool: True if duplicates, False otherwise.
        """
        gray1 = cv2.cvtColor(image1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(image2, cv2.COLOR_BGR2GRAY)
        score, _ = ssim(gray1, gray2, full=True)
        return score > threshold

    def extract_from_video(self, video_path: str, fps: int = 1) -> Tuple[List[str], Dict[str, Any]]:
        """
        Extract frames from a video using FFmpeg, then filter them.
        
        Args:
            video_path (str): Path to the input video.
            fps (int): Frames per second to extract.
            
        Returns:
            Tuple[List[str], Dict[str, Any]]: List of valid frame paths and metadata.
        """
        logger.info(f"Extracting frames from {video_path} at {fps} fps")
        
        temp_dir = os.path.join(self.output_dir, "temp_extract")
        os.makedirs(temp_dir, exist_ok=True)
        
        # Run FFmpeg to extract frames
        ffmpeg_cmd = [
            "ffmpeg", "-i", video_path, "-vf", f"fps={fps}", 
            os.path.join(temp_dir, "frame_%05d.jpg")
        ]
        
        try:
            subprocess.run(ffmpeg_cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg extraction failed: {e.stderr.decode()}")
            return [], {"error": "FFmpeg extraction failed"}
            
        # Filter frames
        valid_frames = []
        metadata: Dict[str, Any] = {
            "source_video": video_path,
            "total_extracted": 0,
            "rejected_blur": 0,
            "rejected_duplicate": 0,
            "accepted": 0
        }
        
        extracted_files = sorted(os.listdir(temp_dir))
        metadata["total_extracted"] = len(extracted_files)
        
        prev_image = None
        
        for file in extracted_files:
            file_path = os.path.join(temp_dir, file)
            image = cv2.imread(file_path)
            
            if image is None:
                continue
                
            # Check blur
            if self._is_blurry(image):
                metadata["rejected_blur"] += 1
                os.remove(file_path)
                continue
                
            # Check duplicate
            if prev_image is not None and self._is_duplicate(image, prev_image):
                metadata["rejected_duplicate"] += 1
                os.remove(file_path)
                continue
                
            # Accept frame
            final_path = os.path.join(self.output_dir, file)
            os.rename(file_path, final_path)
            valid_frames.append(final_path)
            prev_image = image
            metadata["accepted"] += 1
            
        # Cleanup temp
        try:
            os.rmdir(temp_dir)
        except OSError:
            pass
            
        # Save metadata
        meta_path = os.path.join(self.output_dir, "extraction_meta.json")
        with open(meta_path, "w") as f:
            json.dump(metadata, f, indent=4)
            
        logger.info(f"Extraction complete: {metadata['accepted']} valid frames")
        return valid_frames, metadata

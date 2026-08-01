"""
Frame extraction module for FarmWatch.
Extracts frames from drone video, rejects blurry and near-duplicate frames.
Supports FFmpeg and OpenCV VideoCapture fallback.
"""
import os
import json
import logging
import subprocess
import shutil
from typing import List, Dict, Any, Tuple, Optional
import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim

logger = logging.getLogger(__name__)

class FrameExtractor:
    """Extracts and filters frames from video files."""
    
    def __init__(self, output_dir: str, blur_threshold: float = 100.0,
                 ssim_threshold: float = 0.95):
        """
        Initialize FrameExtractor.
        
        Args:
            output_dir (str): Directory to save extracted frames.
            blur_threshold (float): Laplacian variance below this = blurry.
            ssim_threshold (float): SSIM above this = duplicate.
        """
        self.output_dir = output_dir
        self.blur_threshold = blur_threshold
        self.ssim_threshold = ssim_threshold
        os.makedirs(self.output_dir, exist_ok=True)
        
    def _is_blurry(self, image: np.ndarray, threshold: Optional[float] = None) -> bool:
        """
        Check if an image is blurry using variance of Laplacian.
        
        Args:
            image (np.ndarray): BGR image.
            threshold (float): Blur threshold. Uses instance default if None.
            
        Returns:
            bool: True if blurry, False otherwise.
        """
        if threshold is None:
            threshold = self.blur_threshold
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        variance = cv2.Laplacian(gray, cv2.CV_64F).var()
        return variance < threshold

    def _is_duplicate(self, image1: np.ndarray, image2: np.ndarray,
                      threshold: Optional[float] = None) -> bool:
        """
        Check if two images are near-duplicates using SSIM.
        
        Args:
            image1 (np.ndarray): First BGR image.
            image2 (np.ndarray): Second BGR image.
            threshold (float): SSIM threshold for similarity. Uses instance default if None.
            
        Returns:
            bool: True if duplicates, False otherwise.
        """
        if threshold is None:
            threshold = self.ssim_threshold
        gray1 = cv2.cvtColor(image1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(image2, cv2.COLOR_BGR2GRAY)
        # Resize to match if needed (can happen with frame extraction variance)
        if gray1.shape != gray2.shape:
            h = min(gray1.shape[0], gray2.shape[0])
            w = min(gray1.shape[1], gray2.shape[1])
            gray1 = cv2.resize(gray1, (w, h))
            gray2 = cv2.resize(gray2, (w, h))
        score, _ = ssim(gray1, gray2, full=True)
        return score > threshold

    def _has_ffmpeg(self) -> bool:
        """Check if FFmpeg is available on the system."""
        try:
            subprocess.run(["ffmpeg", "-version"], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def _extract_frames_ffmpeg(self, video_path: str, fps: int,
                               temp_dir: str) -> List[str]:
        """Extract frames using FFmpeg subprocess."""
        ffmpeg_cmd = [
            "ffmpeg", "-i", video_path, "-vf", f"fps={fps}",
            "-q:v", "2",  # High quality JPEG
            os.path.join(temp_dir, "frame_%05d.jpg")
        ]
        
        try:
            subprocess.run(ffmpeg_cmd, check=True, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE)
            return sorted([
                os.path.join(temp_dir, f) for f in os.listdir(temp_dir)
                if f.endswith('.jpg')
            ])
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg extraction failed: {e.stderr.decode() if e.stderr else 'unknown error'}")
            return []

    def _extract_frames_opencv(self, video_path: str, fps: int,
                                temp_dir: str) -> List[str]:
        """
        Extract frames using OpenCV VideoCapture.
        Fallback when FFmpeg is not available.
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            logger.error(f"Failed to open video: {video_path}")
            return []
        
        video_fps = cap.get(cv2.CAP_PROP_FPS)
        if video_fps <= 0:
            video_fps = 30.0  # Assume 30fps if unknown
        
        frame_interval = max(1, int(round(video_fps / fps)))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        logger.info(f"Video: {video_fps:.1f} fps, {total_frames} total frames, "
                     f"extracting every {frame_interval} frames")
        
        extracted = []
        frame_idx = 0
        extract_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_idx % frame_interval == 0:
                out_path = os.path.join(temp_dir, f"frame_{extract_count:05d}.jpg")
                cv2.imwrite(out_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                extracted.append(out_path)
                extract_count += 1
            
            frame_idx += 1
        
        cap.release()
        logger.info(f"OpenCV extracted {extract_count} frames from {frame_idx} total")
        return extracted

    def extract_from_video(self, video_path: str, fps: int = 1) -> Tuple[List[str], Dict[str, Any]]:
        """
        Extract frames from a video, filter blurry and duplicate frames.
        Uses FFmpeg if available, otherwise falls back to OpenCV VideoCapture.
        
        Args:
            video_path (str): Path to the input video.
            fps (int): Target frames per second to extract.
            
        Returns:
            Tuple[List[str], Dict[str, Any]]: List of valid frame paths and metadata.
        """
        if not os.path.exists(video_path):
            logger.error(f"Video file not found: {video_path}")
            return [], {"error": f"Video not found: {video_path}"}
        
        logger.info(f"Extracting frames from {video_path} at {fps} fps")
        
        temp_dir = os.path.join(self.output_dir, "temp_extract")
        os.makedirs(temp_dir, exist_ok=True)
        
        # Extract raw frames
        if self._has_ffmpeg():
            logger.info("Using FFmpeg for frame extraction")
            raw_frames = self._extract_frames_ffmpeg(video_path, fps, temp_dir)
        else:
            logger.info("FFmpeg not found, using OpenCV VideoCapture fallback")
            raw_frames = self._extract_frames_opencv(video_path, fps, temp_dir)
        
        if not raw_frames:
            logger.error("No frames were extracted from video")
            shutil.rmtree(temp_dir, ignore_errors=True)
            return [], {"error": "No frames extracted"}
        
        # Get video metadata
        cap = cv2.VideoCapture(video_path)
        video_meta = {
            "video_fps": cap.get(cv2.CAP_PROP_FPS),
            "video_width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            "video_height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            "video_frame_count": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        }
        cap.release()
        
        # Filter frames
        valid_frames = []
        metadata: Dict[str, Any] = {
            "source_video": video_path,
            "extraction_fps": fps,
            "total_extracted": len(raw_frames),
            "rejected_blur": 0,
            "rejected_duplicate": 0,
            "accepted": 0,
            "blur_threshold": self.blur_threshold,
            "ssim_threshold": self.ssim_threshold,
            **video_meta,
        }
        
        prev_image = None
        
        for file_path in raw_frames:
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
                
            # Accept frame — move to output directory
            filename = os.path.basename(file_path)
            final_path = os.path.join(self.output_dir, filename)
            os.rename(file_path, final_path)
            valid_frames.append(final_path)
            prev_image = image
            metadata["accepted"] += 1
            
        # Cleanup temp directory
        shutil.rmtree(temp_dir, ignore_errors=True)
            
        # Save metadata
        meta_path = os.path.join(self.output_dir, "extraction_meta.json")
        with open(meta_path, "w") as f:
            json.dump(metadata, f, indent=4)
            
        logger.info(f"Extraction complete: {metadata['accepted']}/{metadata['total_extracted']} "
                     f"frames accepted (blur rejected: {metadata['rejected_blur']}, "
                     f"duplicate rejected: {metadata['rejected_duplicate']})")
        return valid_frames, metadata

    def extract_from_images(self, image_dir: str) -> Tuple[List[str], Dict[str, Any]]:
        """
        Load and filter pre-extracted image frames from a directory.
        
        Args:
            image_dir (str): Directory containing image files.
            
        Returns:
            Tuple[List[str], Dict[str, Any]]: List of valid frame paths and metadata.
        """
        extensions = {'.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp'}
        all_files = sorted([
            os.path.join(image_dir, f) for f in os.listdir(image_dir)
            if os.path.splitext(f)[1].lower() in extensions
        ])
        
        metadata: Dict[str, Any] = {
            "source_dir": image_dir,
            "total_found": len(all_files),
            "rejected_blur": 0,
            "rejected_duplicate": 0,
            "accepted": 0,
        }
        
        valid_frames = []
        prev_image = None
        
        for file_path in all_files:
            image = cv2.imread(file_path)
            if image is None:
                continue
            
            if self._is_blurry(image):
                metadata["rejected_blur"] += 1
                continue
            
            if prev_image is not None and self._is_duplicate(image, prev_image):
                metadata["rejected_duplicate"] += 1
                continue
            
            # Copy to output dir
            dest = os.path.join(self.output_dir, os.path.basename(file_path))
            if file_path != dest:
                shutil.copy2(file_path, dest)
            valid_frames.append(dest)
            prev_image = image
            metadata["accepted"] += 1
        
        meta_path = os.path.join(self.output_dir, "extraction_meta.json")
        with open(meta_path, "w") as f:
            json.dump(metadata, f, indent=4)
        
        logger.info(f"Image filtering complete: {metadata['accepted']}/{metadata['total_found']} accepted")
        return valid_frames, metadata

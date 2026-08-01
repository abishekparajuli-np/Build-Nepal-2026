"""
DJI Tello flight control and capture module for FarmWatch.
Implements a lawnmower grid flight pattern and background frame capture.
"""
import os
import time
import logging
import threading
from typing import Optional
import cv2
from djitellopy import Tello

logger = logging.getLogger(__name__)

class TelloCapture:
    """Class to control DJI Tello drone and capture imagery."""
    
    def __init__(self, output_dir: str):
        """
        Initialize TelloCapture.
        
        Args:
            output_dir (str): Directory to save captured frames.
        """
        self.tello = Tello()
        self.output_dir = output_dir
        self.is_capturing = False
        self.capture_thread: Optional[threading.Thread] = None
        self.frame_seq = 0
        self.battery_threshold = 20
        os.makedirs(self.output_dir, exist_ok=True)

    def connect(self) -> bool:
        """Connect to the drone and start the video stream."""
        try:
            self.tello.connect()
            battery = self.tello.get_battery()
            logger.info(f"Connected to Tello. Battery: {battery}%")
            if battery < self.battery_threshold:
                logger.warning("Battery too low for safe flight.")
                return False
            self.tello.streamon()
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Tello: {e}")
            return False

    def configure(self) -> None:
        """Configure drone speed and other settings."""
        try:
            self.tello.set_speed(30)
            logger.info("Drone configured: Speed set to 30 cm/s")
        except Exception as e:
            logger.error(f"Failed to configure drone: {e}")

    def _capture_loop(self, interval: float) -> None:
        """Background loop to capture frames."""
        frame_read = self.tello.get_frame_read()
        while self.is_capturing:
            frame = frame_read.frame
            if frame is not None:
                filename = os.path.join(self.output_dir, f"frame_{self.frame_seq:05d}.jpg")
                # Convert RGB to BGR for OpenCV saving
                frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                cv2.imwrite(filename, frame_bgr)
                self.frame_seq += 1
            time.sleep(interval)

    def start_capture(self, interval: float = 2.0) -> None:
        """Start capturing frames in a background thread."""
        if not self.is_capturing:
            self.is_capturing = True
            self.capture_thread = threading.Thread(target=self._capture_loop, args=(interval,))
            self.capture_thread.daemon = True
            self.capture_thread.start()
            logger.info("Started frame capture")

    def stop_capture(self) -> None:
        """Stop capturing frames."""
        self.is_capturing = False
        if self.capture_thread is not None:
            self.capture_thread.join()
            logger.info(f"Stopped frame capture. Total frames: {self.frame_seq}")

    def grid_flight(self, row_length: int, row_spacing: int, num_rows: int) -> None:
        """
        Execute a lawnmower grid flight pattern.
        
        Args:
            row_length (int): Distance to fly forward in each row (cm).
            row_spacing (int): Distance to move laterally to the next row (cm).
            num_rows (int): Number of rows to fly.
        """
        logger.info(f"Starting grid flight: {num_rows} rows, length {row_length}cm, spacing {row_spacing}cm")
        try:
            self.tello.takeoff()
            # Climb to scanning altitude (e.g. 5m) - Tello goes up relative to current alt
            self.tello.move_up(200)
            
            direction = 1 # 1 for right, -1 for left (lateral movement)
            
            for i in range(num_rows):
                # Check battery
                if self.tello.get_battery() < self.battery_threshold:
                    logger.warning("Battery threshold reached during flight, auto-landing.")
                    break
                    
                # Fly row
                self.tello.move_forward(row_length)
                
                # Move to next row if not the last one
                if i < num_rows - 1:
                    if direction == 1:
                        self.tello.move_right(row_spacing)
                    else:
                        self.tello.move_left(row_spacing)
                    
                    # Turn around
                    self.tello.rotate_clockwise(180)
                    
        except Exception as e:
            logger.error(f"Flight error: {e}")
        finally:
            logger.info("Landing drone...")
            self.tello.land()
            self.tello.streamoff()

    def capture_frames(self, interval: float = 2.0) -> None:
        """Helper to test capture standalone."""
        self.start_capture(interval)
        time.sleep(10) # Test capture for 10 seconds
        self.stop_capture()

"""
Real-time progress updates via Server-Sent Events (SSE).
Simpler than WebSocket, works in any browser.
"""
import json
import time
from flask import Response
from typing import Generator

class ProgressTracker:
    def __init__(self):
        self.progress = {}
    
    def update(self, job_id: str, stage: str, percent: int, message: str):
        """Update job progress."""
        self.progress[job_id] = {
            "stage": stage,
            "percent": percent,
            "message": message,
            "timestamp": time.time()
        }
    
    def stream(self, job_id: str) -> Generator[str, None, None]:
        """Stream progress updates for a job."""
        last_update = None
        timeout = 300  # 5 minutes
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if job_id in self.progress:
                current = self.progress[job_id]
                
                # Only send if changed
                if current != last_update:
                    yield f"data: {json.dumps(current)}\n\n"
                    last_update = current
                    
                    # Stop if complete
                    if current.get("percent") >= 100:
                        break
            
            time.sleep(0.5)  # Poll every 500ms
        
        # Send final message
        yield f"data: {json.dumps({'stage': 'timeout', 'percent': 100})}\n\n"

# Global tracker
tracker = ProgressTracker()

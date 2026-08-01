"""
Disease detection module for FarmWatch.
"""
import logging
import json
from pathlib import Path
from typing import Dict, Any, List

import numpy as np
import cv2

logger = logging.getLogger(__name__)

PLANT_CLASSES = [
    "Apple___Apple_scab", "Apple___Black_rot", "Apple___Cedar_apple_rust", "Apple___healthy",
    "Blueberry___healthy", "Cherry_(including_sour)___Powdery_mildew", "Cherry_(including_sour)___healthy",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot", "Corn_(maize)___Common_rust_", 
    "Corn_(maize)___Northern_Leaf_Blight", "Corn_(maize)___healthy", "Grape___Black_rot",
    "Grape___Esca_(Black_Measles)", "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)", "Grape___healthy",
    "Orange___Haunglongbing_(Citrus_greening)", "Peach___Bacterial_spot", "Peach___healthy",
    "Pepper,_bell___Bacterial_spot", "Pepper,_bell___healthy", "Potato___Early_blight", 
    "Potato___Late_blight", "Potato___healthy", "Raspberry___healthy", "Soybean___healthy",
    "Squash___Powdery_mildew", "Strawberry___Leaf_scorch", "Strawberry___healthy",
    "Tomato___Bacterial_spot", "Tomato___Early_blight", "Tomato___Late_blight", "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot", "Tomato___Spider_mites Two-spotted_spider_mite", 
    "Tomato___Target_Spot", "Tomato___Tomato_Yellow_Leaf_Curl_Virus", "Tomato___Tomato_mosaic_virus", 
    "Tomato___healthy"
]

class DiseaseDetector:
    """Detects diseases using a MobileNetV3 ONNX model."""
    
    def __init__(self, model_path: str):
        self.model_path = Path(model_path)
        self.session = None
        try:
            import onnxruntime as ort
            self.session = ort.InferenceSession(str(self.model_path))
            self.input_name = self.session.get_inputs()[0].name
        except ImportError:
            logger.error("onnxruntime not installed.")
        except Exception as e:
            logger.error(f"Failed to load ONNX model: {e}")

    def _preprocess(self, image: np.ndarray) -> np.ndarray:
        """Preprocesses image for MobileNetV3 (resize, normalize)."""
        img = cv2.resize(image, (224, 224))
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = img.astype(np.float32) / 255.0
        
        # ImageNet mean and std
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        
        img = (img - mean) / std
        img = np.transpose(img, (2, 0, 1))
        img = np.expand_dims(img, axis=0)
        return img

    def _softmax(self, x: np.ndarray) -> np.ndarray:
        """Compute softmax values."""
        e_x = np.exp(x - np.max(x, axis=-1, keepdims=True))
        return e_x / e_x.sum(axis=-1, keepdims=True)

    def crop_zone_tiles(self, image_path: str, zones_geojson: str) -> Dict[str, np.ndarray]:
        """Extracts image tiles from flagged zones (dummy implementation)."""
        # In a real app, use geopandas and rasterio.mask
        return {"zone-1": np.zeros((224, 224, 3), dtype=np.uint8)}

    def detect(self, zone_id: str, image: np.ndarray, zone_data: dict) -> dict:
        """Runs inference and applies rule engine."""
        if self.session is None:
            return {"status": "error", "confidence": 0, "disease_label": "Model not loaded"}
            
        try:
            input_tensor = self._preprocess(image)
            outputs = self.session.run(None, {self.input_name: input_tensor})
            logits = outputs[0]
            probs = self._softmax(logits)[0]
            
            top_idx = np.argmax(probs)
            confidence = float(probs[top_idx])
            label = PLANT_CLASSES[top_idx]
            
            # Rule engine
            is_irregular = zone_data.get('convex_hull_ratio', 1.0) < 0.7
            if zone_data.get('class') == 'healthy':
                status = "healthy"
                action = "None"
            elif zone_data.get('class') == 'stressed':
                if not is_irregular:
                    status = "water_stress"
                    action = "Check irrigation"
                else:
                    if confidence > 0.8:
                        status = "disease"
                        action = f"Apply treatment for {label}"
                    else:
                        status = "manual_inspection"
                        action = "Inspect manually"
            else:
                status = "moderate_stress"
                action = "Monitor"
                
            return {
                "status": status,
                "confidence": confidence,
                "disease_label": label,
                "recommended_action": action
            }
        except Exception as e:
            logger.exception("Inference failed")
            return {"status": "error"}

"""
FarmWatch backend configuration module.
Contains paths, thresholds, models, and enum definitions.
"""
import os
from enum import Enum

# Base directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
PROCESSED_DIR = os.path.join(BASE_DIR, "processed")

# Index thresholds
STRESSED_THRESHOLD = 0.05
MODERATE_THRESHOLD = 0.20

# Model configurations
CNN_MODEL_PATH = os.path.join(BASE_DIR, "models", "plant_disease.onnx")
CONFIDENCE_THRESHOLD = 0.7

# ODM configuration
ODM_DOCKER_IMAGE = "opendronemap/odm:latest"

# CORS configuration
CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

class IndexType(Enum):
    """RGB-derived vegetation index types (no NIR sensor on Tello)."""
    VARI = "vari"
    EXG = "exg"
    MGRVI = "mgrvi"
    GLI = "gli"

# Zone classification labels
ZONE_LABELS = {
    "healthy": "Healthy Zone",
    "moderate": "Moderate Stress",
    "stressed": "High Stress / Stressed"
}

# Ensure directories exist
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)

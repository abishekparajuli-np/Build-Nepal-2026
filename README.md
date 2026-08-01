# FarmWatch — Drone-Based Precision Agriculture

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0+-orange.svg)](https://pytorch.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**FarmWatch** is an end-to-end drone-based precision agriculture and crop intelligence platform. It processes aerial survey imagery from unmanned aerial vehicles (UAVs), generates orthomosaic rasters and vegetation indices (pseudo-NDVI/VARI), detects plant leaf diseases using deep learning (MobileNetV3-Small), and provides interactive spatial analytics via a RESTful API and web dashboard.

---

## Tech Stack

| Component | Technology & Libraries |
| :--- | :--- |
| **Backend Framework** | Python 3.10+, Flask, RESTful JSON APIs |
| **Geospatial Processing** | Rasterio, GeoPandas, NumPy, OpenCV, Shapely, GDAL |
| **AI & Deep Learning** | PyTorch, torchvision (MobileNetV3-Small), ONNX, ONNX Runtime |
| **Thermal Analysis** | OpenCV, NumPy, CWSI computation, real-time stream processing |
| **Frontend UI** | HTML5, Tailwind CSS, JavaScript (ES6+), Leaflet.js / OpenLayers |
| **Hardware & Protocol** | DJI Tello SDK, MAVLink protocol compatibility, Thermal cameras |

---

## System Architecture

```
+-------------------------------------------------------------------------------+
|                      DRONE / SURVEY DATA & THERMAL STREAMS                    |
|     (DJI Tello / MAVLink UAVs - RGB Aerial Imagery, Thermal Cameras)         |
+---------------------------------------+---------------------------------------+
                                        |
                                        v
+---------------------------------------+---------------------------------------+
|                           FARMWATCH BACKEND ENGINE                            |
|                                                                               |
|  +--------------------------+  +-------------------+  +--------------------+  |
|  | Survey Upload Handler    |  | Orthomosaic       |  | Vegetation Index   |  |
|  | & Image Processing       |  | Stitching Engine  |  | (VARI / Pseudo-    |  |
|  | (OpenCV / PIL)           |  | (Rasterio / GDAL) |  |  NDVI Map)         |  |
|  +------------+-------------+  +---------+---------+  +---------+----------+  |
|               |                          |                      |             |
|  +------------+-------------+            |                      |             |
|  | Thermal Stream Analyzer  |            |                      |             |
|  | CWSI & Stress Indices    +------------+----------------------+             |
|  | (Real-time monitoring)   |                                                 |
|  +--------------------------+                                                 |
|                                          |                                    |
|                                          v                                    |
|  +---------------------------------------+---------------------------------+  |
|  |                 AI DISEASE DETECTION INFERENCE ENGINE                    |  |
|  |     MobileNetV3-Small (PyTorch / ONNX Runtime - 38 Disease Classes)      |  |
|  +---------------------------------------+---------------------------------+  |
|                                          |                                    |
+---------------------------------------+--+------------------------------------+
                                        |
                                        v
+---------------------------------------+---------------------------------------+
|                             INTERACTIVE WEB UI                                |
|   (Field Polygons, Heatmaps, Vegetation Indices, Disease & Thermal Analysis)  |
+-------------------------------------------------------------------------------+
```

---

## Setup Instructions

### Prerequisites
- Python 3.10 or higher
- `pip` and `virtualenv`
- System libraries: `gdal`, `libgeos-dev` (optional, for advanced geospatial operations)

### Backend Setup

1. **Clone the Repository:**
   ```bash
   git clone https://github.com/BuildNepal-2026/FarmWatch.git
   cd BuildNepal-2026
   ```

2. **Create and Activate Virtual Environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install Dependencies:**
   ```bash
   pip install --upgrade pip
   pip install torch torchvision --extra-index-url https://download.pytorch.org/whl/cpu
   pip install flask rasterio geopandas numpy opencv-python onnx onnxruntime shapely pillow
   ```

---

## How to Run (Development Mode)

### Start Backend API Server
```bash
source venv/bin/activate
python3 backend/app.py
```
The server will run locally at `http://127.0.0.1:5000`.

### Open Frontend Dashboard
Open `frontend/index.html` in your browser or serve it via a local static web server:
```bash
python3 -m http.server 8000 --directory frontend
```
Navigate to `http://127.0.0.1:8000` in your web browser.

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | System health check and backend status |
| `POST` | `/api/upload-survey` | Upload drone aerial survey images for processing |
| `GET` | `/api/orthomosaic` | Fetch stitched orthomosaic map metadata and GeoTIFF |
| `GET` | `/api/ndvi` | Generate/retrieve VARI (pseudo-NDVI) vegetation map |
| `POST` | `/api/disease-detect` | Run MobileNetV3-Small plant disease diagnosis on leaf sample |
| `POST` | `/api/thermal/upload` | Upload thermal image for CWSI water stress analysis |
| `GET` | `/api/thermal/{id}/analysis` | Retrieve thermal analysis results with stress indices |
| `GET/POST`| `/api/fields` | Manage field polygon boundaries and crop records |
| `GET` | `/api/analytics` | Summary statistics of vegetation health and disease hotspots |

---

## How to Train the Disease Model

FarmWatch includes a complete transfer learning pipeline for classifying plant diseases using the **PlantVillage dataset** (54,303 images, 38 classes, 14 crop species).

### 1. Train PyTorch MobileNetV3-Small Model

Run the training script with specified dataset directory:
```bash
python3 training/train_disease_model.py \
    --data_dir /path/to/PlantVillage \
    --epochs 20 \
    --stage1_epochs 5 \
    --batch_size 32 \
    --lr 1e-3 \
    --fine_tune_lr 1e-4 \
    --output_dir training/checkpoints
```

**Training Process:**
- **Stage 1 (Epochs 1-5):** MobileNetV3 backbone is frozen; only the classifier head is trained with LR `1e-3`.
- **Stage 2 (Epochs 6-20):** Entire model is unfrozen and fine-tuned with Cosine Annealing learning rate schedule starting at `1e-4`.
- The best checkpoint is automatically saved to `training/checkpoints/best_disease_model.pth`.

### 2. Export Model to ONNX

Export the trained PyTorch checkpoint to ONNX format with dynamic batch sizes for production deployment:
```bash
python3 training/export_onnx.py \
    --checkpoint training/checkpoints/best_disease_model.pth \
    --output backend/models/mobilenet_v3_plant_disease.onnx \
    --opset 12
```
This script exports the model graph and verifies numerical correctness using `onnxruntime`.

---

## Thermal Analysis & CWSI Monitoring

FarmWatch includes real-time thermal analysis for monitoring plant water stress using thermal cameras. The system computes the **Crop Water Stress Index (CWSI)** and other thermal indices to detect irrigation needs before visible stress symptoms appear.

### Features
- **Real-time CWSI calculation** from thermal camera streams
- **ROI selection** for targeted canopy analysis
- **Multiple stress indices**: CWSI, Ig Index, CATD
- **Historical trend tracking** and session statistics
- **Professional monitoring UI** with live stress visualization

### Quick Start

#### 1. Setup Thermal Camera Stream (HikVision Example)
1. Install "USB Camera" app on Android
2. Enable IP camera server in app settings
3. Configure FLV streaming with credentials
4. Note the stream URL (e.g., `http://admin:12345@192.168.1.90:8081/live.flv`)

#### 2. Run Thermal Monitor
```bash
cd backend
python thermal_monitor.py --url "http://admin:12345@192.168.1.90:8081/live.flv" --output ./thermal_results
```

#### 3. Monitor & Analyze
- **Click & Drag**: Select region of interest (ROI)
- **R**: Reset session
- **S**: Save analysis to CSV
- **Q**: Quit

### CWSI Interpretation

| CWSI Range | Stress Level | Action |
|------------|--------------|--------|
| 0.0 - 0.2 | No Stress | Monitor normally |
| 0.2 - 0.4 | Mild Stress | Monitor closely |
| 0.4 - 0.6 | Moderate Stress | Irrigation recommended |
| 0.6 - 0.8 | High Stress | Irrigate immediately |
| 0.8 - 1.0 | Severe Stress | CRITICAL - Act now |

### API Integration

Upload thermal image:
```bash
curl -X POST http://localhost:5001/api/thermal/upload -F "file=@thermal_image.jpg"
```

Get analysis results:
```bash
curl http://localhost:5001/api/thermal/{session_id}/analysis
```

**For detailed documentation**, see [THERMAL_ANALYSIS.md](backend/THERMAL_ANALYSIS.md)

---

## Demo Data Instructions

To test FarmWatch without a physical drone:

1. **Sample Survey Imagery:** Place RGB geotagged drone images (JPEG/TIFF format) in `demo_data/surveys/`.
2. **Sample Leaf Images:** Sample leaf diagnostic images for testing plant disease detection can be placed in `demo_data/disease_samples/`.
3. **Generating Synthetic GeoTIFF:** Execute the demo raster builder helper script (if available in backend) to construct a sample field orthomosaic GeoTIFF for testing vegetation indices.

---

## Known Limitations

1. **RGB Camera Only (Pseudo-NDVI / VARI):**
   Standard consumer drones (e.g., DJI Tello) capture RGB imagery without Near-Infrared (NIR) sensors. FarmWatch computes the **Visible Atmospherically Resistant Index (VARI)**:
   $$\text{VARI} = \frac{R_{\text{Green}} - R_{\text{Red}}}{R_{\text{Green}} + R_{\text{Red}} - R_{\text{Blue}}}$$
   VARI acts as a strong proxy for vegetation greenness and canopy cover, but does not substitute true multispectral NIR/RedEdge NDVI for early sub-visual stress detection.

2. **DJI Tello Hardware Constraints:**
   The DJI Tello has an estimated 13-minute flight time, Wi-Fi video feed range (~100m max), 720p camera resolution, and lacks active gimbal stabilization under high wind conditions.

3. **Lighting & Cloud Shadows:**
   RGB vegetation indices are sensitive to direct solar illumination angles, dynamic cloud coverage, and shadow artifacts across flight lines.

---

## Team & Credits

- **BuildNepal 2026 Initiative**
- **FarmWatch Core Engineering Team**
- PlantVillage Dataset provided by Penn State University & AI for Good Initiative.

---

*Licensed under the [MIT License](LICENSE).*
# Build-Nepal-2026

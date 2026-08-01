"""
FarmWatch backend Flask application.
Handles API endpoints, uploads, and background processing jobs.
"""
import os
import uuid
import json
import logging
import threading
from typing import Dict, Any
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename

import config

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": config.CORS_ORIGINS}})

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Global jobs tracking dict
jobs: Dict[str, Dict[str, Any]] = {}

# Ensure directories exist
os.makedirs(config.UPLOAD_DIR, exist_ok=True)
os.makedirs(config.PROCESSED_DIR, exist_ok=True)


def process_pipeline(job_id: str, session_id: str) -> None:
    """
    Background job to run the full processing pipeline:
    stitch → index → zones → disease detection → report.

    Matches actual module constructor signatures:
      OrthoStitcher(output_dir)
      VegetationIndexCalculator(input_tif, output_dir)
      ZoneClassifier(index_tif, output_dir)
      DiseaseDetector(model_path)
      ReportGenerator(template_dir)
    """
    field_id = session_id
    output_dir = os.path.join(config.PROCESSED_DIR, field_id)
    os.makedirs(output_dir, exist_ok=True)
    input_dir = os.path.join(config.UPLOAD_DIR, session_id)

    ortho_path = None
    index_path = None
    stats = {}

    try:
        jobs[job_id]["status"] = "processing"
        jobs[job_id]["field_id"] = field_id

        # --- Stage 1: Stitching ---
        jobs[job_id]["stage"] = "stitching"
        logger.info(f"Job {job_id} - Stage: stitching")
        try:
            from processing.stitch import OrthoStitcher
            stitcher = OrthoStitcher(output_dir)

            # Gather images
            image_paths = []
            for f in os.listdir(input_dir):
                if f.lower().endswith(('.tif', '.tiff', '.png', '.jpg', '.jpeg')):
                    image_paths.append(os.path.join(input_dir, f))

            if not image_paths:
                raise FileNotFoundError(f"No images found in {input_dir}")

            # Try ODM first, fallback to OpenCV
            ortho_path = stitcher.run_odm(input_dir)
            if not ortho_path:
                logger.warning("ODM failed, trying OpenCV fallback...")
                ortho_path = stitcher.run_opencv_fallback(image_paths)

            # Last resort: use a single image directly
            if not ortho_path and image_paths:
                import shutil
                ortho_path = os.path.join(output_dir, "orthophoto.tif")
                shutil.copy2(image_paths[0], ortho_path)
                logger.info("Using single image as orthophoto fallback")
        except Exception as e:
            logger.warning(f"Stitching failed (non-fatal): {e}")

        # --- Stage 2: Index Generation ---
        jobs[job_id]["stage"] = "indexing"
        logger.info(f"Job {job_id} - Stage: indexing")
        if ortho_path and os.path.exists(ortho_path):
            try:
                from processing.index import VegetationIndexCalculator
                calc = VegetationIndexCalculator(ortho_path, output_dir)
                result = calc.compute_index("vari")
                if result:
                    # Copy/rename to standard name for API
                    import shutil
                    index_path = os.path.join(output_dir, "index.tif")
                    if result != index_path:
                        shutil.copy2(result, index_path)
                    stats = calc.compute_stats(index_path)
                    with open(os.path.join(output_dir, "stats.json"), "w") as f:
                        json.dump(stats, f, indent=2)
            except Exception as e:
                logger.warning(f"Index computation failed (non-fatal): {e}")

        # --- Stage 3: Zone Classification ---
        jobs[job_id]["stage"] = "zones"
        logger.info(f"Job {job_id} - Stage: zones")
        if index_path and os.path.exists(index_path):
            try:
                from processing.zones import ZoneClassifier
                classifier = ZoneClassifier(index_path, output_dir)
                classifier.classify()
            except Exception as e:
                logger.warning(f"Zone classification failed (non-fatal): {e}")

        # --- Stage 4: Disease Detection ---
        jobs[job_id]["stage"] = "disease_detection"
        logger.info(f"Job {job_id} - Stage: disease detection")
        if os.path.exists(config.CNN_MODEL_PATH) and ortho_path:
            try:
                from processing.disease import DiseaseDetector
                detector = DiseaseDetector(config.CNN_MODEL_PATH)
                zones_path = os.path.join(output_dir, "zones.geojson")
                if os.path.exists(zones_path):
                    # Load zones and run detection on each flagged zone
                    with open(zones_path, "r") as f:
                        zones_data = json.load(f)
                    for feature in zones_data.get("features", []):
                        props = feature.get("properties", {})
                        if props.get("class") in ("stressed", "moderate"):
                            img = cv2.imread(ortho_path) if ortho_path else None
                            if img is not None:
                                result = detector.detect(
                                    props.get("zone_id", "unknown"),
                                    img,
                                    props
                                )
                                feature["properties"].update(result)
                    # Save updated zones
                    with open(zones_path, "w") as f:
                        json.dump(zones_data, f, indent=2)
            except Exception as e:
                logger.warning(f"Disease detection failed (non-fatal): {e}")
        else:
            logger.info("Skipping disease detection (no ONNX model found)")

        # --- Stage 5: Report Generation ---
        jobs[job_id]["stage"] = "report"
        logger.info(f"Job {job_id} - Stage: report generation")
        try:
            from processing.report import ReportGenerator
            template_dir = os.path.join(os.path.dirname(__file__), "templates")
            report_gen = ReportGenerator(template_dir)
            report_path = os.path.join(output_dir, "report.pdf")
            report_data = {
                "field_id": field_id,
                "stats": stats,
                "zones_path": os.path.join(output_dir, "zones.geojson"),
            }
            report_gen.generate(report_data, report_path)
        except Exception as e:
            logger.warning(f"Report generation failed (non-fatal): {e}")

        jobs[job_id]["status"] = "complete"
        jobs[job_id]["stage"] = "done"
        logger.info(f"Job {job_id} completed successfully")
    except Exception as e:
        logger.error(f"Job {job_id} failed: {str(e)}", exc_info=True)
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)


# ========== API ENDPOINTS ==========

@app.route("/api/upload", methods=["POST"])
def upload_files():
    """Accept multipart file uploads, save to uploads/{session_id}/."""
    if "files" not in request.files:
        return jsonify({"error": "No files part in the request"}), 400

    files = request.files.getlist("files")
    if not files or all(f.filename == "" for f in files):
        return jsonify({"error": "No selected files"}), 400

    session_id = str(uuid.uuid4())
    session_dir = os.path.join(config.UPLOAD_DIR, session_id)
    os.makedirs(session_dir, exist_ok=True)

    saved_files = []
    for file in files:
        if file and file.filename:
            filename = secure_filename(file.filename)
            file_path = os.path.join(session_dir, filename)
            file.save(file_path)
            saved_files.append(filename)

    logger.info(f"Uploaded {len(saved_files)} files to session {session_id}")
    return jsonify({
        "message": "Files uploaded successfully",
        "session_id": session_id,
        "files": saved_files
    }), 201


@app.route("/api/process", methods=["POST"])
def start_processing():
    """Trigger background processing pipeline."""
    data = request.get_json() or {}
    session_id = data.get("session_id")

    if not session_id:
        return jsonify({"error": "session_id is required"}), 400

    session_dir = os.path.join(config.UPLOAD_DIR, session_id)
    if not os.path.exists(session_dir):
        return jsonify({"error": f"Session {session_id} not found"}), 404

    job_id = str(uuid.uuid4())
    jobs[job_id] = {"status": "queued", "stage": "init", "error": None, "field_id": session_id}

    thread = threading.Thread(target=process_pipeline, args=(job_id, session_id))
    thread.daemon = True
    thread.start()

    return jsonify({"message": "Processing started", "job_id": job_id, "field_id": session_id}), 202


@app.route("/api/status/<job_id>", methods=["GET"])
def get_status(job_id):
    """Return job status."""
    if job_id not in jobs:
        return jsonify({"error": "Job not found"}), 404
    return jsonify(jobs[job_id]), 200


@app.route("/api/field/<field_id>/index.tif", methods=["GET"])
def get_index_tif(field_id):
    """Serve vegetation index GeoTIFF file."""
    filepath = os.path.join(config.PROCESSED_DIR, field_id, "index.tif")
    if not os.path.exists(filepath):
        return jsonify({"error": "Index file not found. Run processing first."}), 404
    return send_file(filepath, mimetype="image/tiff")


@app.route("/api/field/<field_id>/zones.geojson", methods=["GET"])
def get_zones_geojson(field_id):
    """Serve zone polygons GeoJSON."""
    filepath = os.path.join(config.PROCESSED_DIR, field_id, "zones.geojson")
    if not os.path.exists(filepath):
        return jsonify({"error": "Zones file not found. Run processing first."}), 404
    return send_file(filepath, mimetype="application/geo+json")


@app.route("/api/field/<field_id>/stats", methods=["GET"])
def get_stats(field_id):
    """Return summary stats JSON."""
    filepath = os.path.join(config.PROCESSED_DIR, field_id, "stats.json")
    if not os.path.exists(filepath):
        return jsonify({"error": "Stats not found. Run processing first."}), 404
    return send_file(filepath, mimetype="application/json")


@app.route("/api/field/<field_id>/report", methods=["GET"])
def get_report(field_id):
    """Serve PDF report."""
    filepath = os.path.join(config.PROCESSED_DIR, field_id, "report.pdf")
    if not os.path.exists(filepath):
        return jsonify({"error": "Report not found. Run processing first."}), 404
    return send_file(filepath, mimetype="application/pdf",
                     as_attachment=True,
                     download_name=f"farmwatch-report-{field_id}.pdf")


@app.route("/api/field/<field_id>/pointcloud", methods=["GET"])
def get_pointcloud(field_id):
    """Serve .ply point cloud file."""
    filepath = os.path.join(config.PROCESSED_DIR, field_id, "pointcloud.ply")
    if not os.path.exists(filepath):
        return jsonify({"error": "Point cloud not found."}), 404
    return send_file(filepath, mimetype="application/octet-stream",
                     as_attachment=True,
                     download_name=f"farmwatch-pointcloud-{field_id}.ply")


@app.route("/api/thermal/upload", methods=["POST"])
def upload_thermal():
    """Upload thermal image, trigger thermal analysis."""
    if "file" not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    session_id = str(uuid.uuid4())
    session_dir = os.path.join(config.UPLOAD_DIR, session_id)
    os.makedirs(session_dir, exist_ok=True)

    filename = secure_filename(file.filename)
    file_path = os.path.join(session_dir, filename)
    file.save(file_path)

    # Run thermal analysis in background
    output_dir = os.path.join(config.PROCESSED_DIR, session_id)
    os.makedirs(output_dir, exist_ok=True)

    def run_thermal(sess_id, img_path, out_dir):
        try:
            from processing.thermal import ThermalAnalyzer
            analyzer = ThermalAnalyzer()
            result = analyzer.analyze(img_path)
            result_path = os.path.join(out_dir, "thermal_analysis.json")
            with open(result_path, "w") as f:
                json.dump(result, f, indent=2)
            logger.info(f"Thermal analysis complete for session {sess_id}")
        except Exception as e:
            logger.error(f"Thermal analysis failed for {sess_id}: {e}", exc_info=True)

    thread = threading.Thread(target=run_thermal, args=(session_id, file_path, output_dir))
    thread.daemon = True
    thread.start()

    return jsonify({"message": "Thermal upload successful", "session_id": session_id}), 201


@app.route("/api/thermal/<session_id>/analysis", methods=["GET"])
def get_thermal_analysis(session_id):
    """Return thermal analysis results."""
    filepath = os.path.join(config.PROCESSED_DIR, session_id, "thermal_analysis.json")
    if not os.path.exists(filepath):
        return jsonify({"error": "Analysis not found or still processing"}), 404
    return send_file(filepath, mimetype="application/json")


if __name__ == "__main__":
    logger.info("Starting FarmWatch API server on http://0.0.0.0:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)

"""
KOSERO backend Flask application.
Handles API endpoints, uploads, and background processing jobs.
"""
import os
import uuid
import json
import logging
import threading
import time
from typing import Dict, Any
from flask import Flask, request, jsonify, send_file, render_template, Response
from flask_cors import CORS
from werkzeug.utils import secure_filename

import config
from websocket_handler import tracker

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": config.CORS_ORIGINS}})

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Global jobs tracking dict
jobs: Dict[str, Dict[str, Any]] = {}

# Global thermal streams tracking
thermal_streams: Dict[str, Dict[str, Any]] = {}

# Ensure directories exist
os.makedirs(config.UPLOAD_DIR, exist_ok=True)
os.makedirs(config.PROCESSED_DIR, exist_ok=True)


@app.route("/")
def index():
    """Serve the video upload UI."""
    return render_template("upload.html")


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
        tracker.update(job_id, "starting", 0, "Initializing pipeline...")

        # --- Stage 1: Stitching ---
        jobs[job_id]["stage"] = "stitching"
        logger.info(f"Job {job_id} - Stage: stitching")
        tracker.update(job_id, "stitching", 10, "Stitching aerial images...")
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
        tracker.update(job_id, "indexing", 40, "Computing vegetation indices...")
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
        tracker.update(job_id, "zones", 60, "Classifying stress zones...")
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
        tracker.update(job_id, "disease_detection", 80, "Running AI disease detection...")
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
        tracker.update(job_id, "report", 90, "Generating PDF report...")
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
        tracker.update(job_id, "complete", 100, "Analysis complete!")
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


@app.route("/api/status/<job_id>/stream", methods=["GET"])
def stream_status(job_id):
    """Stream real-time job progress updates via SSE."""
    if job_id not in jobs:
        return jsonify({"error": "Job not found"}), 404
    
    return Response(
        tracker.stream(job_id),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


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
                     download_name=f"kosero-report-{field_id}.pdf")


@app.route("/api/field/<field_id>/pointcloud", methods=["GET"])
def get_pointcloud(field_id):
    """Serve .ply point cloud file."""
    filepath = os.path.join(config.PROCESSED_DIR, field_id, "pointcloud.ply")
    if not os.path.exists(filepath):
        return jsonify({"error": "Point cloud not found."}), 404
    return send_file(filepath, mimetype="application/octet-stream",
                     as_attachment=True,
                     download_name=f"kosero-pointcloud-{field_id}.ply")


# ========== VIDEO ANALYSIS PIPELINE ENDPOINTS ==========

def process_video_pipeline(job_id: str, session_id: str, video_path: str, mode: str = "both") -> None:
    """
    Background job to run the video analysis pipeline:
    frame extraction → 3D reconstruction → VARI analysis → VARI projection.
    """
    output_dir = os.path.join(config.PROCESSED_DIR, session_id)
    os.makedirs(output_dir, exist_ok=True)

    try:
        jobs[job_id]["status"] = "processing"
        jobs[job_id]["field_id"] = session_id

        # --- Stage 1: Frame Extraction ---
        jobs[job_id]["stage"] = "frame_extraction"
        logger.info(f"Video job {job_id} - Stage: frame extraction")

        from drone.frame_extract import FrameExtractor
        frames_dir = os.path.join(output_dir, "frames")
        extractor = FrameExtractor(output_dir=frames_dir)
        frame_paths, extract_meta = extractor.extract_from_video(video_path, fps=1)

        if not frame_paths:
            raise RuntimeError("Zero usable frames extracted from video")

        jobs[job_id]["frames_extracted"] = len(frame_paths)

        reconstruction_ply = ""
        reconstructor = None

        # --- Stage 2: 3D Reconstruction ---
        if mode in ('3d', 'both'):
            jobs[job_id]["stage"] = "reconstruction"
            logger.info(f"Video job {job_id} - Stage: 3D reconstruction")

            try:
                from processing.reconstruct import Reconstructor
                recon_dir = os.path.join(output_dir, "reconstruction")
                reconstructor = Reconstructor(output_dir=recon_dir)

                if len(frame_paths) >= 2:
                    # Try pycolmap first, then OpenCV SfM
                    reconstruction_ply = reconstructor.run_pycolmap(frames_dir)
                    if not reconstruction_ply:
                        reconstruction_ply = reconstructor.run_sfm(frame_paths, feature_type="sift")

                    if reconstruction_ply:
                        # Copy/link to standard location for the pointcloud API
                        import shutil
                        std_ply = os.path.join(output_dir, "pointcloud.ply")
                        if reconstruction_ply != std_ply:
                            shutil.copy2(reconstruction_ply, std_ply)
            except Exception as e:
                logger.warning(f"3D reconstruction failed (non-fatal): {e}", exc_info=True)
                reconstruction_ply = ""

        # --- Stage 3: VARI Analysis ---
        jobs[job_id]["stage"] = "vari_analysis"
        logger.info(f"Video job {job_id} - Stage: VARI analysis")

        from processing.index import VARIVideoAnalyzer
        vari_dir = os.path.join(output_dir, "vari")
        vari_analyzer = VARIVideoAnalyzer(output_dir=vari_dir)

        vari_analyzer.analyze_frames(frame_paths, save_heatmaps=True, save_npy=False)
        vari_analyzer.export_csv()
        vari_analyzer.export_trend_plot()
        summary = vari_analyzer.compute_summary()

        summary_path = os.path.join(vari_dir, "vari_summary.json")
        with open(summary_path, "w") as f:
            json.dump(summary, f, indent=2)

        # --- Stage 4: VARI Point Cloud Projection ---
        if reconstruction_ply and reconstructor and vari_analyzer.vari_arrays:
            jobs[job_id]["stage"] = "vari_projection"
            logger.info(f"Video job {job_id} - Stage: VARI projection")

            try:
                if reconstructor.points_3d is not None and len(reconstructor.points_3d) > 0:
                    colored_ply = reconstructor.project_vari_to_3d(
                        reconstruction_ply, vari_analyzer.vari_arrays)
                    if colored_ply:
                        import shutil
                        std_colored = os.path.join(output_dir, "pointcloud_vari.ply")
                        if colored_ply != std_colored:
                            shutil.copy2(colored_ply, std_colored)
            except Exception as e:
                logger.warning(f"VARI projection failed (non-fatal): {e}", exc_info=True)

        jobs[job_id]["status"] = "complete"
        jobs[job_id]["stage"] = "done"
        jobs[job_id]["vari_summary"] = summary
        logger.info(f"Video job {job_id} completed successfully")

    except Exception as e:
        logger.error(f"Video job {job_id} failed: {str(e)}", exc_info=True)
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)


@app.route("/api/video/upload", methods=["POST"])
def upload_video():
    """Accept a video file upload for the analysis pipeline."""
    if "file" not in request.files:
        return jsonify({"error": "No file part in the request"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    # Validate video extension
    allowed_exts = {'.mp4', '.avi', '.mov', '.mkv', '.webm', '.m4v'}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_exts:
        return jsonify({"error": f"Invalid video format. Allowed: {', '.join(allowed_exts)}"}), 400

    session_id = str(uuid.uuid4())
    session_dir = os.path.join(config.UPLOAD_DIR, session_id)
    os.makedirs(session_dir, exist_ok=True)

    filename = secure_filename(file.filename)
    file_path = os.path.join(session_dir, filename)
    file.save(file_path)

    logger.info(f"Video uploaded: {filename} -> session {session_id}")
    return jsonify({
        "message": "Video uploaded successfully",
        "session_id": session_id,
        "filename": filename,
        "video_path": file_path,
    }), 201


@app.route("/api/video/process", methods=["POST"])
def start_video_processing():
    """Trigger the video analysis pipeline (frame extraction, 3D, VARI)."""
    data = request.get_json() or {}
    session_id = data.get("session_id")
    mode = data.get("mode", "both")  # '2d', '3d', or 'both'

    if not session_id:
        return jsonify({"error": "session_id is required"}), 400

    session_dir = os.path.join(config.UPLOAD_DIR, session_id)
    if not os.path.exists(session_dir):
        return jsonify({"error": f"Session {session_id} not found"}), 404

    # Find the video file in the session directory
    video_path = None
    video_exts = {'.mp4', '.avi', '.mov', '.mkv', '.webm', '.m4v'}
    for f in os.listdir(session_dir):
        if os.path.splitext(f)[1].lower() in video_exts:
            video_path = os.path.join(session_dir, f)
            break

    if not video_path:
        return jsonify({"error": "No video file found in session"}), 404

    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        "status": "queued", "stage": "init", "error": None,
        "field_id": session_id, "type": "video_pipeline",
    }

    thread = threading.Thread(
        target=process_video_pipeline,
        args=(job_id, session_id, video_path, mode))
    thread.daemon = True
    thread.start()

    return jsonify({
        "message": "Video processing started",
        "job_id": job_id,
        "session_id": session_id,
        "mode": mode,
    }), 202


@app.route("/api/video/<session_id>/vari-csv", methods=["GET"])
def get_vari_csv(session_id):
    """Serve the per-frame VARI statistics CSV."""
    filepath = os.path.join(config.PROCESSED_DIR, session_id, "vari", "vari_stats.csv")
    if not os.path.exists(filepath):
        return jsonify({"error": "VARI CSV not found. Run video processing first."}), 404
    return send_file(filepath, mimetype="text/csv",
                     as_attachment=True,
                     download_name=f"vari-stats-{session_id}.csv")


@app.route("/api/video/<session_id>/vari-plot", methods=["GET"])
def get_vari_plot(session_id):
    """Serve the VARI trend plot image."""
    filepath = os.path.join(config.PROCESSED_DIR, session_id, "vari", "vari_trend.png")
    if not os.path.exists(filepath):
        return jsonify({"error": "VARI plot not found. Run video processing first."}), 404
    return send_file(filepath, mimetype="image/png")


@app.route("/api/video/<session_id>/vari-summary", methods=["GET"])
def get_vari_summary(session_id):
    """Serve the VARI summary JSON."""
    filepath = os.path.join(config.PROCESSED_DIR, session_id, "vari", "vari_summary.json")
    if not os.path.exists(filepath):
        return jsonify({"error": "VARI summary not found. Run video processing first."}), 404
    return send_file(filepath, mimetype="application/json")


@app.route("/api/video/<session_id>/heatmaps", methods=["GET"])
def list_heatmaps(session_id):
    """List available VARI heatmap images."""
    heatmap_dir = os.path.join(config.PROCESSED_DIR, session_id, "vari", "vari_heatmaps")
    if not os.path.exists(heatmap_dir):
        return jsonify({"error": "Heatmaps not found"}), 404
    files = sorted([f for f in os.listdir(heatmap_dir) if f.endswith('.png')])
    return jsonify({"heatmaps": files, "count": len(files)})


@app.route("/api/video/<session_id>/heatmap/<filename>", methods=["GET"])
def get_heatmap(session_id, filename):
    """Serve individual VARI heatmap image."""
    filepath = os.path.join(config.PROCESSED_DIR, session_id, "vari", "vari_heatmaps", filename)
    if not os.path.exists(filepath):
        return jsonify({"error": "Heatmap not found"}), 404
    return send_file(filepath, mimetype="image/png")


@app.route("/api/video/<session_id>/frames", methods=["GET"])
def list_frames(session_id):
    """List extracted frame images."""
    frames_dir = os.path.join(config.PROCESSED_DIR, session_id, "frames")
    if not os.path.exists(frames_dir):
        return jsonify({"error": "Frames not found"}), 404
    files = sorted([f for f in os.listdir(frames_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))])
    return jsonify({"frames": files, "count": len(files)})


@app.route("/api/video/<session_id>/frame/<filename>", methods=["GET"])
def get_frame(session_id, filename):
    """Serve individual extracted frame."""
    filepath = os.path.join(config.PROCESSED_DIR, session_id, "frames", filename)
    if not os.path.exists(filepath):
        return jsonify({"error": "Frame not found"}), 404
    return send_file(filepath, mimetype="image/png")


@app.route("/api/video/<session_id>/pointcloud-vari", methods=["GET"])
def get_vari_pointcloud(session_id):
    """Serve the VARI-colored .ply point cloud file."""
    filepath = os.path.join(config.PROCESSED_DIR, session_id, "pointcloud_vari.ply")
    if not os.path.exists(filepath):
        return jsonify({"error": "VARI point cloud not found."}), 404
    return send_file(filepath, mimetype="application/octet-stream",
                     as_attachment=True,
                     download_name=f"kosero-pointcloud-vari-{session_id}.ply")


@app.route("/api/video/<session_id>/report", methods=["GET"])
def generate_farmer_report(session_id):
    """Generate and serve comprehensive farmer-friendly PDF report."""
    try:
        from processing.report import ReportGenerator
        from datetime import datetime
        import glob
        
        logger.info(f"Starting report generation for session: {session_id}")
        
        output_dir = os.path.join(config.PROCESSED_DIR, session_id)
        
        # Check if session exists
        if not os.path.exists(output_dir):
            logger.error(f"Session directory not found: {output_dir}")
            return jsonify({"error": "Session not found"}), 404
        
        # Load VARI summary
        vari_summary_path = os.path.join(output_dir, "vari", "vari_summary.json")
        if not os.path.exists(vari_summary_path):
            logger.error(f"VARI summary not found: {vari_summary_path}")
            return jsonify({"error": "VARI analysis not complete. Please wait for processing to finish."}), 404
        
        logger.info(f"Loading VARI summary from: {vari_summary_path}")
        with open(vari_summary_path, 'r') as f:
            vari_summary = json.load(f)
        
        # Find original frames and heatmaps
        frames_dir = os.path.join(output_dir, "frames")
        heatmap_dir = os.path.join(output_dir, "vari", "vari_heatmaps")
        
        # Get representative heatmap for summary
        vari_heatmap = None
        thermal_map = None
        
        if os.path.exists(heatmap_dir):
            heatmaps = sorted([f for f in os.listdir(heatmap_dir) if f.endswith('.png')])
            if heatmaps:
                # Use middle frame as representative
                mid_idx = len(heatmaps) // 2
                vari_heatmap = os.path.join(heatmap_dir, heatmaps[mid_idx])
                logger.info(f"Representative heatmap: {vari_heatmap}")
        
        # Collect frame comparisons (original vs analyzed)
        frame_comparisons = []
        if os.path.exists(frames_dir) and os.path.exists(heatmap_dir):
            original_frames = sorted([f for f in os.listdir(frames_dir) 
                                     if f.lower().endswith(('.png', '.jpg', '.jpeg'))])
            heatmap_frames = sorted([f for f in os.listdir(heatmap_dir) if f.endswith('.png')])
            
            logger.info(f"Found {len(original_frames)} original frames, {len(heatmap_frames)} heatmaps")
            
            # Take every 3rd frame to avoid too many images (max 5 comparisons)
            step = max(1, len(original_frames) // 5)
            for i in range(0, min(len(original_frames), len(heatmap_frames)), step):
                if len(frame_comparisons) >= 5:
                    break
                frame_comparisons.append({
                    'frame_number': i + 1,
                    'original': os.path.join(frames_dir, original_frames[i]),
                    'heatmap': os.path.join(heatmap_dir, heatmap_frames[i])
                })
            logger.info(f"Prepared {len(frame_comparisons)} frame comparisons")
        
        # Try to load thermal data if available
        thermal_data = None
        thermal_analysis_path = os.path.join(output_dir, "thermal_analysis.json")
        if os.path.exists(thermal_analysis_path):
            with open(thermal_analysis_path, 'r') as f:
                thermal_data = json.load(f)
            logger.info("Loaded thermal data")
        
        # Prepare report data
        report_data = {
            'field_id': session_id,
            'date': datetime.now().strftime("%Y-%m-%d"),
            'vari_summary': vari_summary,
            'thermal_data': thermal_data,
            'vari_heatmap': vari_heatmap,
            'thermal_map': thermal_map,
            'frame_count': vari_summary.get('frame_count', 0),
            'frame_comparisons': frame_comparisons,
        }
        
        # Generate PDF/HTML
        report_path = os.path.join(output_dir, "farmer_report.pdf")
        
        # Use absolute path for template directory
        template_dir = os.path.join(os.path.dirname(__file__), "templates")
        logger.info(f"Template directory: {template_dir}")
        
        if not os.path.exists(template_dir):
            logger.error(f"Template directory not found: {template_dir}")
            return jsonify({"error": f"Template directory not found: {template_dir}"}), 500
        
        template_file = os.path.join(template_dir, "farmer_report.html")
        if not os.path.exists(template_file):
            logger.error(f"Template file not found: {template_file}")
            return jsonify({"error": f"Template file not found: {template_file}"}), 500
        
        logger.info("Initializing report generator...")
        generator = ReportGenerator(template_dir=template_dir)
        
        logger.info("Generating report...")
        pdf_bytes = generator.generate(report_data, report_path)
        
        if not pdf_bytes:
            logger.error("Report generation returned empty bytes")
            return jsonify({"error": "Failed to generate report - empty output"}), 500
        
        logger.info(f"Report generated successfully: {len(pdf_bytes)} bytes")
        
        # Determine if it's HTML or PDF based on content
        is_html = pdf_bytes.startswith(b'<!DOCTYPE') or pdf_bytes.startswith(b'<html')
        logger.info(f"Report type: {'HTML' if is_html else 'PDF'}")
        
        return send_file(
            report_path,
            mimetype="text/html" if is_html else "application/pdf",
            as_attachment=not is_html,  # View HTML in browser, download PDF
            download_name=f"kosero-field-report-{session_id[:8]}.{'html' if is_html else 'pdf'}"
        )
        
    except Exception as e:
        logger.exception(f"Report generation failed for session {session_id}")
        return jsonify({"error": f"Report generation failed: {str(e)}"}), 500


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


# ========== THERMAL STREAM MONITORING ==========

# Global thermal stream state
thermal_streams: Dict[str, Any] = {}


@app.route("/thermal-monitor")
def thermal_monitor_page():
    """Serve thermal monitoring web interface."""
    return render_template("thermal_monitor.html")


@app.route("/api/thermal-stream/start", methods=["POST"])
def start_thermal_stream():
    """Start a thermal stream monitoring session."""
    data = request.get_json() or {}
    stream_url = data.get("stream_url")
    
    if not stream_url:
        return jsonify({"error": "stream_url is required"}), 400
    
    stream_id = str(uuid.uuid4())
    
    # Configuration from request or defaults
    config_data = {
        "t_min": data.get("t_min", 20.0),
        "t_max": data.get("t_max", 45.0),
        "t_wet": data.get("t_wet", 25.0),
        "t_dry": data.get("t_dry", 35.0),
        "history_size": data.get("history_size", 60),
    }
    
    from processing.thermal_stream import ThermalStreamAnalyzer, StreamConfig
    
    stream_config = StreamConfig(**config_data)
    analyzer = ThermalStreamAnalyzer(stream_config)
    
    # Store stream state
    thermal_streams[stream_id] = {
        "stream_url": stream_url,
        "analyzer": analyzer,
        "config": config_data,
        "active": True,
        "roi": None,
    }
    
    logger.info(f"Started thermal stream {stream_id}: {stream_url}")
    
    return jsonify({
        "stream_id": stream_id,
        "config": config_data,
        "message": "Thermal stream started"
    }), 200


@app.route("/api/thermal-stream/<stream_id>/stop", methods=["POST"])
def stop_thermal_stream(stream_id):
    """Stop a thermal stream monitoring session."""
    if stream_id not in thermal_streams:
        return jsonify({"error": "Stream not found"}), 404
    
    thermal_streams[stream_id]["active"] = False
    
    # Export final data
    analyzer = thermal_streams[stream_id]["analyzer"]
    stats = analyzer.get_statistics()
    
    del thermal_streams[stream_id]
    
    logger.info(f"Stopped thermal stream {stream_id}")
    
    return jsonify({
        "message": "Stream stopped",
        "final_stats": stats
    }), 200


@app.route("/api/thermal-stream/<stream_id>/roi", methods=["POST"])
def set_thermal_roi(stream_id):
    """Set ROI for thermal stream."""
    if stream_id not in thermal_streams:
        return jsonify({"error": "Stream not found"}), 404
    
    data = request.get_json() or {}
    roi = data.get("roi")  # Expected: [x1, y1, x2, y2] or null
    
    if roi and len(roi) == 4:
        thermal_streams[stream_id]["roi"] = tuple(roi)
    else:
        thermal_streams[stream_id]["roi"] = None
    
    return jsonify({"message": "ROI updated", "roi": roi}), 200


@app.route("/api/thermal-stream/<stream_id>/stats", methods=["GET"])
def get_thermal_stats(stream_id):
    """Get current statistics for thermal stream."""
    if stream_id not in thermal_streams:
        return jsonify({"error": "Stream not found"}), 404
    
    analyzer = thermal_streams[stream_id]["analyzer"]
    stats = analyzer.get_statistics()
    
    # Get latest analysis if available
    latest = None
    if analyzer.history:
        last = analyzer.history[-1]
        latest = {
            "frame_number": last.frame_number,
            "timestamp": last.timestamp,
            "canopy_temp": last.canopy_temp,
            "cwsi": last.cwsi,
            "ig_index": last.ig_index,
            "stress_level": last.stress_level,
            "stress_color": last.stress_color,
        }
    
    # Get trend
    trend, trend_color = analyzer.get_trend()
    
    return jsonify({
        "stats": stats,
        "latest": latest,
        "trend": trend,
        "trend_color": trend_color,
        "config": thermal_streams[stream_id]["config"],
    }), 200


@app.route("/api/thermal-stream/<stream_id>/export", methods=["GET"])
def export_thermal_data(stream_id):
    """Export thermal analysis data to CSV."""
    if stream_id not in thermal_streams:
        return jsonify({"error": "Stream not found"}), 404
    
    analyzer = thermal_streams[stream_id]["analyzer"]
    
    # Create temp file
    import tempfile
    fd, temp_path = tempfile.mkstemp(suffix=".csv")
    os.close(fd)
    
    analyzer.export_history_csv(temp_path)
    
    return send_file(
        temp_path,
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"thermal_analysis_{stream_id}.csv"
    )


def generate_thermal_frames(stream_id):
    """
    Generator for thermal video frames with analysis overlay.
    
    Yields MJPEG stream of analyzed frames.
    """
    if stream_id not in thermal_streams:
        return
    
    stream_data = thermal_streams[stream_id]
    stream_url = stream_data["stream_url"]
    analyzer = stream_data["analyzer"]
    
    import cv2
    cap = cv2.VideoCapture(stream_url)
    
    if not cap.isOpened():
        logger.error(f"Failed to open thermal stream: {stream_url}")
        return
    
    from processing.thermal_ui import ThermalMonitorUI
    ui = ThermalMonitorUI(analyzer)
    
    try:
        while stream_data["active"]:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.1)
                continue
            
            # Get ROI from stream state
            roi = stream_data.get("roi")
            
            # Analyze frame
            analysis = analyzer.analyze_frame(frame, roi=roi)
            
            # Render frame only (no panel overlay - the web frontend has its own side panel)
            display_frame = ui.render_frame_only(frame, analysis)
            
            # Encode frame as JPEG
            ret, buffer = cv2.imencode('.jpg', display_frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if not ret:
                continue
            
            frame_bytes = buffer.tobytes()
            
            # Yield frame in MJPEG format
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
    finally:
        cap.release()


@app.route("/api/thermal-stream/<stream_id>/video")
def thermal_stream_video(stream_id):
    """Stream thermal video with analysis overlay (MJPEG)."""
    if stream_id not in thermal_streams:
        return jsonify({"error": "Stream not found"}), 404
    
    return Response(
        generate_thermal_frames(stream_id),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


if __name__ == "__main__":
    logger.info("Starting KOSERO API server on http://0.0.0.0:5001")
    app.run(host="0.0.0.0", port=5001, debug=True, threaded=True)

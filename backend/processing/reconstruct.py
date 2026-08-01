"""
3D Reconstruction module for FarmWatch.
Implements Structure-from-Motion (SfM) using OpenCV for feature extraction,
matching, pose estimation, and triangulation. Outputs PLY point clouds
with optional VARI-based vertex coloring.

Primary path: pycolmap (if installed)
Fallback path: OpenCV SIFT/ORB + essential matrix + triangulation
PLY I/O: Native implementation (no open3d dependency)
"""
import logging
import os
import struct
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

import cv2
import numpy as np

logger = logging.getLogger(__name__)


# ============================================================================
# PLY I/O — Native implementation (no open3d needed)
# ============================================================================

def write_ply(filepath: str, points: np.ndarray,
              colors: Optional[np.ndarray] = None,
              normals: Optional[np.ndarray] = None) -> None:
    """
    Write a point cloud to PLY format (ASCII).
    
    Args:
        filepath: Output .ply file path.
        points: Nx3 float array of XYZ coordinates.
        colors: Optional Nx3 uint8 array of RGB colors.
        normals: Optional Nx3 float array of normal vectors.
    """
    n = len(points)
    if n == 0:
        logger.warning("write_ply: empty point cloud, writing empty file")
    
    has_color = colors is not None and len(colors) == n
    has_normal = normals is not None and len(normals) == n
    
    with open(filepath, 'w') as f:
        # Header
        f.write("ply\n")
        f.write("format ascii 1.0\n")
        f.write(f"element vertex {n}\n")
        f.write("property float x\n")
        f.write("property float y\n")
        f.write("property float z\n")
        if has_normal:
            f.write("property float nx\n")
            f.write("property float ny\n")
            f.write("property float nz\n")
        if has_color:
            f.write("property uchar red\n")
            f.write("property uchar green\n")
            f.write("property uchar blue\n")
        f.write("end_header\n")
        
        # Data
        for i in range(n):
            line = f"{points[i, 0]:.6f} {points[i, 1]:.6f} {points[i, 2]:.6f}"
            if has_normal:
                line += f" {normals[i, 0]:.6f} {normals[i, 1]:.6f} {normals[i, 2]:.6f}"
            if has_color:
                line += f" {int(colors[i, 0])} {int(colors[i, 1])} {int(colors[i, 2])}"
            f.write(line + "\n")
    
    logger.info(f"Wrote {n} points to {filepath}")


def rescale_for_display(points: np.ndarray, target_extent: float = 20.0) -> np.ndarray:
    """
    Recenter and rescale a COPY of the point cloud for visualization only.

    cv2.recoverPose() returns a unit-normalized translation vector, so raw
    SfM point clouds are reconstructed at an arbitrary, usually tiny, scale
    and can drift away from the world origin as poses are composed
    incrementally. Viewers default their camera far from the origin at a
    "real-world" scale (e.g. meters across a field), so an unscaled cloud
    shows up as a miniscule, off-center speck.

    This does NOT mutate the input or affect self.points_3d — camera poses
    (self._all_poses) are still in the original coordinate frame, and VARI
    reprojection depends on that consistency. Only call this on the array
    you're about to write out for display/download.
    """
    if len(points) == 0:
        return points

    centroid = points.mean(axis=0)
    centered = points - centroid

    extent = centered.max(axis=0) - centered.min(axis=0)
    max_extent = float(extent.max())

    if max_extent < 1e-9:
        return centered

    scale = target_extent / max_extent
    return centered * scale


def build_delaunay_mesh(points: np.ndarray) -> Optional[np.ndarray]:
    """
    Build a triangle mesh over a roughly planar point cloud (e.g. a
    downward-looking drone reconstruction of a field) so it can be rendered
    as connected "sticks and dots" instead of a disconnected point spray.

    Finds the point cloud's dominant plane via PCA, projects points onto it,
    and runs a 2D Delaunay triangulation on that projection. The resulting
    triangle indices reference the ORIGINAL 3D points, so the mesh keeps
    real elevation/height variation (e.g. crop canopy bumps) even though
    triangulation itself happens in 2D.

    Returns:
        (M, 3) int array of triangle vertex indices, or None if scipy isn't
        available or there aren't enough points to triangulate.
    """
    if len(points) < 4:
        logger.warning("build_delaunay_mesh: need at least 4 points, got %d", len(points))
        return None

    try:
        from scipy.spatial import Delaunay
    except ImportError:
        logger.warning("build_delaunay_mesh: scipy not installed (pip install scipy). "
                        "Skipping mesh generation; falling back to point-only PLY.")
        return None

    centroid = points.mean(axis=0)
    centered = points - centroid

    # PCA: the two eigenvectors with the largest eigenvalues span the
    # dominant plane; the third (smallest eigenvalue) is the surface normal.
    cov = np.cov(centered.T)
    eigvals, eigvecs = np.linalg.eigh(cov)
    order = np.argsort(eigvals)[::-1]
    plane_basis = eigvecs[:, order[:2]]

    proj_2d = centered @ plane_basis

    try:
        tri = Delaunay(proj_2d)
    except Exception as e:
        logger.warning(f"Delaunay triangulation failed: {e}")
        return None

    return tri.simplices


def filter_local_elevation_outliers(points: np.ndarray, colors: np.ndarray,
                                     sources: List, k: int = 8,
                                     z_threshold: float = 2.5) -> Tuple[np.ndarray, np.ndarray, List]:
    """
    Remove points whose height relative to their immediate neighbors is an
    outlier, even if the point isn't far from the cloud's overall centroid.

    _filter_points (global centroid-distance outlier removal) doesn't catch
    this: a triangulated point can sit close to the cloud's center of mass
    while still having a wildly wrong depth compared to its neighbors —
    that's exactly what shows up as a sharp spike once the cloud is meshed.

    Finds the point cloud's dominant plane via PCA (same approach as
    build_delaunay_mesh), measures each point's "height" as its distance
    from that plane, then — using 2D nearest neighbors on the plane — flags
    points whose height deviates from their local neighborhood's median
    height by more than z_threshold local standard deviations.
    """
    if len(points) < k + 1:
        return points, colors, sources

    try:
        from scipy.spatial import cKDTree
    except ImportError:
        logger.warning("filter_local_elevation_outliers: scipy not installed, skipping")
        return points, colors, sources

    centroid = points.mean(axis=0)
    centered = points - centroid

    cov = np.cov(centered.T)
    eigvals, eigvecs = np.linalg.eigh(cov)
    order = np.argsort(eigvals)[::-1]
    plane_basis = eigvecs[:, order[:2]]
    normal = eigvecs[:, order[2]]

    proj_2d = centered @ plane_basis
    height = centered @ normal  # signed distance off the dominant plane

    tree = cKDTree(proj_2d)
    _, neighbor_idx = tree.query(proj_2d, k=min(k + 1, len(points)))

    keep_mask = np.ones(len(points), dtype=bool)
    for i in range(len(points)):
        neighbors = neighbor_idx[i][1:]  # exclude self (always nearest to itself)
        if len(neighbors) < 3:
            continue
        local_heights = height[neighbors]
        local_median = np.median(local_heights)
        local_std = np.std(local_heights)
        if local_std < 1e-9:
            continue
        if abs(height[i] - local_median) > z_threshold * local_std:
            keep_mask[i] = False

    filtered_points = points[keep_mask]
    filtered_colors = colors[keep_mask]
    filtered_sources = [s for s, m in zip(sources, keep_mask) if m]

    removed = len(points) - len(filtered_points)
    if removed > 0:
        logger.info(f"filter_local_elevation_outliers: {removed} spike points removed "
                    f"({len(filtered_points)} remaining)")

    return filtered_points, filtered_colors, filtered_sources


def laplacian_smooth_mesh(points: np.ndarray, faces: Optional[np.ndarray],
                           iterations: int = 3, lambda_factor: float = 0.5) -> np.ndarray:
    """
    Smooth a triangle mesh by pulling each vertex partway toward the average
    position of its directly-connected neighbors, repeated over a few
    iterations. This rounds off remaining jaggedness in the surface without
    needing denser or cleaner source points — it trades a small amount of
    genuine detail for a much more readable, less spiky shape.

    Vertices not referenced by any face (no neighbors) are left untouched.
    Returns a NEW points array; faces/indices are unchanged since only
    positions move, not connectivity.
    """
    if faces is None or len(faces) == 0 or iterations <= 0:
        return points

    n = len(points)
    neighbors = [set() for _ in range(n)]
    for tri in faces:
        a, b, c = int(tri[0]), int(tri[1]), int(tri[2])
        neighbors[a].update([b, c])
        neighbors[b].update([a, c])
        neighbors[c].update([a, b])

    smoothed = points.copy()
    for _ in range(iterations):
        new_smoothed = smoothed.copy()
        for i in range(n):
            if not neighbors[i]:
                continue
            neighbor_avg = smoothed[list(neighbors[i])].mean(axis=0)
            new_smoothed[i] = (1 - lambda_factor) * smoothed[i] + lambda_factor * neighbor_avg
        smoothed = new_smoothed

    return smoothed


def trim_long_edges(points: np.ndarray, faces: Optional[np.ndarray],
                     std_multiplier: float = 2.0) -> Optional[np.ndarray]:
    """
    Drop Delaunay triangles that have at least one edge much longer than
    typical — these are the triangles that bridge gaps/holes in the point
    cloud and show up as long stray "sticks" crossing empty space in the
    viewer instead of a clean connected surface.
    """
    if faces is None or len(faces) == 0:
        return faces

    def edge_len(a, b):
        return np.linalg.norm(points[a] - points[b])

    edge_lengths = []
    for tri in faces:
        edge_lengths.extend([
            edge_len(tri[0], tri[1]),
            edge_len(tri[1], tri[2]),
            edge_len(tri[2], tri[0]),
        ])
    edge_lengths = np.array(edge_lengths)
    threshold = edge_lengths.mean() + std_multiplier * edge_lengths.std()

    keep = []
    for tri in faces:
        e0 = edge_len(tri[0], tri[1])
        e1 = edge_len(tri[1], tri[2])
        e2 = edge_len(tri[2], tri[0])
        if max(e0, e1, e2) <= threshold:
            keep.append(tri)

    logger.info(f"trim_long_edges: kept {len(keep)}/{len(faces)} triangles "
                f"(threshold={threshold:.3f})")
    return np.array(keep) if keep else None


def write_ply_mesh(filepath: str, points: np.ndarray,
                    colors: Optional[np.ndarray] = None,
                    faces: Optional[np.ndarray] = None) -> None:
    """
    Write a point cloud to PLY format, optionally including a triangle face
    list so viewers render connected "sticks" (edges) between vertex "dots"
    instead of a disconnected point spray. If faces is None, behaves like
    write_ply() but keeps a separate name so call sites are explicit about
    intent.
    """
    n = len(points)
    has_color = colors is not None and len(colors) == n
    has_faces = faces is not None and len(faces) > 0

    with open(filepath, 'w') as f:
        f.write("ply\n")
        f.write("format ascii 1.0\n")
        f.write(f"element vertex {n}\n")
        f.write("property float x\n")
        f.write("property float y\n")
        f.write("property float z\n")
        if has_color:
            f.write("property uchar red\n")
            f.write("property uchar green\n")
            f.write("property uchar blue\n")
        if has_faces:
            f.write(f"element face {len(faces)}\n")
            f.write("property list uchar int vertex_indices\n")
        f.write("end_header\n")

        for i in range(n):
            line = f"{points[i, 0]:.6f} {points[i, 1]:.6f} {points[i, 2]:.6f}"
            if has_color:
                line += f" {int(colors[i, 0])} {int(colors[i, 1])} {int(colors[i, 2])}"
            f.write(line + "\n")

        if has_faces:
            for tri in faces:
                f.write(f"3 {int(tri[0])} {int(tri[1])} {int(tri[2])}\n")

    face_note = f", {len(faces)} faces" if has_faces else " (no faces — points only)"
    logger.info(f"Wrote {n} points{face_note} to {filepath}")


def read_ply(filepath: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
    """
    Read a PLY file (ASCII format).
    
    Returns:
        Tuple of (points Nx3, colors Nx3 or None)
    """
    points = []
    colors = []
    has_color = False
    in_header = True
    num_vertices = 0
    properties = []
    
    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            if in_header:
                if line.startswith("element vertex"):
                    num_vertices = int(line.split()[-1])
                elif line.startswith("property"):
                    properties.append(line)
                    if "red" in line or "green" in line or "blue" in line:
                        has_color = True
                elif line == "end_header":
                    in_header = False
            else:
                parts = line.split()
                if len(parts) >= 3:
                    points.append([float(parts[0]), float(parts[1]), float(parts[2])])
                    if has_color and len(parts) >= 6:
                        # Colors might be after normals; find the right indices
                        # For simplicity, assume last 3 are RGB if has_color
                        colors.append([int(float(parts[-3])), int(float(parts[-2])),
                                       int(float(parts[-1]))])
    
    pts = np.array(points, dtype=np.float64) if points else np.zeros((0, 3))
    cols = np.array(colors, dtype=np.uint8) if colors else None
    return pts, cols


# ============================================================================
# Camera intrinsics estimation
# ============================================================================

def estimate_intrinsics(width: int, height: int, fov_degrees: float = 60.0) -> np.ndarray:
    """
    Estimate camera intrinsic matrix from image dimensions and assumed FOV.
    DJI Tello has approximately 82.6° FOV, but 60° is a safer default
    for generic drone footage.
    
    Args:
        width: Image width in pixels.
        height: Image height in pixels.
        fov_degrees: Horizontal field of view in degrees.
        
    Returns:
        3x3 intrinsic matrix K.
    """
    fov_rad = np.radians(fov_degrees)
    fx = (width / 2.0) / np.tan(fov_rad / 2.0)
    fy = fx  # Assume square pixels
    cx = width / 2.0
    cy = height / 2.0
    
    K = np.array([
        [fx, 0,  cx],
        [0,  fy, cy],
        [0,  0,  1.0]
    ], dtype=np.float64)
    
    logger.info(f"Estimated intrinsics: fx={fx:.1f}, fy={fy:.1f}, "
                f"cx={cx:.1f}, cy={cy:.1f} (FOV={fov_degrees}°)")
    return K


# ============================================================================
# Reconstructor class
# ============================================================================

class Reconstructor:
    """
    Handles 3D reconstruction using Structure-from-Motion.
    
    Primary path: pycolmap (if installed)
    Fallback path: OpenCV SIFT + essential matrix + triangulation
    """
    
    def __init__(self, output_dir: str, fov_degrees: float = 60.0):
        """
        Initialize Reconstructor.
        
        Args:
            output_dir: Directory to save reconstruction outputs.
            fov_degrees: Assumed horizontal FOV for camera intrinsics estimation.
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.fov_degrees = fov_degrees
        
        # Reconstruction state (populated after run)
        self.camera_poses: List[Tuple[np.ndarray, np.ndarray]] = []  # List of (R, t) pairs
        self.K: Optional[np.ndarray] = None  # Intrinsic matrix
        self.points_3d: Optional[np.ndarray] = None
        self.point_colors: Optional[np.ndarray] = None
        self.point_source_frames: Optional[List[List[int]]] = None  # Per-point list of source frame indices
        self.frame_paths: List[str] = []

    def run_pycolmap(self, image_dir: str) -> str:
        """Primary path using COLMAP via pycolmap."""
        out_ply = self.output_dir / "dense.ply"
        logger.info(f"Running pycolmap on {image_dir}")
        try:
            import pycolmap
            # Setup database and paths
            database_path = self.output_dir / "database.db"
            if database_path.exists():
                database_path.unlink()
                
            pycolmap.extract_features(database_path, Path(image_dir))
            pycolmap.match_exhaustive(database_path)
            
            maps = pycolmap.incremental_mapping(database_path, Path(image_dir), self.output_dir)
            if not maps:
                logger.error("COLMAP failed to reconstruct any maps")
                return ""
                
            # Take the best map (most registered images)
            best_map = maps[0]
            logger.info(f"Registered {best_map.num_reg_images()} cameras, "
                        f"{best_map.num_points3D()} points")
            
            out_path = self.output_dir / "sparse.ply"
            best_map.write_ply(out_path)
            return str(out_path)
            
        except ImportError:
            logger.warning("pycolmap not installed. Falling back to OpenCV SfM.")
            return ""
        except Exception as e:
            logger.exception("pycolmap failed")
            return ""

    def run_sfm(self, image_paths: List[str],
                feature_type: str = "sift",
                match_type: str = "sequential") -> str:
        """
        Full Structure-from-Motion pipeline using OpenCV.
        
        Args:
            image_paths: List of paths to input images (ordered).
            feature_type: 'sift' or 'orb' for feature detection.
            match_type: 'sequential' (adjacent pairs) or 'exhaustive' (all pairs).
            
        Returns:
            Path to output PLY file, or empty string on failure.
        """
        if len(image_paths) < 2:
            logger.error("Need at least 2 images for SfM reconstruction")
            return ""
        
        self.frame_paths = image_paths
        
        # Read first image to get dimensions
        img0 = cv2.imread(image_paths[0])
        if img0 is None:
            logger.error(f"Cannot read first image: {image_paths[0]}")
            return ""
        
        h, w = img0.shape[:2]
        self.K = estimate_intrinsics(w, h, self.fov_degrees)
        
        logger.info(f"Starting OpenCV SfM with {len(image_paths)} images "
                     f"({w}x{h}), feature_type={feature_type}")
        
        # Step 1: Detect features in all images
        logger.info("Step 1/4: Detecting features...")
        keypoints_list, descriptors_list, images = self._detect_features(
            image_paths, feature_type)
        
        if len(keypoints_list) < 2:
            logger.error("Feature detection failed on too many images")
            return ""
        
        # Step 2: Match features between image pairs
        logger.info("Step 2/4: Matching features...")
        matches_dict = self._match_features(
            keypoints_list, descriptors_list, feature_type, match_type)
        
        if not matches_dict:
            logger.error("No valid matches found between any image pairs")
            return ""
        
        # Step 3: Recover poses and triangulate
        logger.info("Step 3/4: Recovering poses and triangulating...")
        all_points, all_colors, all_source_frames = self._incremental_sfm(
            keypoints_list, descriptors_list, matches_dict, images)
        
        if len(all_points) == 0:
            logger.error("Triangulation produced zero 3D points")
            return ""
        
        # Step 4: Filter outliers and export
        logger.info("Step 4/4: Filtering and exporting...")
        filtered_points, filtered_colors, filtered_sources = self._filter_points(
            all_points, all_colors, all_source_frames)

        # Second-pass filter: catches spike points that are close to the
        # cloud's centroid overall but wildly wrong relative to their
        # immediate neighbors — the main cause of jagged mesh spikes.
        filtered_points, filtered_colors, filtered_sources = filter_local_elevation_outliers(
            filtered_points, filtered_colors, filtered_sources)

        self.points_3d = filtered_points
        self.point_colors = filtered_colors
        self.point_source_frames = filtered_sources
        
        # Export PLY
        # NOTE: self.points_3d stays in the original SfM coordinate frame
        # (needed later by project_vari_to_3d, which reprojects through
        # self._all_poses). We only rescale/mesh a COPY for display.
        out_ply = str(self.output_dir / "reconstruction.ply")
        display_points = rescale_for_display(filtered_points, target_extent=20.0)
        faces = build_delaunay_mesh(display_points)
        faces = trim_long_edges(display_points, faces)
        display_points = laplacian_smooth_mesh(display_points, faces, iterations=3, lambda_factor=0.5)
        write_ply_mesh(out_ply, display_points, filtered_colors, faces)
        
        # Diagnostics
        coverage = len(self.camera_poses) / len(image_paths) * 100
        logger.info(f"SfM complete: {len(filtered_points)} points, "
                     f"{len(self.camera_poses)}/{len(image_paths)} cameras registered "
                     f"({coverage:.0f}% coverage)")
        
        if coverage < 60:
            logger.warning(f"Low camera registration coverage ({coverage:.0f}%). "
                           "Point cloud may be incomplete. Consider using more "
                           "overlapping frames or adjusting feature thresholds.")
        
        # Save reconstruction metadata
        meta = {
            "num_points": len(filtered_points),
            "num_cameras_registered": len(self.camera_poses),
            "num_images_input": len(image_paths),
            "coverage_pct": round(coverage, 1),
            "feature_type": feature_type,
            "match_type": match_type,
            "fov_degrees": self.fov_degrees,
            "image_size": [w, h],
            "output_ply": out_ply,
        }
        
        import json
        meta_path = self.output_dir / "reconstruction_meta.json"
        with open(meta_path, 'w') as f:
            json.dump(meta, f, indent=2)
        
        return out_ply

    def _detect_features(self, image_paths: List[str],
                         feature_type: str) -> Tuple[List, List, List]:
        """Detect keypoints and descriptors in all images."""
        if feature_type == "sift":
            detector = cv2.SIFT_create(nfeatures=5000)
        elif feature_type == "orb":
            detector = cv2.ORB_create(nfeatures=5000)
        else:
            logger.warning(f"Unknown feature type '{feature_type}', defaulting to SIFT")
            detector = cv2.SIFT_create(nfeatures=5000)
        
        keypoints_list = []
        descriptors_list = []
        images = []
        
        for i, path in enumerate(image_paths):
            img = cv2.imread(path)
            if img is None:
                logger.warning(f"Skipping unreadable image: {path}")
                keypoints_list.append(None)
                descriptors_list.append(None)
                images.append(None)
                continue
            
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            kps, descs = detector.detectAndCompute(gray, None)
            
            if kps is None or descs is None or len(kps) < 10:
                logger.warning(f"Too few features in image {i}: {path}")
                keypoints_list.append(None)
                descriptors_list.append(None)
                images.append(img)
                continue
            
            keypoints_list.append(kps)
            descriptors_list.append(descs)
            images.append(img)
            logger.debug(f"Image {i}: {len(kps)} features detected")
        
        valid = sum(1 for k in keypoints_list if k is not None)
        logger.info(f"Feature detection: {valid}/{len(image_paths)} images with valid features")
        return keypoints_list, descriptors_list, images

    def _match_features(self, keypoints_list: List, descriptors_list: List,
                        feature_type: str, match_type: str) -> Dict:
        """
        Match features between image pairs.
        
        Returns:
            Dict mapping (i, j) -> list of cv2.DMatch objects.
        """
        n = len(keypoints_list)
        
        # Setup matcher
        if feature_type == "sift":
            matcher = cv2.BFMatcher(cv2.NORM_L2, crossCheck=False)
        else:
            matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
        
        matches_dict = {}
        
        # Determine which pairs to match
        if match_type == "sequential":
            # Match adjacent frames + skip-one for robustness
            pairs = []
            for i in range(n - 1):
                pairs.append((i, i + 1))
            for i in range(n - 2):
                pairs.append((i, i + 2))
        else:  # exhaustive
            pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
        
        for (i, j) in pairs:
            if (descriptors_list[i] is None or descriptors_list[j] is None):
                continue
            
            try:
                raw_matches = matcher.knnMatch(descriptors_list[i],
                                                descriptors_list[j], k=2)
            except cv2.error:
                continue
            
            # Lowe's ratio test
            good = []
            for m_pair in raw_matches:
                if len(m_pair) == 2:
                    m, n_match = m_pair
                    if m.distance < 0.75 * n_match.distance:
                        good.append(m)
            
            if len(good) >= 15:  # Minimum matches for reliable geometry
                matches_dict[(i, j)] = good
                logger.debug(f"Pair ({i},{j}): {len(good)} good matches")
            else:
                logger.debug(f"Pair ({i},{j}): only {len(good)} matches (skipped)")
        
        logger.info(f"Feature matching: {len(matches_dict)} valid pairs found")
        return matches_dict

    def _incremental_sfm(self, keypoints_list: List, descriptors_list: List,
                         matches_dict: Dict, images: List) -> Tuple[np.ndarray, np.ndarray, List]:
        """
        Incremental SfM: start with a pair, then add cameras one by one.
        
        Returns:
            Tuple of (points Nx3, colors Nx3 uint8, source_frames list of lists)
        """
        n_images = len(keypoints_list)
        K = self.K
        
        # Initialize pose storage: camera i has rotation R_i and translation t_i
        # such that X_cam = R_i @ X_world + t_i
        poses = [None] * n_images  # (R, t) or None if not registered
        
        # Find the best initial pair by trying top candidates sorted by match count
        # and picking the one with most recoverPose inliers
        sorted_pairs = sorted(matches_dict.keys(),
                              key=lambda pair: len(matches_dict[pair]),
                              reverse=True)
        
        best_pair = None
        best_R, best_t = None, None
        best_inliers = 0
        
        for candidate_pair in sorted_pairs[:min(20, len(sorted_pairs))]:
            ci, cj = candidate_pair
            cmatches = matches_dict[candidate_pair]
            
            c_pts0 = np.float64([keypoints_list[ci][m.queryIdx].pt for m in cmatches])
            c_pts1 = np.float64([keypoints_list[cj][m.trainIdx].pt for m in cmatches])
            
            E_c, mask_ec = cv2.findEssentialMat(c_pts0, c_pts1, K, method=cv2.RANSAC,
                                                 prob=0.999, threshold=1.0)
            if E_c is None:
                continue
            
            n_inliers_c, R_c, t_c, mask_pc = cv2.recoverPose(E_c, c_pts0, c_pts1, K, mask=mask_ec)
            
            if n_inliers_c > best_inliers:
                best_inliers = n_inliers_c
                best_pair = candidate_pair
                best_R, best_t = R_c, t_c
        
        if best_pair is None or best_inliers < 10:
            logger.error(f"No valid initial pair found (best had {best_inliers} inliers)")
            return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.uint8), []
        
        i0, i1 = best_pair
        matches_01 = matches_dict[best_pair]
        R, t = best_R, best_t
        
        logger.info(f"Initial pair ({i0}, {i1}): {best_inliers} inliers "
                     f"(tried {min(20, len(sorted_pairs))} pairs)")
        
        # Camera 0 is at origin
        poses[i0] = (np.eye(3), np.zeros((3, 1)))
        poses[i1] = (R, t)
        
        # Triangulate initial pair
        all_points_3d = []
        all_colors = []
        all_source_frames = []
        
        new_pts, new_cols, new_srcs = self._triangulate_pair(
            i0, i1, poses[i0], poses[i1], keypoints_list, matches_dict, images, K)
        
        all_points_3d.extend(new_pts)
        all_colors.extend(new_cols)
        all_source_frames.extend(new_srcs)
        
        registered = {i0, i1}
        
        # Incrementally add remaining cameras
        # Simple strategy: try to register cameras in order of connectivity
        max_iterations = n_images * 2  # Prevent infinite loops
        iteration = 0
        
        while len(registered) < n_images and iteration < max_iterations:
            iteration += 1
            added_any = False
            
            for idx in range(n_images):
                if idx in registered:
                    continue
                if keypoints_list[idx] is None:
                    registered.add(idx)  # Mark as processed (no features)
                    continue
                
                # Find a registered camera that has matches with this one
                best_registered = None
                best_matches = []
                
                for reg_idx in registered:
                    pair_key = (min(idx, reg_idx), max(idx, reg_idx))
                    if pair_key in matches_dict:
                        matches = matches_dict[pair_key]
                        if len(matches) > len(best_matches):
                            best_matches = matches
                            best_registered = reg_idx
                
                if best_registered is None or len(best_matches) < 15:
                    continue
                
                # Recover pose relative to best_registered
                pair_key = (min(idx, best_registered), max(idx, best_registered))
                matches = matches_dict[pair_key]
                
                if idx < best_registered:
                    kps_a = keypoints_list[idx]
                    kps_b = keypoints_list[best_registered]
                    pts_a = np.float64([kps_a[m.queryIdx].pt for m in matches])
                    pts_b = np.float64([kps_b[m.trainIdx].pt for m in matches])
                else:
                    kps_a = keypoints_list[best_registered]
                    kps_b = keypoints_list[idx]
                    pts_a = np.float64([kps_a[m.queryIdx].pt for m in matches])
                    pts_b = np.float64([kps_b[m.trainIdx].pt for m in matches])
                
                E_new, mask_e = cv2.findEssentialMat(
                    pts_a, pts_b, K, method=cv2.RANSAC, prob=0.999, threshold=1.0)
                
                if E_new is None:
                    continue
                
                _, R_rel, t_rel, mask_p = cv2.recoverPose(E_new, pts_a, pts_b, K)
                
                if int(mask_p.sum()) < 10:
                    continue
                
                # Compose with registered camera's global pose
                R_ref, t_ref = poses[best_registered]
                
                if idx < best_registered:
                    # pts_a = idx, pts_b = best_registered
                    # R_rel, t_rel gives pose of best_registered relative to idx
                    # We know best_registered's global pose, so:
                    # R_idx = R_ref @ R_rel.T
                    # t_idx = t_ref - R_idx @ t_rel  -- this is approximate
                    # Simpler: just compose the chain
                    R_new = R_rel.T @ R_ref
                    t_new = R_rel.T @ (t_ref - t_rel)
                else:
                    # pts_a = best_registered, pts_b = idx
                    R_new = R_rel @ R_ref
                    t_new = R_rel @ t_ref + t_rel
                
                poses[idx] = (R_new, t_new)
                registered.add(idx)
                added_any = True
                
                # Triangulate new points with all registered neighbors
                for reg_idx in registered:
                    if reg_idx == idx or poses[reg_idx] is None:
                        continue
                    pair_key = (min(idx, reg_idx), max(idx, reg_idx))
                    if pair_key in matches_dict:
                        new_pts, new_cols, new_srcs = self._triangulate_pair(
                            min(idx, reg_idx), max(idx, reg_idx),
                            poses[min(idx, reg_idx)], poses[max(idx, reg_idx)],
                            keypoints_list, matches_dict, images, K)
                        all_points_3d.extend(new_pts)
                        all_colors.extend(new_cols)
                        all_source_frames.extend(new_srcs)
                        break  # One triangulation per new camera is enough
                
                logger.debug(f"Registered camera {idx} "
                             f"({len(registered)}/{n_images})")
            
            if not added_any:
                break
        
        # Store camera poses
        self.camera_poses = [(R, t) for R, t in [poses[i] for i in range(n_images)]
                              if R is not None] if poses else []
        # Store all poses including None for indexing
        self._all_poses = poses
        
        if all_points_3d:
            points = np.array(all_points_3d, dtype=np.float64)
            colors = np.array(all_colors, dtype=np.uint8)
        else:
            points = np.zeros((0, 3), dtype=np.float64)
            colors = np.zeros((0, 3), dtype=np.uint8)
        
        return points, colors, all_source_frames

    def _triangulate_pair(self, i: int, j: int,
                          pose_i: Tuple, pose_j: Tuple,
                          keypoints_list: List, matches_dict: Dict,
                          images: List, K: np.ndarray) -> Tuple[List, List, List]:
        """Triangulate 3D points from a matched image pair with reprojection error filtering."""
        pair_key = (i, j)
        if pair_key not in matches_dict:
            return [], [], []
        
        matches = matches_dict[pair_key]
        kps_i = keypoints_list[i]
        kps_j = keypoints_list[j]
        
        if kps_i is None or kps_j is None:
            return [], [], []
        
        pts_i = np.float64([kps_i[m.queryIdx].pt for m in matches])
        pts_j = np.float64([kps_j[m.trainIdx].pt for m in matches])
        
        R_i, t_i = pose_i
        R_j, t_j = pose_j
        
        # Projection matrices: P = K @ [R | t]
        P_i = K @ np.hstack([R_i, t_i])
        P_j = K @ np.hstack([R_j, t_j])
        
        # Triangulate
        pts_4d = cv2.triangulatePoints(P_i, P_j, pts_i.T, pts_j.T)
        pts_3d = (pts_4d[:3] / pts_4d[3:]).T  # Convert from homogeneous
        
        # Filter: remove points behind either camera, extreme depth, and high reprojection error
        points_out = []
        colors_out = []
        sources_out = []
        
        max_reproj_err = 2.0  # pixels — tightened from 4.0 to cut down on
        # depth-noisy triangulated points, which show up as sharp spikes
        # once meshed. Trade-off: fewer surviving points on noisy pairs.
        
        for k, pt3d in enumerate(pts_3d):
            # Check if point is in front of both cameras
            pt_cam_i = R_i @ pt3d.reshape(3, 1) + t_i
            pt_cam_j = R_j @ pt3d.reshape(3, 1) + t_j
            
            if pt_cam_i[2, 0] <= 0 or pt_cam_j[2, 0] <= 0:
                continue
            
            # Check for extreme depth (likely outlier) — tighter bound
            if abs(pt3d[0]) > 100 or abs(pt3d[1]) > 100 or abs(pt3d[2]) > 100:
                continue
            
            # Reprojection error check
            proj_i = P_i @ np.append(pt3d, 1.0)
            proj_i = proj_i[:2] / proj_i[2]
            err_i = np.linalg.norm(proj_i - pts_i[k])
            
            proj_j = P_j @ np.append(pt3d, 1.0)
            proj_j = proj_j[:2] / proj_j[2]
            err_j = np.linalg.norm(proj_j - pts_j[k])
            
            if err_i > max_reproj_err or err_j > max_reproj_err:
                continue
            
            # Get color from image i at the keypoint location
            color = [128, 128, 128]  # Default gray
            if images[i] is not None:
                x, y = int(pts_i[k][0]), int(pts_i[k][1])
                h, w = images[i].shape[:2]
                if 0 <= x < w and 0 <= y < h:
                    bgr = images[i][y, x]
                    color = [int(bgr[2]), int(bgr[1]), int(bgr[0])]  # BGR -> RGB
            
            points_out.append(pt3d)
            colors_out.append(color)
            sources_out.append([i, j])
        
        logger.debug(f"Triangulated pair ({i},{j}): "
                      f"{len(points_out)}/{len(pts_3d)} points passed filters")
        return points_out, colors_out, sources_out

    def _filter_points(self, points: List, colors: List,
                       sources: List) -> Tuple[np.ndarray, np.ndarray, List]:
        """
        Statistical outlier removal.
        Removes points whose distance to neighbors exceeds mean + 2*std.
        """
        if isinstance(points, np.ndarray):
            if points.size == 0:
                return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.uint8), []
            pts = points.astype(np.float64)
            cols = np.array(colors, dtype=np.uint8) if not isinstance(colors, np.ndarray) else colors.astype(np.uint8)
        else:
            if len(points) == 0:
                return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.uint8), []
            pts = np.array(points, dtype=np.float64)
            cols = np.array(colors, dtype=np.uint8)
        
        if len(pts) < 10:
            return pts, cols, sources
        
        # Compute distances to centroid
        centroid = np.mean(pts, axis=0)
        distances = np.linalg.norm(pts - centroid, axis=1)
        
        mean_dist = np.mean(distances)
        std_dist = np.std(distances)
        threshold = mean_dist + 2.5 * std_dist
        
        mask = distances < threshold
        filtered_pts = pts[mask]
        filtered_cols = cols[mask]
        filtered_sources = [s for s, m in zip(sources, mask) if m]
        
        removed = len(pts) - len(filtered_pts)
        if removed > 0:
            logger.info(f"Outlier removal: {removed} points removed "
                        f"({len(filtered_pts)} remaining)")
        
        return filtered_pts, filtered_cols, filtered_sources

    def project_vari_to_3d(self, ply_path: str, vari_arrays: Dict[int, np.ndarray],
                           frame_paths: Optional[List[str]] = None) -> str:
        """
        Project VARI values onto 3D point cloud vertices.
        
        For each 3D point, projects it back into its source frames using the
        recovered camera poses, samples the VARI value, and maps it to a
        RdYlGn color.
        
        Args:
            ply_path: Path to the input PLY point cloud.
            vari_arrays: Dict mapping frame_index -> 2D VARI array.
            frame_paths: Optional list of frame paths (for metadata).
            
        Returns:
            Path to VARI-colored PLY file.
        """
        logger.info("Projecting VARI values onto 3D point cloud")
        
        if self.points_3d is None or len(self.points_3d) == 0:
            # Try loading from PLY
            pts, _ = read_ply(ply_path)
            if len(pts) == 0:
                logger.error("No 3D points available for VARI projection")
                return ""
        else:
            pts = self.points_3d
        
        if self.K is None or not hasattr(self, '_all_poses') or self._all_poses is None:
            logger.error("Camera poses not available. Run SfM first.")
            return ""
        
        K = self.K
        poses = self._all_poses
        source_frames = self.point_source_frames if self.point_source_frames else [[] for _ in pts]
        
        # For each point, compute VARI by projecting into source frames
        vari_values = np.zeros(len(pts), dtype=np.float32)
        vari_counts = np.zeros(len(pts), dtype=np.int32)
        
        for pt_idx, (pt3d, src_list) in enumerate(zip(pts, source_frames)):
            frame_indices = src_list if src_list else list(vari_arrays.keys())[:3]
            
            for frame_idx in frame_indices:
                if frame_idx not in vari_arrays:
                    continue
                if poses[frame_idx] is None:
                    continue
                
                R, t = poses[frame_idx]
                vari_map = vari_arrays[frame_idx]
                h, w = vari_map.shape[:2]
                
                # Project 3D point to 2D
                pt_cam = R @ pt3d.reshape(3, 1) + t
                if pt_cam[2, 0] <= 0:
                    continue
                
                pt_2d = K @ pt_cam
                px = int(pt_2d[0, 0] / pt_2d[2, 0])
                py = int(pt_2d[1, 0] / pt_2d[2, 0])
                
                if 0 <= px < w and 0 <= py < h:
                    vari_val = vari_map[py, px]
                    if not np.isnan(vari_val):
                        vari_values[pt_idx] += vari_val
                        vari_counts[pt_idx] += 1
        
        # Average VARI per point
        valid_mask = vari_counts > 0
        vari_values[valid_mask] /= vari_counts[valid_mask]
        
        # Map VARI to RdYlGn colormap colors
        colors = self._vari_to_rdylgn(vari_values)
        
        # Points with no VARI data get gray
        colors[~valid_mask] = [128, 128, 128]
        
        # Export colored PLY
        # `pts` (original scale) was already used above for the reprojection
        # math; only rescale the copy we're about to write for display.
        out_path = str(self.output_dir / "reconstruction_vari_colored.ply")
        display_pts = rescale_for_display(pts, target_extent=20.0)
        faces = build_delaunay_mesh(display_pts)
        faces = trim_long_edges(display_pts, faces)
        display_pts = laplacian_smooth_mesh(display_pts, faces, iterations=3, lambda_factor=0.5)
        write_ply_mesh(out_path, display_pts, colors, faces)
        
        n_colored = int(valid_mask.sum())
        logger.info(f"VARI projection: {n_colored}/{len(pts)} points colored, "
                    f"saved to {out_path}")
        
        return out_path

    def _vari_to_rdylgn(self, vari: np.ndarray) -> np.ndarray:
        """
        Map VARI values to RGB colors using a Red-Yellow-Green colormap.
        VARI range is typically [-1, 1], but we clamp to [-0.5, 0.5] for
        better contrast in typical vegetation scenes.
        """
        try:
            import matplotlib
            import matplotlib.pyplot as plt
            
            # Normalize to [0, 1]
            normalized = np.clip((vari + 0.5) / 1.0, 0, 1)
            cmap = matplotlib.colormaps['RdYlGn']
            rgba = cmap(normalized)
            rgb = (rgba[:, :3] * 255).astype(np.uint8)
            return rgb
        except ImportError:
            # Fallback: simple red-green gradient
            normalized = np.clip((vari + 0.5) / 1.0, 0, 1)
            colors = np.zeros((len(vari), 3), dtype=np.uint8)
            colors[:, 0] = ((1 - normalized) * 255).astype(np.uint8)  # Red
            colors[:, 1] = (normalized * 255).astype(np.uint8)        # Green
            colors[:, 2] = 50  # Slight blue
            return colors
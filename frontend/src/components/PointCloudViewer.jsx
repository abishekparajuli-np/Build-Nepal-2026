import React, { useRef, useEffect, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

/**
 * Inline Three.js point cloud + mesh viewer.
 * Loads a PLY file from a URL. Always renders the raw points (dots) —
 * including any gaps or disconnected clusters, since those are genuine
 * data, not artifacts to hide. If the PLY also contains a face list, layers
 * a translucent lit surface + wireframe ("sticks") on top, so the mesh's
 * connective structure is visible alongside, not instead of, the real data.
 */
export default function PointCloudViewer({ plyUrl, height = 500 }) {
  const mountRef = useRef(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [pointCount, setPointCount] = useState(0);
  const [faceCount, setFaceCount] = useState(0);
  const [renderedAsMesh, setRenderedAsMesh] = useState(false);

  useEffect(() => {
    if (!plyUrl || !mountRef.current) return;

    const container = mountRef.current;
    const width = container.clientWidth;
    const h = height;

    // Scene setup
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x1a1a2e);

    const camera = new THREE.PerspectiveCamera(60, width / h, 0.01, 1000);
    camera.position.set(0, 0, 5);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, h);
    renderer.setPixelRatio(window.devicePixelRatio);
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.1;
    // No auto-rotate — the scene should stay put until the user drags it.
    controls.autoRotate = false;

    // Axes helper
    const axes = new THREE.AxesHelper(1);
    scene.add(axes);

    // Lighting — required for MeshStandardMaterial to read as a shaded
    // solid surface instead of a flat silhouette. Without this, a filled
    // mesh renders pure black.
    const ambient = new THREE.AmbientLight(0xffffff, 0.5);
    scene.add(ambient);
    const keyLight = new THREE.DirectionalLight(0xffffff, 1.2);
    keyLight.position.set(3, 5, 4);
    scene.add(keyLight);
    const fillLight = new THREE.DirectionalLight(0xaaccff, 0.4);
    fillLight.position.set(-4, -2, -3);
    scene.add(fillLight);

    let pointsObj = null;
    let linesObj = null;
    let meshObj = null;

    // Load PLY manually (avoid PLYLoader dependency issues)
    fetch(plyUrl)
      .then(res => {
        if (!res.ok) throw new Error('Point cloud not available');
        return res.text();
      })
      .then(text => {
        const { positions, colors, count, faces } = parsePLY(text);
        setPointCount(count);
        setFaceCount(faces.length / 3);

        if (count === 0) {
          setError('Point cloud is empty');
          setLoading(false);
          return;
        }

        const geometry = new THREE.BufferGeometry();
        geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
        if (colors.length > 0) {
          geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
        }

        // Bake centering + scaling directly into the geometry's vertex data
        // (rather than into the Object3D's .position/.scale). This avoids
        // any order-of-operations mismatch between the points and the edge
        // mesh, and guarantees the cloud sits at the origin regardless of
        // whatever raw scale/offset the backend PLY came in at.
        geometry.computeBoundingBox();
        const box = geometry.boundingBox;
        const center = new THREE.Vector3();
        box.getCenter(center);
        const size = new THREE.Vector3();
        box.getSize(size);
        const maxDim = Math.max(size.x, size.y, size.z, 1e-9);
        const targetSize = 3.0;
        const fitScale = targetSize / maxDim;

        geometry.translate(-center.x, -center.y, -center.z);
        geometry.scale(fitScale, fitScale, fitScale);
        geometry.computeBoundingSphere();

        const hasMesh = faces.length > 0;
        setRenderedAsMesh(hasMesh);

        // --- Dots: always rendered. This is the raw data — including gaps
        // and isolated clusters that are genuinely part of the reconstruction,
        // not an artifact to hide. A forced single surface across
        // disconnected clusters misrepresents what was actually captured. ---
        const pointMaterial = new THREE.PointsMaterial({
          size: 0.02,
          vertexColors: colors.length > 0,
          sizeAttenuation: true,
        });
        pointsObj = new THREE.Points(geometry, pointMaterial);
        scene.add(pointsObj);

        if (hasMesh) {
          // --- Sticks: a translucent shaded surface layered on top of the
          // dots, so you can see both the connective structure the mesh
          // found AND the underlying points it was built from — including
          // wherever the mesh doesn't (or shouldn't) connect. ---
          const meshGeometry = new THREE.BufferGeometry();
          meshGeometry.setAttribute('position', geometry.getAttribute('position').clone());
          if (colors.length > 0) {
            meshGeometry.setAttribute('color', geometry.getAttribute('color').clone());
          }
          meshGeometry.setIndex(faces);
          meshGeometry.computeVertexNormals(); // needed for lighting to shade correctly

          const meshMaterial = new THREE.MeshStandardMaterial({
            vertexColors: colors.length > 0,
            color: colors.length > 0 ? 0xffffff : 0x9fd8a0,
            roughness: 0.85,
            metalness: 0.0,
            side: THREE.DoubleSide, // sparse SfM meshes have inconsistent winding; light both faces
            flatShading: true, // faceted look is more honest about sparse input than fake-smooth
            transparent: true,
            opacity: 0.55, // lets the underlying points show through
          });
          meshObj = new THREE.Mesh(meshGeometry, meshMaterial);
          scene.add(meshObj);

          // Wireframe overlay so the triangulation itself ("sticks") is
          // legible on top of the translucent surface.
          const wireframeGeom = new THREE.WireframeGeometry(meshGeometry);
          const lineMaterial = new THREE.LineBasicMaterial({
            color: 0x8fd3ff,
            transparent: true,
            opacity: 0.35,
          });
          linesObj = new THREE.LineSegments(wireframeGeom, lineMaterial);
          scene.add(linesObj);
        }

        // Auto-fit the camera to whatever the actual bounding sphere ended
        // up being, instead of a hardcoded position. This is what makes
        // "zoomed to that place" work regardless of the cloud's real scale.
        const sphere = geometry.boundingSphere;
        const fitRadius = sphere ? Math.max(sphere.radius, 0.05) : targetSize / 2;
        const fovRad = (camera.fov * Math.PI) / 180;
        const distance = (fitRadius / Math.sin(fovRad / 2)) * 1.3; // 1.3 = margin

        controls.target.set(0, 0, 0);
        camera.position.set(0, fitRadius * 0.4, distance);
        camera.near = Math.max(distance / 100, 0.001);
        camera.far = distance * 100;
        camera.updateProjectionMatrix();
        controls.minDistance = fitRadius * 0.1;
        controls.maxDistance = distance * 5;
        controls.update();

        setLoading(false);
      })
      .catch(err => {
        setError(err.message);
        setLoading(false);
      });

    // Animation loop
    let animId;
    const animate = () => {
      animId = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    // Resize handler
    const handleResize = () => {
      const w = container.clientWidth;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener('resize', handleResize);

    return () => {
      cancelAnimationFrame(animId);
      window.removeEventListener('resize', handleResize);
      controls.dispose();
      renderer.dispose();
      if (container.contains(renderer.domElement)) {
        container.removeChild(renderer.domElement);
      }
    };
  }, [plyUrl, height]);

  return (
    <div style={{ position: 'relative', borderRadius: '12px', overflow: 'hidden' }}>
      <div ref={mountRef} style={{ width: '100%', height: `${height}px`, background: '#1a1a2e' }} />
      {loading && (
        <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', color: '#fff', textAlign: 'center' }}>
          <div style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>⏳</div>
          Loading 3D point cloud...
        </div>
      )}
      {error && (
        <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', color: '#f87171', textAlign: 'center' }}>
          {error}
        </div>
      )}
      {!loading && !error && (
        <div style={{ position: 'absolute', bottom: '10px', left: '10px', color: 'rgba(255,255,255,0.7)', fontSize: '0.8rem', background: 'rgba(0,0,0,0.5)', padding: '4px 8px', borderRadius: '6px' }}>
          {pointCount.toLocaleString()} points{faceCount > 0 ? ` · ${faceCount.toLocaleString()} faces` : ''}
          {' · '}{renderedAsMesh ? 'points + mesh' : 'points only (no mesh data received)'}
          {' · drag to rotate · scroll to zoom'}
        </div>
      )}
    </div>
  );
}

/**
 * Parse ASCII PLY format into positions, colors, and (if present) a
 * triangle index list for the face element.
 */
function parsePLY(text) {
  const lines = text.split('\n');
  let vertexCount = 0;
  let faceCount = 0;
  let headerEnd = 0;
  let hasColor = false;
  const propNames = [];

  // Track which "element" block each subsequent "property" line belongs to,
  // since face elements have their own property line (vertex_indices).
  let currentElement = null;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    if (line.startsWith('element vertex')) {
      vertexCount = parseInt(line.split(/\s+/)[2]);
      currentElement = 'vertex';
    } else if (line.startsWith('element face')) {
      faceCount = parseInt(line.split(/\s+/)[2]);
      currentElement = 'face';
    } else if (line.startsWith('property')) {
      if (currentElement === 'vertex') {
        const parts = line.split(/\s+/);
        propNames.push(parts[parts.length - 1]);
        if (parts[parts.length - 1] === 'red') hasColor = true;
      }
      // face property (vertex_indices) doesn't need tracking by name —
      // it's always "N i0 i1 i2 ..." per line in ASCII PLY.
    } else if (line === 'end_header') {
      headerEnd = i + 1;
      break;
    }
  }

  const xIdx = propNames.indexOf('x');
  const yIdx = propNames.indexOf('y');
  const zIdx = propNames.indexOf('z');
  const rIdx = propNames.indexOf('red');
  const gIdx = propNames.indexOf('green');
  const bIdx = propNames.indexOf('blue');

  const positions = [];
  const colors = [];
  const faces = [];
  let parsed = 0;
  let lineIdx = headerEnd;

  // Vertex block
  for (; lineIdx < lines.length && parsed < vertexCount; lineIdx++) {
    const line = lines[lineIdx].trim();
    if (!line) continue;
    const vals = line.split(/\s+/);

    const x = parseFloat(vals[xIdx]);
    const y = parseFloat(vals[yIdx]);
    const z = parseFloat(vals[zIdx]);

    if (isNaN(x) || isNaN(y) || isNaN(z)) continue;

    positions.push(x, y, z);

    if (hasColor && rIdx >= 0) {
      colors.push(
        parseInt(vals[rIdx]) / 255,
        parseInt(vals[gIdx]) / 255,
        parseInt(vals[bIdx]) / 255
      );
    }

    parsed++;
  }

  // Face block (if present): "3 i0 i1 i2"
  let facesParsed = 0;
  for (; lineIdx < lines.length && facesParsed < faceCount; lineIdx++) {
    const line = lines[lineIdx].trim();
    if (!line) continue;
    const vals = line.split(/\s+/).map(Number);
    const n = vals[0];
    if (n === 3 && vals.length >= 4) {
      faces.push(vals[1], vals[2], vals[3]);
    }
    facesParsed++;
  }

  return { positions, colors, count: parsed, faces };
}
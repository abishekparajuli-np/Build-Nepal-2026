import React, { useRef, useEffect, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

/**
 * Inline Three.js point cloud viewer.
 * Loads a PLY file from a URL and renders it with orbit controls.
 */
export default function PointCloudViewer({ plyUrl, height = 500 }) {
  const mountRef = useRef(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [pointCount, setPointCount] = useState(0);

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
    controls.autoRotate = true;
    controls.autoRotateSpeed = 1.5;

    // Axes helper
    const axes = new THREE.AxesHelper(1);
    scene.add(axes);

    // Load PLY manually (avoid PLYLoader dependency issues)
    fetch(plyUrl)
      .then(res => {
        if (!res.ok) throw new Error('Point cloud not available');
        return res.text();
      })
      .then(text => {
        const { positions, colors, count } = parsePLY(text);
        setPointCount(count);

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
        geometry.computeBoundingBox();

        const material = new THREE.PointsMaterial({
          size: 0.02,
          vertexColors: colors.length > 0,
          sizeAttenuation: true,
        });

        const pointCloud = new THREE.Points(geometry, material);

        // Center the point cloud
        const box = geometry.boundingBox;
        const center = new THREE.Vector3();
        box.getCenter(center);
        pointCloud.position.sub(center);

        // Scale to fit view
        const size = new THREE.Vector3();
        box.getSize(size);
        const maxDim = Math.max(size.x, size.y, size.z);
        if (maxDim > 0) {
          const scale = 3.0 / maxDim;
          pointCloud.scale.set(scale, scale, scale);
        }

        scene.add(pointCloud);
        camera.position.set(0, 1, 4);
        controls.target.set(0, 0, 0);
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
          {pointCount.toLocaleString()} points · drag to rotate · scroll to zoom
        </div>
      )}
    </div>
  );
}

/**
 * Parse ASCII PLY format into positions and colors arrays.
 */
function parsePLY(text) {
  const lines = text.split('\n');
  let vertexCount = 0;
  let headerEnd = 0;
  let hasColor = false;
  const propNames = [];

  // Parse header
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    if (line.startsWith('element vertex')) {
      vertexCount = parseInt(line.split(/\s+/)[2]);
    }
    if (line.startsWith('property')) {
      const parts = line.split(/\s+/);
      propNames.push(parts[parts.length - 1]);
      if (parts[parts.length - 1] === 'red') hasColor = true;
    }
    if (line === 'end_header') {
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
  let parsed = 0;

  for (let i = headerEnd; i < lines.length && parsed < vertexCount; i++) {
    const line = lines[i].trim();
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

  return { positions, colors, count: parsed };
}

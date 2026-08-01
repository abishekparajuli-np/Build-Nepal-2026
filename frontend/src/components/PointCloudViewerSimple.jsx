import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls';

export default function PointCloudViewerSimple({ fieldId, vari = false }) {
  const containerRef = useRef(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [pointCount, setPointCount] = useState(0);
  const [bounds, setBounds] = useState(null);
  const [hoveredPoint, setHoveredPoint] = useState(null);
  const [stats, setStats] = useState(null);
  const cleanupRef = useRef(null);

  useEffect(() => {
    let mounted = true;
    
    async function initViewer() {
      if (!fieldId || !containerRef.current) {
        console.error('Missing fieldId or container ref');
        return;
      }

      const container = containerRef.current;
      console.log('🚀 Starting 3D viewer initialization...');
      console.log('Field ID:', fieldId);
      console.log('VARI mode:', vari);
      console.log('Container dimensions:', container.clientWidth, 'x', container.clientHeight);

      try {
        // Setup Three.js scene
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x0a0a0a);
        
        const width = container.clientWidth;
        const height = container.clientHeight || 600;
        
        const camera = new THREE.PerspectiveCamera(60, width / height, 0.1, 1000);
        const renderer = new THREE.WebGLRenderer({ antialias: true });
        renderer.setSize(width, height);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        container.appendChild(renderer.domElement);
        
        const controls = new OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true;
        controls.dampingFactor = 0.05;
        
        // Lighting
        scene.add(new THREE.AmbientLight(0xffffff, 0.6));
        const dirLight = new THREE.DirectionalLight(0xffffff, 0.4);
        dirLight.position.set(10, 10, 10);
        scene.add(dirLight);
        
        // Grid
        const grid = new THREE.GridHelper(10, 20, 0x333333, 0x1a1a1a);
        scene.add(grid);
        
        // Axes
        const axes = new THREE.AxesHelper(3);
        scene.add(axes);

        // Fetch and parse PLY
        const endpoint = vari 
          ? `/api/video/${fieldId}/pointcloud-vari`
          : `/api/field/${fieldId}/pointcloud`;
        
        const url = `http://localhost:5001${endpoint}`;
        console.log('📡 Fetching from:', url);
        
        const response = await fetch(url);
        console.log('📡 Response status:', response.status, response.statusText);
        
        if (!response.ok) {
          throw new Error(`Failed to fetch: ${response.status} ${response.statusText}`);
        }
        
        const plyText = await response.text();
        console.log('📄 PLY file loaded, size:', plyText.length, 'bytes');
        
        // Parse PLY
        const points = parsePLY(plyText);
        console.log('✅ Parsed', points.length, 'points');
        
        if (points.length === 0) {
          throw new Error('No points found in PLY file');
        }

        // Create point cloud
        const geometry = new THREE.BufferGeometry();
        const positions = [];
        const colors = [];
        
        let minX = Infinity, maxX = -Infinity;
        let minY = Infinity, maxY = -Infinity;
        let minZ = Infinity, maxZ = -Infinity;
        
        points.forEach(p => {
          positions.push(p.x, p.y, p.z);
          colors.push(p.r / 255, p.g / 255, p.b / 255);
          
          minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x);
          minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y);
          minZ = Math.min(minZ, p.z); maxZ = Math.max(maxZ, p.z);
        });
        
        geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
        geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
        
        const cloudSize = Math.max(maxX - minX, maxY - minY, maxZ - minZ);
        const pointSize = Math.max(0.02, cloudSize / 80);
        console.log('🎨 Point size:', pointSize.toFixed(4));
        
        const material = new THREE.PointsMaterial({
          size: pointSize,
          vertexColors: true,
          sizeAttenuation: true
        });
        
        const pointCloud = new THREE.Points(geometry, material);
        scene.add(pointCloud);
        console.log('✅ Point cloud added to scene');
        
        // Calculate statistics AFTER cloudSize is defined
        const avgR = colors.reduce((sum, val, i) => i % 3 === 0 ? sum + val : sum, 0) / points.length;
        const avgG = colors.reduce((sum, val, i) => i % 3 === 1 ? sum + val : sum, 0) / points.length;
        const avgB = colors.reduce((sum, val, i) => i % 3 === 2 ? sum + val : sum, 0) / points.length;
        
        const pointStats = {
          healthyPoints: points.filter(p => p.g > p.r && p.g > p.b).length,
          stressedPoints: points.filter(p => p.r > p.g && p.r > 100).length,
          averageColor: { r: avgR * 255, g: avgG * 255, b: avgB * 255 }
        };
        
        setBounds({ minX, maxX, minY, maxY, minZ, maxZ, cloudSize });
        setStats(pointStats);
        
        // Position camera
        const centerX = (minX + maxX) / 2;
        const centerY = (minY + maxY) / 2;
        const centerZ = (minZ + maxZ) / 2;
        const distance = cloudSize * 2.5;
        
        camera.position.set(centerX + distance, centerY + distance * 0.5, centerZ + distance);
        camera.lookAt(centerX, centerY, centerZ);
        controls.target.set(centerX, centerY, centerZ);
        controls.update();
        
        console.log('📷 Camera positioned at distance:', distance.toFixed(2));
        
        // Animation loop
        let animationId;
        function animate() {
          animationId = requestAnimationFrame(animate);
          controls.update();
          renderer.render(scene, camera);
        }
        animate();
        console.log('🎬 Animation started');
        
        // Resize handler
        function onResize() {
          const w = container.clientWidth;
          const h = container.clientHeight || 600;
          camera.aspect = w / h;
          camera.updateProjectionMatrix();
          renderer.setSize(w, h);
        }
        window.addEventListener('resize', onResize);
        
        // Cleanup function
        cleanupRef.current = () => {
          console.log('🧹 Cleaning up...');
          window.removeEventListener('resize', onResize);
          cancelAnimationFrame(animationId);
          geometry.dispose();
          material.dispose();
          renderer.dispose();
          controls.dispose();
          if (container.contains(renderer.domElement)) {
            container.removeChild(renderer.domElement);
          }
        };
        
        if (mounted) {
          setPointCount(points.length);
          setLoading(false);
          console.log('✅ Viewer ready!');
        }
        
      } catch (err) {
        console.error('❌ Error:', err);
        if (mounted) {
          setError(err.message);
          setLoading(false);
        }
      }
    }
    
    initViewer();
    
    return () => {
      mounted = false;
      if (cleanupRef.current) {
        cleanupRef.current();
      }
    };
  }, [fieldId, vari]);

  function parsePLY(text) {
    console.log('🔍 Parsing PLY...');
    const lines = text.split('\n');
    let vertexCount = 0;
    let headerEnd = 0;
    let faceCount = 0;
    
    // Parse header
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      
      if (line.startsWith('element vertex')) {
        vertexCount = parseInt(line.split(/\s+/)[2]);
      } else if (line.startsWith('element face')) {
        faceCount = parseInt(line.split(/\s+/)[2]);
      } else if (line === 'end_header') {
        headerEnd = i + 1;
        break;
      }
    }
    
    console.log('📋 Header info:', { vertexCount, faceCount, headerEnd });
    
    const points = [];
    
    // Parse vertices (skip faces)
    for (let i = headerEnd; i < headerEnd + vertexCount && i < lines.length; i++) {
      const line = lines[i].trim();
      if (!line) continue;
      
      const parts = line.split(/\s+/);
      if (parts.length >= 6) {
        const x = parseFloat(parts[0]);
        const y = parseFloat(parts[1]);
        const z = parseFloat(parts[2]);
        const r = parseInt(parts[3]);
        const g = parseInt(parts[4]);
        const b = parseInt(parts[5]);
        
        if (!isNaN(x) && !isNaN(y) && !isNaN(z)) {
          points.push({ x, y, z, r, g, b });
        }
      }
    }
    
    console.log('✅ Parsed points:', points.length);
    if (points.length > 0) {
      console.log('First point:', points[0]);
      console.log('Last point:', points[points.length - 1]);
    }
    
    return points;
  }

  return (
    <div style={{
      position: 'relative',
      width: '100%',
      height: '600px',
      borderRadius: '12px',
      overflow: 'hidden',
      background: '#0a0a0a',
      border: '2px solid rgba(255,255,255,0.1)'
    }}>
      <div ref={containerRef} style={{ width: '100%', height: '100%' }} />
      
      {loading && (
        <div style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          background: 'rgba(0,0,0,0.8)',
          color: 'white',
          fontSize: '1.2rem'
        }}>
          <div style={{ fontSize: '4rem', marginBottom: '1rem', animation: 'spin 2s linear infinite' }}>
            🌍
          </div>
          <div>Loading 3D Point Cloud...</div>
          <div style={{ fontSize: '0.85rem', opacity: 0.7, marginTop: '0.5rem' }}>
            Check browser console (F12) for progress
          </div>
        </div>
      )}
      
      {error && (
        <div style={{
          position: 'absolute',
          top: '50%',
          left: '50%',
          transform: 'translate(-50%, -50%)',
          background: 'rgba(255, 50, 50, 0.95)',
          color: 'white',
          padding: '2rem',
          borderRadius: '12px',
          maxWidth: '80%',
          textAlign: 'center'
        }}>
          <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>⚠️</div>
          <div style={{ fontWeight: 'bold', marginBottom: '0.5rem', fontSize: '1.2rem' }}>
            Failed to Load
          </div>
          <div style={{ fontSize: '0.95rem', opacity: 0.9 }}>{error}</div>
          <div style={{ fontSize: '0.8rem', marginTop: '1rem', opacity: 0.7 }}>
            Open browser console (F12) for details
          </div>
        </div>
      )}
      
      {!loading && !error && (
        <>
          {/* Main Stats Badge */}
          <div style={{
            position: 'absolute',
            top: '15px',
            left: '15px',
            background: 'rgba(0, 0, 0, 0.85)',
            color: 'white',
            padding: '0.75rem 1.25rem',
            borderRadius: '8px',
            fontSize: '0.95rem',
            fontWeight: '600',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255,255,255,0.1)'
          }}>
            {pointCount.toLocaleString()} points
          </div>
          
          {/* Mode Badge */}
          <div style={{
            position: 'absolute',
            top: '15px',
            right: '15px',
            background: vari ? 'rgba(76, 175, 80, 0.9)' : 'rgba(33, 150, 243, 0.9)',
            color: 'white',
            padding: '0.5rem 1rem',
            borderRadius: '8px',
            fontSize: '0.85rem',
            fontWeight: '600',
            backdropFilter: 'blur(10px)'
          }}>
            {vari ? 'VARI Mode' : 'RGB Mode'}
          </div>
          
          {/* Data Analysis Panel */}
          <div style={{
            position: 'absolute',
            top: '70px',
            left: '15px',
            background: 'rgba(0, 0, 0, 0.85)',
            color: 'white',
            padding: '1rem',
            borderRadius: '8px',
            fontSize: '0.85rem',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255,255,255,0.1)',
            maxWidth: '280px'
          }}>
            <div style={{ fontWeight: 'bold', marginBottom: '0.75rem', fontSize: '0.9rem', borderBottom: '1px solid rgba(255,255,255,0.2)', paddingBottom: '0.5rem' }}>
              Point Cloud Analysis
            </div>
            
            {bounds && (
              <>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                  <span style={{ opacity: 0.8 }}>Dimensions:</span>
                  <span style={{ fontWeight: 'bold' }}>{bounds.cloudSize.toFixed(2)}m</span>
                </div>
                
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                  <span style={{ opacity: 0.8 }}>X Range:</span>
                  <span style={{ fontFamily: 'monospace', fontSize: '0.8rem' }}>
                    {bounds.minX.toFixed(1)} to {bounds.maxX.toFixed(1)}
                  </span>
                </div>
                
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                  <span style={{ opacity: 0.8 }}>Y Range:</span>
                  <span style={{ fontFamily: 'monospace', fontSize: '0.8rem' }}>
                    {bounds.minY.toFixed(1)} to {bounds.maxY.toFixed(1)}
                  </span>
                </div>
                
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
                  <span style={{ opacity: 0.8 }}>Z Range:</span>
                  <span style={{ fontFamily: 'monospace', fontSize: '0.8rem' }}>
                    {bounds.minZ.toFixed(1)} to {bounds.maxZ.toFixed(1)}
                  </span>
                </div>
              </>
            )}
            
            {stats && vari && (
              <>
                <div style={{ borderTop: '1px solid rgba(255,255,255,0.2)', paddingTop: '0.75rem', marginTop: '0.5rem' }}>
                  <div style={{ fontWeight: 'bold', marginBottom: '0.5rem', fontSize: '0.85rem' }}>
                    Vegetation Health
                  </div>
                  
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.4rem' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                      <span style={{ width: '8px', height: '8px', background: '#4caf50', borderRadius: '50%', display: 'inline-block' }} />
                      Healthy
                    </span>
                    <span style={{ fontWeight: 'bold', color: '#4caf50' }}>
                      {stats.healthyPoints} ({((stats.healthyPoints/pointCount)*100).toFixed(1)}%)
                    </span>
                  </div>
                  
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.4rem' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                      <span style={{ width: '8px', height: '8px', background: '#f44336', borderRadius: '50%', display: 'inline-block' }} />
                      Stressed
                    </span>
                    <span style={{ fontWeight: 'bold', color: '#f44336' }}>
                      {stats.stressedPoints} ({((stats.stressedPoints/pointCount)*100).toFixed(1)}%)
                    </span>
                  </div>
                </div>
              </>
            )}
            
            {stats && !vari && (
              <>
                <div style={{ borderTop: '1px solid rgba(255,255,255,0.2)', paddingTop: '0.75rem', marginTop: '0.5rem' }}>
                  <div style={{ fontWeight: 'bold', marginBottom: '0.5rem', fontSize: '0.85rem' }}>
                    Color Analysis
                  </div>
                  <div style={{ fontSize: '0.8rem', opacity: 0.9 }}>
                    Avg RGB: ({Math.round(stats.averageColor.r)}, {Math.round(stats.averageColor.g)}, {Math.round(stats.averageColor.b)})
                  </div>
                </div>
              </>
            )}
          </div>
          
          {/* Color Legend */}
          {vari && (
            <div style={{
              position: 'absolute',
              bottom: '70px',
              right: '15px',
              background: 'rgba(0, 0, 0, 0.85)',
              color: 'white',
              padding: '0.75rem 1rem',
              borderRadius: '8px',
              fontSize: '0.8rem',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(255,255,255,0.1)'
            }}>
              <div style={{ fontWeight: 'bold', marginBottom: '0.5rem' }}>VARI Health Scale</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ width: '24px', height: '12px', background: 'linear-gradient(90deg, #d32f2f, #f44336)', borderRadius: '2px' }} />
                  <span>Stressed (VARI &lt; 0.2)</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ width: '24px', height: '12px', background: 'linear-gradient(90deg, #fbc02d, #ffeb3b)', borderRadius: '2px' }} />
                  <span>Moderate (0.2-0.3)</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ width: '24px', height: '12px', background: 'linear-gradient(90deg, #66bb6a, #4caf50)', borderRadius: '2px' }} />
                  <span>Healthy (VARI &gt; 0.3)</span>
                </div>
              </div>
            </div>
          )}
          
          {/* Controls Help */}
          <div style={{
            position: 'absolute',
            bottom: '15px',
            left: '50%',
            transform: 'translateX(-50%)',
            background: 'rgba(0, 0, 0, 0.85)',
            color: 'white',
            padding: '0.6rem 1.5rem',
            borderRadius: '20px',
            fontSize: '0.8rem',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255,255,255,0.1)',
            display: 'flex',
            gap: '1.5rem',
            flexWrap: 'wrap',
            justifyContent: 'center'
          }}>
            <span>Drag to rotate</span>
            <span>•</span>
            <span>Scroll to zoom</span>
            <span>•</span>
            <span>Right-click to pan</span>
          </div>
        </>
      )}
      
      <style>{`
        @keyframes spin {
          from { transform: rotateY(0deg); }
          to { transform: rotateY(360deg); }
        }
      `}</style>
    </div>
  );
}

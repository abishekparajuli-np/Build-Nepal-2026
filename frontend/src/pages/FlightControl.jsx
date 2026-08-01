import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Mascot from '../components/Mascot';
import { motion } from 'framer-motion';

export default function FlightControl() {
  const [isDragging, setIsDragging] = useState(false);
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const navigate = useNavigate();

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') setIsDragging(true);
    else if (e.type === 'dragleave') setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setFiles([...e.dataTransfer.files]);
    }
  };

  const simulateUpload = () => {
    setUploading(true);
    let p = 0;
    const interval = setInterval(() => {
      p += 10;
      setProgress(p);
      if (p >= 100) {
        clearInterval(interval);
        setTimeout(() => navigate('/dashboard/demo-field-123'), 500);
      }
    }, 300);
  };

  return (
    <div style={{ padding: '2rem', maxWidth: '1000px', margin: '0 auto' }}>
      <h1 style={{ color: 'var(--color-forest)', marginBottom: '2rem', textAlign: 'center' }}>Flight Control & Upload</h1>
      
      <div style={{ display: 'flex', gap: '2rem', flexWrap: 'wrap' }}>
        <div style={{ flex: '1 1 400px' }}>
          <div 
            className="glass-panel"
            style={{
              padding: '3rem', textAlign: 'center', 
              border: isDragging ? '2px dashed var(--color-meadow)' : '2px dashed var(--color-forest)',
              backgroundColor: isDragging ? 'rgba(82, 183, 136, 0.1)' : 'var(--glass-bg)',
              transition: 'all 0.3s ease', cursor: 'pointer'
            }}
            onDragEnter={handleDrag} onDragLeave={handleDrag} onDragOver={handleDrag} onDrop={handleDrop}
            onClick={() => document.getElementById('file-upload').click()}
          >
            <input type="file" id="file-upload" hidden multiple accept=".jpg,.png,.tiff,.mp4" onChange={(e) => setFiles([...e.target.files])} />
            <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>📁</div>
            <h3>Drag & Drop files here</h3>
            <p>Support JPG, PNG, TIFF, MP4</p>
          </div>

          {files.length > 0 && (
            <div style={{ marginTop: '2rem' }}>
              <h4>Selected Files:</h4>
              <ul style={{ listStyle: 'none', padding: 0 }}>
                {files.map((f, i) => <li key={i} style={{ background: 'var(--glass-bg)', padding: '0.5rem', margin: '0.5rem 0', borderRadius: '8px' }}>{f.name}</li>)}
              </ul>
              
              {!uploading ? (
                <button className="btn btn-primary" style={{ width: '100%', marginTop: '1rem' }} onClick={simulateUpload}>
                  Process Images
                </button>
              ) : (
                <div style={{ marginTop: '1rem' }}>
                  <div style={{ width: '100%', height: '10px', background: '#ddd', borderRadius: '5px', overflow: 'hidden' }}>
                    <motion.div 
                      style={{ height: '100%', background: 'var(--color-meadow)' }}
                      initial={{ width: 0 }}
                      animate={{ width: `${progress}%` }}
                    />
                  </div>
                  <p style={{ textAlign: 'center', marginTop: '0.5rem' }}>Processing... {progress}%</p>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="glass-panel" style={{ flex: '1 1 300px', padding: '2rem', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
          <h3 style={{ marginBottom: '1rem' }}>Live Tello Capture</h3>
          <Mascot state={uploading ? 'loading' : 'idle'} />
          <p style={{ textAlign: 'center', margin: '1rem 0' }}>Connect directly to a Tello drone for live flight control and image capture.</p>
          <button className="btn btn-secondary" style={{ width: '100%' }}>Launch Drone</button>
        </div>
      </div>
    </div>
  );
}

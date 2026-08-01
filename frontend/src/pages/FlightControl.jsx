import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import Mascot from '../components/Mascot';
import { motion } from 'framer-motion';
import { uploadVideo, triggerVideoProcessing, getStatus } from '../utils/api';

const STAGES = {
  init: { label: 'Initializing', pct: 5 },
  frame_extraction: { label: 'Extracting Frames', pct: 20 },
  reconstruction: { label: '3D Reconstruction', pct: 50 },
  vari_analysis: { label: 'VARI Analysis', pct: 75 },
  vari_projection: { label: 'Colorizing Point Cloud', pct: 90 },
  done: { label: 'Complete!', pct: 100 },
};

export default function FlightControl() {
  const [isDragging, setIsDragging] = useState(false);
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [stage, setStage] = useState('');
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');
  const [mode, setMode] = useState('both');
  const pollRef = useRef(null);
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
      setError('');
    }
  };

  const pollJob = (jobId, sessionId) => {
    pollRef.current = setInterval(async () => {
      try {
        const { data } = await getStatus(jobId);
        const stageInfo = STAGES[data.stage] || { label: data.stage, pct: 10 };
        setStage(stageInfo.label);
        setProgress(stageInfo.pct);

        if (data.status === 'complete') {
          clearInterval(pollRef.current);
          setProgress(100);
          setStage('Complete!');
          localStorage.setItem('farmwatch_session', sessionId);
          setTimeout(() => navigate(`/dashboard/${sessionId}`), 800);
        } else if (data.status === 'failed') {
          clearInterval(pollRef.current);
          setError(data.error || 'Pipeline failed');
          setUploading(false);
        }
      } catch {
        // Keep polling on transient errors
      }
    }, 2000);
  };

  const handleUploadAndProcess = async () => {
    if (files.length === 0) return;
    setUploading(true);
    setError('');
    setProgress(5);
    setStage('Uploading video...');

    try {
      // Step 1: Upload
      const file = files[0];
      const { data: uploadData } = await uploadVideo(file);
      const sessionId = uploadData.session_id;

      setProgress(10);
      setStage('Starting pipeline...');

      // Step 2: Trigger processing
      const { data: procData } = await triggerVideoProcessing(sessionId, mode);
      const jobId = procData.job_id;

      // Step 3: Poll for status
      pollJob(jobId, sessionId);
    } catch (err) {
      setError(err.response?.data?.error || err.message || 'Upload failed');
      setUploading(false);
    }
  };

  const isVideo = (f) => /\.(mp4|avi|mov|mkv|webm|m4v)$/i.test(f.name);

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
            <input type="file" id="file-upload" hidden accept=".jpg,.png,.tiff,.mp4,.avi,.mov,.mkv" onChange={(e) => { setFiles([...e.target.files]); setError(''); }} />
            <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>📁</div>
            <h3>Drag & Drop files here</h3>
            <p>Support JPG, PNG, TIFF, MP4, AVI, MOV</p>
          </div>

          {/* Pipeline mode selector */}
          <div className="glass-panel" style={{ padding: '1rem', marginTop: '1rem' }}>
            <label style={{ fontWeight: 'bold', marginBottom: '0.5rem', display: 'block' }}>Pipeline Mode</label>
            <select 
              value={mode} onChange={(e) => setMode(e.target.value)}
              style={{ width: '100%', padding: '0.5rem', borderRadius: '8px', border: '1px solid var(--color-forest)', background: 'var(--glass-bg)', color: 'inherit' }}
            >
              <option value="both">Full Pipeline (3D + VARI)</option>
              <option value="2d">VARI Analysis Only (faster)</option>
              <option value="3d">3D Reconstruction Only</option>
            </select>
          </div>

          {files.length > 0 && (
            <div style={{ marginTop: '1rem' }}>
              <h4>Selected Files:</h4>
              <ul style={{ listStyle: 'none', padding: 0 }}>
                {files.map((f, i) => (
                  <li key={i} style={{ background: 'var(--glass-bg)', padding: '0.5rem 1rem', margin: '0.5rem 0', borderRadius: '8px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span>{isVideo(f) ? '🎬' : '🖼️'} {f.name}</span>
                    <span style={{ color: '#888', fontSize: '0.85rem' }}>{(f.size / 1024 / 1024).toFixed(1)} MB</span>
                  </li>
                ))}
              </ul>
              
              {!uploading ? (
                <button className="btn btn-primary" style={{ width: '100%', marginTop: '1rem' }} onClick={handleUploadAndProcess}>
                  🚀 Upload & Process
                </button>
              ) : (
                <div style={{ marginTop: '1rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                    <span style={{ fontWeight: 'bold' }}>{stage}</span>
                    <span>{progress}%</span>
                  </div>
                  <div style={{ width: '100%', height: '10px', background: '#ddd', borderRadius: '5px', overflow: 'hidden' }}>
                    <motion.div 
                      style={{ height: '100%', background: 'linear-gradient(90deg, var(--color-forest), var(--color-meadow))' }}
                      initial={{ width: 0 }}
                      animate={{ width: `${progress}%` }}
                      transition={{ duration: 0.5 }}
                    />
                  </div>
                </div>
              )}

              {error && (
                <div style={{ marginTop: '1rem', padding: '1rem', background: 'rgba(183,105,53,0.15)', borderLeft: '4px solid var(--color-terracotta)', borderRadius: '8px', color: 'var(--color-terracotta)' }}>
                  ❌ {error}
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

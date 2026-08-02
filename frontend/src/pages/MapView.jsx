import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import api from '../utils/api';

export default function MapView() {
  const { fieldId } = useParams();
  const [heatmaps, setHeatmaps] = useState([]);
  const [originalFrames, setOriginalFrames] = useState([]);
  const [selectedIdx, setSelectedIdx] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showComparison, setShowComparison] = useState(true);

  useEffect(() => {
    const fetchHeatmaps = async () => {
      try {
        const { data } = await api.get(`/video/${fieldId}/heatmaps`);
        setHeatmaps(data.heatmaps || []);
      } catch {
        setHeatmaps([]);
      }
      setLoading(false);
    };
    
    const fetchOriginalFrames = async () => {
      try {
        const { data } = await api.get(`/video/${fieldId}/frames`);
        setOriginalFrames(data.frames || []);
      } catch {
        setOriginalFrames([]);
      }
    };
    
    fetchHeatmaps();
    fetchOriginalFrames();
  }, [fieldId]);

  // Keyboard navigation for arrow keys
  useEffect(() => {
    if (selectedIdx === null || heatmaps.length === 0) return;

    const handleKeyPress = (e) => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
        // Next image
        e.preventDefault();
        setSelectedIdx((selectedIdx + 1) % heatmaps.length);
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
        // Previous image
        e.preventDefault();
        setSelectedIdx((selectedIdx - 1 + heatmaps.length) % heatmaps.length);
      } else if (e.key === 'Escape') {
        // Close modal
        setSelectedIdx(null);
      }
    };

    window.addEventListener('keydown', handleKeyPress);
    return () => window.removeEventListener('keydown', handleKeyPress);
  }, [selectedIdx, heatmaps]);

  const heatmapUrl = (filename) => `/api/video/${fieldId}/heatmap/${filename}`;
  const originalFrameUrl = (filename) => `/api/video/${fieldId}/frame/${filename}`;

  if (loading) {
    return (
      <div style={{ padding: '4rem', textAlign: 'center' }}>
        <div style={{ fontSize: '3rem' }}>⏳</div>
        <h2>Loading heatmaps...</h2>
      </div>
    );
  }

  return (
    <div style={{ padding: '2rem', maxWidth: '1400px', margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '1rem' }}>
        <h1 style={{ color: 'var(--color-forest)' }}>🌿 VARI Heatmap Gallery</h1>
        <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
          <span style={{ color: '#888' }}>{heatmaps.length} frames analyzed</span>
          <button 
            className="btn btn-secondary"
            onClick={() => setShowComparison(!showComparison)}
            style={{ padding: '0.5rem 1rem', fontSize: '0.9rem' }}
          >
            {showComparison ? '📊 Hide Original' : '🖼️ Show Original'}
          </button>
        </div>
      </div>

      {/* Legend */}
      <div className="glass-panel" style={{ padding: '1rem', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
        <strong>VARI Legend:</strong>
        <div style={{ height: '20px', width: '200px', background: 'linear-gradient(to right, #d73027, #fee08b, #1a9850)', borderRadius: '4px' }} />
        <div style={{ display: 'flex', gap: '2rem', fontSize: '0.85rem' }}>
          <span>🔴 Stressed / Bare soil</span>
          <span>🟡 Moderate</span>
          <span>🟢 Healthy vegetation</span>
        </div>
      </div>

      {heatmaps.length === 0 ? (
        <div className="glass-panel" style={{ padding: '3rem', textAlign: 'center' }}>
          <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>📷</div>
          <h3>No heatmaps available</h3>
          <p style={{ color: '#888' }}>Upload and process a drone video from the Upload page to see VARI heatmaps here.</p>
        </div>
      ) : (
        <>
          {/* Full-size selected heatmap with comparison */}
          {selectedIdx !== null && (
            <div className="glass-panel" style={{ padding: '1rem', marginBottom: '1.5rem', position: 'relative' }}>
              <button 
                onClick={() => setSelectedIdx(null)}
                style={{ position: 'absolute', top: '1rem', right: '1rem', background: 'rgba(0,0,0,0.5)', color: '#fff', border: 'none', borderRadius: '50%', width: '32px', height: '32px', cursor: 'pointer', fontSize: '1.1rem', zIndex: 10 }}
              >✕</button>
              
              {/* Previous Button */}
              <button
                onClick={() => setSelectedIdx((selectedIdx - 1 + heatmaps.length) % heatmaps.length)}
                style={{
                  position: 'absolute',
                  left: '1rem',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  background: 'rgba(255,255,255,0.9)',
                  border: 'none',
                  width: '50px',
                  height: '50px',
                  borderRadius: '50%',
                  fontSize: '1.5rem',
                  cursor: 'pointer',
                  boxShadow: '0 4px 12px rgba(0,0,0,0.3)',
                  zIndex: 10
                }}
              >
                ←
              </button>

              {/* Next Button */}
              <button
                onClick={() => setSelectedIdx((selectedIdx + 1) % heatmaps.length)}
                style={{
                  position: 'absolute',
                  right: '1rem',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  background: 'rgba(255,255,255,0.9)',
                  border: 'none',
                  width: '50px',
                  height: '50px',
                  borderRadius: '50%',
                  fontSize: '1.5rem',
                  cursor: 'pointer',
                  boxShadow: '0 4px 12px rgba(0,0,0,0.3)',
                  zIndex: 10
                }}
              >
                →
              </button>

              <h3 style={{ marginBottom: '0.5rem' }}>
                Frame {selectedIdx + 1} of {heatmaps.length}
                <span style={{ fontSize: '0.7rem', fontWeight: 'normal', marginLeft: '1rem', color: '#666' }}>
                  Use ← → arrow keys to navigate
                </span>
              </h3>
              
              {showComparison && originalFrames[selectedIdx] ? (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '1rem' }}>
                  <div>
                    <div style={{ 
                      background: 'rgba(0,0,0,0.7)', 
                      color: 'white', 
                      padding: '0.5rem', 
                      textAlign: 'center', 
                      fontWeight: 'bold',
                      borderRadius: '4px 4px 0 0'
                    }}>
                      ORIGINAL
                    </div>
                    <img 
                      src={originalFrameUrl(originalFrames[selectedIdx])} 
                      alt={`Original Frame ${selectedIdx}`}
                      style={{ width: '100%', borderRadius: '0 0 8px 8px', border: '3px solid #666' }}
                    />
                  </div>
                  <div>
                    <div style={{ 
                      background: 'var(--color-forest)', 
                      color: 'white', 
                      padding: '0.5rem', 
                      textAlign: 'center', 
                      fontWeight: 'bold',
                      borderRadius: '4px 4px 0 0'
                    }}>
                      ANALYZED (VARI)
                    </div>
                    <img 
                      src={heatmapUrl(heatmaps[selectedIdx])} 
                      alt={`VARI Heatmap ${selectedIdx}`}
                      style={{ width: '100%', borderRadius: '0 0 8px 8px', border: '3px solid var(--color-forest)' }}
                    />
                  </div>
                </div>
              ) : (
                <img 
                  src={heatmapUrl(heatmaps[selectedIdx])} 
                  alt={`Frame ${selectedIdx}`}
                  style={{ width: '100%', borderRadius: '8px', marginTop: '1rem' }}
                />
              )}
            </div>
          )}

          {/* Thumbnail grid */}
          <div style={{ display: 'grid', gridTemplateColumns: showComparison ? 'repeat(auto-fill, minmax(450px, 1fr))' : 'repeat(auto-fill, minmax(250px, 1fr))', gap: '1rem' }}>
            {heatmaps.map((filename, idx) => (
              <div 
                key={idx}
                className="glass-panel"
                onClick={() => setSelectedIdx(idx)}
                style={{ 
                  padding: '0.5rem', cursor: 'pointer', 
                  transition: 'all 0.2s',
                  border: selectedIdx === idx ? '2px solid var(--color-meadow)' : '2px solid transparent',
                  transform: selectedIdx === idx ? 'scale(1.02)' : 'scale(1)',
                }}
              >
                {showComparison && originalFrames[idx] ? (
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
                    <div>
                      <div style={{ 
                        background: 'rgba(0,0,0,0.6)', 
                        color: 'white', 
                        padding: '0.25rem', 
                        textAlign: 'center', 
                        fontSize: '0.7rem',
                        fontWeight: 'bold'
                      }}>
                        ORIGINAL
                      </div>
                      <img 
                        src={originalFrameUrl(originalFrames[idx])} 
                        alt={`Original ${idx}`}
                        style={{ width: '100%', borderRadius: '6px', display: 'block', border: '2px solid #666' }}
                        loading="lazy"
                      />
                    </div>
                    <div>
                      <div style={{ 
                        background: 'var(--color-forest)', 
                        color: 'white', 
                        padding: '0.25rem', 
                        textAlign: 'center', 
                        fontSize: '0.7rem',
                        fontWeight: 'bold'
                      }}>
                        ANALYZED
                      </div>
                      <img 
                        src={heatmapUrl(filename)} 
                        alt={`Heatmap ${idx}`}
                        style={{ width: '100%', borderRadius: '6px', display: 'block', border: '2px solid var(--color-forest)' }}
                        loading="lazy"
                      />
                    </div>
                  </div>
                ) : (
                  <img 
                    src={heatmapUrl(filename)} 
                    alt={`Frame ${idx}`}
                    style={{ width: '100%', borderRadius: '6px', display: 'block' }}
                    loading="lazy"
                  />
                )}
                <div style={{ textAlign: 'center', padding: '0.5rem 0 0.25rem', fontSize: '0.85rem', color: '#888' }}>
                  Frame {idx}
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

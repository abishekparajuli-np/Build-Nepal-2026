import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import api from '../utils/api';

export default function MapView() {
  const { fieldId } = useParams();
  const [heatmaps, setHeatmaps] = useState([]);
  const [selectedIdx, setSelectedIdx] = useState(null);
  const [loading, setLoading] = useState(true);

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
    fetchHeatmaps();
  }, [fieldId]);

  const heatmapUrl = (filename) => `/api/video/${fieldId}/heatmap/${filename}`;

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
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <h1 style={{ color: 'var(--color-forest)' }}>🌿 VARI Heatmap Gallery</h1>
        <span style={{ color: '#888' }}>{heatmaps.length} frames analyzed</span>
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
          {/* Full-size selected heatmap */}
          {selectedIdx !== null && (
            <div className="glass-panel" style={{ padding: '1rem', marginBottom: '1.5rem', position: 'relative' }}>
              <button 
                onClick={() => setSelectedIdx(null)}
                style={{ position: 'absolute', top: '1rem', right: '1rem', background: 'rgba(0,0,0,0.5)', color: '#fff', border: 'none', borderRadius: '50%', width: '32px', height: '32px', cursor: 'pointer', fontSize: '1.1rem' }}
              >✕</button>
              <h3 style={{ marginBottom: '0.5rem' }}>Frame {selectedIdx}</h3>
              <img 
                src={heatmapUrl(heatmaps[selectedIdx])} 
                alt={`Frame ${selectedIdx}`}
                style={{ width: '100%', borderRadius: '8px' }}
              />
            </div>
          )}

          {/* Thumbnail grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))', gap: '1rem' }}>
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
                <img 
                  src={heatmapUrl(filename)} 
                  alt={`Frame ${idx}`}
                  style={{ width: '100%', borderRadius: '6px', display: 'block' }}
                  loading="lazy"
                />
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

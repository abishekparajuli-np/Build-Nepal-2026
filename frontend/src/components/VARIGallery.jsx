import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';

export default function VARIGallery({ sessionId }) {
  const [heatmaps, setHeatmaps] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedImage, setSelectedImage] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!sessionId) return;

    fetch(`http://localhost:5001/api/video/${sessionId}/heatmaps`)
      .then(r => {
        if (!r.ok) throw new Error('Heatmaps not found');
        return r.json();
      })
      .then(data => {
        setHeatmaps(data.heatmaps || []);
        setLoading(false);
      })
      .catch(err => {
        console.error('Failed to load heatmaps:', err);
        setError(err.message);
        setLoading(false);
      });
  }, [sessionId]);

  // Keyboard navigation for arrow keys
  useEffect(() => {
    if (!selectedImage || heatmaps.length === 0) return;

    const handleKeyPress = (e) => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
        // Next image
        e.preventDefault();
        const nextIdx = (selectedImage.idx + 1) % heatmaps.length;
        setSelectedImage({ filename: heatmaps[nextIdx], idx: nextIdx });
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
        // Previous image
        e.preventDefault();
        const prevIdx = (selectedImage.idx - 1 + heatmaps.length) % heatmaps.length;
        setSelectedImage({ filename: heatmaps[prevIdx], idx: prevIdx });
      } else if (e.key === 'Escape') {
        // Close modal
        setSelectedImage(null);
      }
    };

    window.addEventListener('keydown', handleKeyPress);
    return () => window.removeEventListener('keydown', handleKeyPress);
  }, [selectedImage, heatmaps]);

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '2rem' }}>
        <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>🔄</div>
        <div>Loading vegetation heatmaps...</div>
      </div>
    );
  }

  if (error || heatmaps.length === 0) {
    return (
      <div className="glass-panel" style={{ padding: '2rem', textAlign: 'center' }}>
        <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>🗺️</div>
        <h3>No Heatmaps Available</h3>
        <p style={{ color: '#666' }}>
          Process a video to generate VARI vegetation heatmaps
        </p>
      </div>
    );
  }

  return (
    <>
      <div className="glass-panel" style={{ padding: '1.5rem', marginBottom: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem' }}>
          <h3 style={{ margin: 0, color: 'var(--color-forest)' }}>
            🌱 VARI Vegetation Heatmaps
          </h3>
          <div style={{
            padding: '0.25rem 0.75rem',
            background: 'var(--color-meadow)',
            color: 'white',
            borderRadius: '12px',
            fontSize: '0.85rem',
            fontWeight: 'bold'
          }}>
            {heatmaps.length} frames
          </div>
        </div>
        
        <div style={{ 
          display: 'flex',
          gap: '0.5rem',
          padding: '0.75rem',
          background: 'rgba(0,0,0,0.05)',
          borderRadius: '8px',
          fontSize: '0.85rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <div style={{ width: '20px', height: '20px', background: '#d32f2f', borderRadius: '4px' }} />
            <span>Stressed</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <div style={{ width: '20px', height: '20px', background: '#fbc02d', borderRadius: '4px' }} />
            <span>Moderate</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <div style={{ width: '20px', height: '20px', background: '#388e3c', borderRadius: '4px' }} />
            <span>Healthy</span>
          </div>
        </div>
      </div>

      <div style={{ 
        display: 'grid', 
        gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))', 
        gap: '1rem',
        marginBottom: '2rem'
      }}>
        {heatmaps.map((filename, idx) => (
          <motion.div
            key={idx}
            className="glass-panel"
            style={{ 
              padding: '0.75rem',
              cursor: 'pointer',
              transition: 'transform 0.2s'
            }}
            whileHover={{ scale: 1.05 }}
            onClick={() => setSelectedImage({ filename, idx })}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: idx * 0.05 }}
          >
            <div style={{ 
              position: 'relative',
              paddingTop: '75%',
              background: '#f5f5f5',
              borderRadius: '8px',
              overflow: 'hidden'
            }}>
              <img 
                src={`http://localhost:5001/api/video/${sessionId}/heatmap/${filename}`}
                alt={`VARI Heatmap Frame ${idx + 1}`}
                style={{
                  position: 'absolute',
                  top: 0,
                  left: 0,
                  width: '100%',
                  height: '100%',
                  objectFit: 'cover'
                }}
                loading="lazy"
              />
            </div>
            <div style={{ 
              textAlign: 'center',
              marginTop: '0.5rem',
              fontSize: '0.9rem',
              fontWeight: '600',
              color: 'var(--color-dark)'
            }}>
              Frame {idx + 1}
            </div>
            <div style={{
              textAlign: 'center',
              fontSize: '0.75rem',
              color: '#666'
            }}>
              Click to enlarge
            </div>
          </motion.div>
        ))}
      </div>

      {/* Lightbox Modal */}
      {selectedImage && (
        <div 
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: 'rgba(0,0,0,0.9)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 9999,
            padding: '2rem'
          }}
          onClick={() => setSelectedImage(null)}
        >
          <motion.div
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            style={{
              maxWidth: '90%',
              maxHeight: '90%',
              position: 'relative'
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <img 
              src={`http://localhost:5001/api/video/${sessionId}/heatmap/${selectedImage.filename}`}
              alt={`VARI Heatmap Frame ${selectedImage.idx + 1}`}
              style={{
                maxWidth: '100%',
                maxHeight: '80vh',
                borderRadius: '12px',
                boxShadow: '0 20px 60px rgba(0,0,0,0.5)'
              }}
            />
            
            {/* Previous Button */}
            <button
              onClick={() => {
                const prevIdx = (selectedImage.idx - 1 + heatmaps.length) % heatmaps.length;
                setSelectedImage({ filename: heatmaps[prevIdx], idx: prevIdx });
              }}
              style={{
                position: 'absolute',
                left: '-60px',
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
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                transition: 'all 0.2s'
              }}
              onMouseEnter={(e) => e.target.style.transform = 'translateY(-50%) scale(1.1)'}
              onMouseLeave={(e) => e.target.style.transform = 'translateY(-50%) scale(1)'}
            >
              ←
            </button>

            {/* Next Button */}
            <button
              onClick={() => {
                const nextIdx = (selectedImage.idx + 1) % heatmaps.length;
                setSelectedImage({ filename: heatmaps[nextIdx], idx: nextIdx });
              }}
              style={{
                position: 'absolute',
                right: '-60px',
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
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                transition: 'all 0.2s'
              }}
              onMouseEnter={(e) => e.target.style.transform = 'translateY(-50%) scale(1.1)'}
              onMouseLeave={(e) => e.target.style.transform = 'translateY(-50%) scale(1)'}
            >
              →
            </button>
            
            <div style={{
              position: 'absolute',
              bottom: '-50px',
              left: '50%',
              transform: 'translateX(-50%)',
              background: 'rgba(255,255,255,0.9)',
              padding: '0.75rem 1.5rem',
              borderRadius: '24px',
              color: '#333',
              fontWeight: 'bold',
              whiteSpace: 'nowrap'
            }}>
              Frame {selectedImage.idx + 1} of {heatmaps.length}
              <div style={{ fontSize: '0.7rem', fontWeight: 'normal', marginTop: '0.25rem', color: '#666' }}>
                Use ← → arrow keys to navigate
              </div>
            </div>
            
            <button
              onClick={() => setSelectedImage(null)}
              style={{
                position: 'absolute',
                top: '-40px',
                right: '-40px',
                background: 'white',
                border: 'none',
                width: '40px',
                height: '40px',
                borderRadius: '50%',
                fontSize: '1.5rem',
                cursor: 'pointer',
                boxShadow: '0 4px 12px rgba(0,0,0,0.3)'
              }}
            >
              ×
            </button>
          </motion.div>
        </div>
      )}
    </>
  );
}

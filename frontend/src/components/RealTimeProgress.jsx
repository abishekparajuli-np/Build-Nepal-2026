import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';

const stages = [
  { key: 'starting', label: 'Initializing', icon: '🚀' },
  { key: 'stitching', label: 'Stitching Images', icon: '🧩' },
  { key: 'indexing', label: 'Vegetation Analysis', icon: '🌱' },
  { key: 'zones', label: 'Zone Classification', icon: '🗺️' },
  { key: 'disease_detection', label: 'AI Disease Detection', icon: '🔬' },
  { key: 'report', label: 'Generating Report', icon: '📄' },
  { key: 'complete', label: 'Complete!', icon: '✅' }
];

export default function RealTimeProgress({ jobId, onComplete }) {
  const [progress, setProgress] = useState({ stage: 'starting', percent: 0, message: '' });
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!jobId) return;

    // Connect to Server-Sent Events stream
    const eventSource = new EventSource(`http://localhost:5001/api/status/${jobId}/stream`);

    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        setProgress(data);

        // Trigger completion callback
        if (data.percent >= 100 && onComplete) {
          setTimeout(() => onComplete(), 1000);
        }
      } catch (err) {
        console.error('Failed to parse progress:', err);
      }
    };

    eventSource.onerror = (err) => {
      console.error('SSE error:', err);
      setError('Connection lost. Refresh to retry.');
      eventSource.close();
    };

    return () => eventSource.close();
  }, [jobId, onComplete]);

  const currentStageIndex = stages.findIndex(s => s.key === progress.stage);

  return (
    <div className="glass-panel" style={{ padding: '2rem', maxWidth: '600px', margin: '2rem auto' }}>
      <h2 style={{ textAlign: 'center', marginBottom: '2rem', color: 'var(--color-forest)' }}>
        Processing Your Field Data
      </h2>

      {/* Progress Bar */}
      <div style={{ position: 'relative', height: '30px', background: 'rgba(0,0,0,0.1)', borderRadius: '15px', overflow: 'hidden', marginBottom: '2rem' }}>
        <motion.div
          style={{
            height: '100%',
            background: 'linear-gradient(90deg, var(--color-meadow), var(--color-forest))',
            borderRadius: '15px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'flex-end',
            paddingRight: '10px',
            color: 'white',
            fontWeight: 'bold'
          }}
          initial={{ width: '0%' }}
          animate={{ width: `${progress.percent}%` }}
          transition={{ duration: 0.5 }}
        >
          {progress.percent}%
        </motion.div>
      </div>

      {/* Stage List */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        {stages.map((stage, index) => {
          const isActive = index === currentStageIndex;
          const isDone = index < currentStageIndex;
          const isPending = index > currentStageIndex;

          return (
            <motion.div
              key={stage.key}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '1rem',
                padding: '0.75rem',
                borderRadius: '8px',
                background: isActive ? 'rgba(76, 175, 80, 0.1)' : 'transparent',
                border: isActive ? '2px solid var(--color-meadow)' : '2px solid transparent',
                opacity: isPending ? 0.4 : 1
              }}
              initial={{ x: -20, opacity: 0 }}
              animate={{ x: 0, opacity: isPending ? 0.4 : 1 }}
              transition={{ delay: index * 0.1 }}
            >
              <div style={{ fontSize: '2rem' }}>
                {isDone ? '✅' : isActive ? stage.icon : '⏳'}
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: isActive ? 'bold' : 'normal' }}>
                  {stage.label}
                </div>
                {isActive && progress.message && (
                  <div style={{ fontSize: '0.85rem', color: '#666', marginTop: '4px' }}>
                    {progress.message}
                  </div>
                )}
              </div>
              {isActive && (
                <motion.div
                  animate={{ rotate: 360 }}
                  transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                  style={{ fontSize: '1.5rem' }}
                >
                  ⚙️
                </motion.div>
              )}
            </motion.div>
          );
        })}
      </div>

      {error && (
        <div style={{ marginTop: '1rem', padding: '1rem', background: '#ffebee', color: '#c62828', borderRadius: '8px' }}>
          {error}
        </div>
      )}
    </div>
  );
}

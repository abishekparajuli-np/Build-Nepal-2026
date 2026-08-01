import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';

const API_BASE = 'http://localhost:5001/api';

export default function ThermalDashboard() {
  const [streamUrl, setStreamUrl] = useState('http://admin:12345@172.18.0.60:8081/live.flv');
  const [tWet, setTWet] = useState(25.0);
  const [tDry, setTDry] = useState(35.0);
  const [streamId, setStreamId] = useState(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState(null);
  const statsIntervalRef = useRef(null);

  useEffect(() => {
    return () => {
      if (streamId) {
        stopStream();
      }
    };
  }, [streamId]);

  const startStream = async () => {
    try {
      setError(null);
      const response = await axios.post(`${API_BASE}/thermal-stream/start`, {
        stream_url: streamUrl,
        t_wet: tWet,
        t_dry: tDry,
      });

      setStreamId(response.data.stream_id);
      setIsStreaming(true);

      // Start polling for stats
      statsIntervalRef.current = setInterval(fetchStats, 1000);
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to start stream');
    }
  };

  const stopStream = async () => {
    if (!streamId) return;

    try {
      await axios.post(`${API_BASE}/thermal-stream/${streamId}/stop`);
    } catch (err) {
      console.error('Error stopping stream:', err);
    } finally {
      if (statsIntervalRef.current) {
        clearInterval(statsIntervalRef.current);
      }
      setStreamId(null);
      setIsStreaming(false);
      setStats(null);
    }
  };

  const fetchStats = async () => {
    if (!streamId) return;

    try {
      const response = await axios.get(`${API_BASE}/thermal-stream/${streamId}/stats`);
      setStats(response.data);
    } catch (err) {
      console.error('Error fetching stats:', err);
    }
  };

  const exportData = () => {
    if (!streamId) return;
    window.open(`${API_BASE}/thermal-stream/${streamId}/export`, '_blank');
  };

  const getStressColor = (level) => {
    const colors = {
      'NO STRESS': 'var(--color-sage)',
      'MILD STRESS': 'var(--color-gold)',
      'MODERATE STRESS': 'var(--color-rust)',
      'HIGH STRESS': 'var(--color-terracotta)',
      'SEVERE STRESS': '#b91c1c',
    };
    return colors[level] || 'var(--text-main)';
  };

  return (
    <div style={{ padding: '2rem', maxWidth: '1400px', margin: '0 auto' }}>
      <h1 style={{ color: 'var(--color-terracotta)', marginBottom: '2rem' }}>
        🌡️ Thermal Analysis - CWSI Monitor
      </h1>

      {/* Stream Configuration */}
      <div className="glass-panel" style={{ padding: '1.5rem', marginBottom: '2rem' }}>
        <h3 style={{ marginBottom: '1rem' }}>Stream Configuration</h3>

        {error && (
          <div style={{
            padding: '1rem',
            marginBottom: '1rem',
            background: 'rgba(239, 68, 68, 0.1)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            borderRadius: '8px',
            color: '#fca5a5'
          }}>
            {error}
          </div>
        )}

        <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.9rem' }}>
              Stream URL
            </label>
            <input
              type="text"
              value={streamUrl}
              onChange={(e) => setStreamUrl(e.target.value)}
              disabled={isStreaming}
              style={{
                width: '100%',
                padding: '0.75rem',
                borderRadius: '8px',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                background: 'rgba(0, 0, 0, 0.2)',
                color: 'var(--text-main)',
              }}
              placeholder="http://admin:12345@192.168.1.90:8081/live.flv"
            />
          </div>

          <div>
            <label style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.9rem' }}>
              Wet Baseline (°C)
            </label>
            <input
              type="number"
              value={tWet}
              onChange={(e) => setTWet(parseFloat(e.target.value))}
              disabled={isStreaming}
              step="0.1"
              style={{
                width: '100%',
                padding: '0.75rem',
                borderRadius: '8px',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                background: 'rgba(0, 0, 0, 0.2)',
                color: 'var(--text-main)',
              }}
            />
          </div>

          <div>
            <label style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.9rem' }}>
              Dry Baseline (°C)
            </label>
            <input
              type="number"
              value={tDry}
              onChange={(e) => setTDry(parseFloat(e.target.value))}
              disabled={isStreaming}
              step="0.1"
              style={{
                width: '100%',
                padding: '0.75rem',
                borderRadius: '8px',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                background: 'rgba(0, 0, 0, 0.2)',
                color: 'var(--text-main)',
              }}
            />
          </div>
        </div>

        <div style={{ display: 'flex', gap: '1rem' }}>
          {!isStreaming ? (
            <button
              onClick={startStream}
              className="btn btn-primary"
              style={{
                padding: '0.75rem 2rem',
                border: 'none',
                fontWeight: 'bold',
                cursor: 'pointer',
              }}
            >
              Start Stream
            </button>
          ) : (
            <>
              <button
                onClick={stopStream}
                style={{
                  padding: '0.75rem 2rem',
                  borderRadius: '8px',
                  border: 'none',
                  background: 'linear-gradient(135deg, #ef4444, #dc2626)',
                  color: 'white',
                  fontWeight: 'bold',
                  cursor: 'pointer',
                }}
              >
                Stop Stream
              </button>
              <button
                onClick={exportData}
                style={{
                  padding: '0.75rem 2rem',
                  borderRadius: '8px',
                  border: '1px solid rgba(255, 255, 255, 0.2)',
                  background: 'rgba(255, 255, 255, 0.05)',
                  color: 'var(--text-main)',
                  fontWeight: 'bold',
                  cursor: 'pointer',
                }}
              >
                📊 Export CSV
              </button>
            </>
          )}
        </div>
      </div>

      {/* Video Stream */}
      {isStreaming && streamId && (
        <div className="glass-panel" style={{ padding: '1rem', marginBottom: '2rem' }}>
          <h3 style={{ marginBottom: '1rem' }}>Live Thermal Feed</h3>
          <div style={{
            background: '#000',
            borderRadius: '8px',
            overflow: 'hidden',
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            minHeight: '400px',
          }}>
            <img
              src={`${API_BASE}/thermal-stream/${streamId}/video`}
              alt="Thermal stream"
              style={{ width: '100%', height: 'auto', display: 'block' }}
            />
          </div>
        </div>
      )}

      {/* Statistics */}
      {stats && stats.latest && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1.5rem' }}>
          <div className="glass-panel" style={{ padding: '1.5rem' }}>
            <h4 style={{ fontSize: '0.9rem', opacity: 0.7, marginBottom: '0.5rem' }}>CWSI</h4>
            <p style={{ fontSize: '2.5rem', fontWeight: 'bold', color: 'var(--color-terracotta)' }}>
              {stats.latest.cwsi.toFixed(4)}
            </p>
          </div>

          <div className="glass-panel" style={{ padding: '1.5rem' }}>
            <h4 style={{ fontSize: '0.9rem', opacity: 0.7, marginBottom: '0.5rem' }}>Canopy Temperature</h4>
            <p style={{ fontSize: '2.5rem', fontWeight: 'bold', color: 'var(--color-gold)' }}>
              {stats.latest.canopy_temp.toFixed(1)}°C
            </p>
          </div>

          <div className="glass-panel" style={{ padding: '1.5rem' }}>
            <h4 style={{ fontSize: '0.9rem', opacity: 0.7, marginBottom: '0.5rem' }}>Frames / FPS</h4>
            <p style={{ fontSize: '2.5rem', fontWeight: 'bold', color: 'var(--color-sage)' }}>
              {stats.stats.frames_analyzed} / {stats.stats.fps.toFixed(1)}
            </p>
          </div>

          <div
            className="glass-panel"
            style={{
              padding: '1.5rem',
              borderLeft: `4px solid ${getStressColor(stats.latest.stress_level)}`,
            }}
          >
            <h4 style={{ fontSize: '0.9rem', opacity: 0.7, marginBottom: '0.5rem' }}>Stress Level</h4>
            <p style={{
              fontSize: '1.5rem',
              fontWeight: 'bold',
              color: getStressColor(stats.latest.stress_level)
            }}>
              {stats.latest.stress_level}
            </p>
          </div>
        </div>
      )}

      {!isStreaming && (
        <div style={{ textAlign: 'center', padding: '3rem', opacity: 0.5 }}>
          <p>Enter your thermal camera stream URL and click "Start Stream" to begin monitoring</p>
        </div>
      )}
    </div>
  );
}

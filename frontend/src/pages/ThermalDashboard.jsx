import React, { useState } from 'react';
import ThermalViewer from '../components/ThermalViewer';

export default function ThermalDashboard() {
  const [palette, setPalette] = useState('Iron');

  return (
    <div style={{ padding: '2rem', maxWidth: '1200px', margin: '0 auto', height: '100%' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
        <h1 style={{ color: 'var(--color-terracotta)' }}>Thermal Analysis</h1>
        <div className="glass-panel" style={{ padding: '0.5rem', display: 'flex', gap: '0.5rem' }}>
          {['Inferno', 'Iron', 'Jet'].map(p => (
            <button 
              key={p} onClick={() => setPalette(p)}
              style={{
                padding: '0.5rem 1rem', borderRadius: '8px', border: 'none', cursor: 'pointer',
                background: palette === p ? 'var(--color-terracotta)' : 'transparent',
                color: palette === p ? 'white' : 'var(--text-main)',
                fontWeight: 'bold', transition: 'all 0.2s'
              }}
            >
              {p}
            </button>
          ))}
        </div>
      </div>

      <div style={{ display: 'flex', gap: '2rem', height: '60vh' }}>
        <div className="glass-panel" style={{ flex: 1, padding: '1rem', display: 'flex', flexDirection: 'column' }}>
          <h3 style={{ marginBottom: '1rem' }}>RGB Reference</h3>
          <div style={{ flex: 1, background: '#e0e0e0', borderRadius: '8px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <span style={{ color: '#888' }}>No image loaded</span>
          </div>
        </div>
        
        <div className="glass-panel" style={{ flex: 1, padding: '1rem', display: 'flex', flexDirection: 'column' }}>
          <h3 style={{ marginBottom: '1rem' }}>Thermal ({palette})</h3>
          <ThermalViewer palette={palette} />
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '2rem', marginTop: '2rem' }}>
        <div className="glass-panel" style={{ padding: '1.5rem' }}>
          <h4>Mean Temperature</h4>
          <p style={{ fontSize: '2rem', fontWeight: 'bold', color: 'var(--color-terracotta)' }}>28.5°C</p>
        </div>
        <div className="glass-panel" style={{ padding: '1.5rem' }}>
          <h4>Max Temperature</h4>
          <p style={{ fontSize: '2rem', fontWeight: 'bold', color: 'var(--color-terracotta)' }}>32.1°C</p>
        </div>
        <div className="glass-panel" style={{ padding: '1.5rem' }}>
          <h4>CWSI (Stress Index)</h4>
          <p style={{ fontSize: '2rem', fontWeight: 'bold', color: 'var(--color-gold)' }}>0.42</p>
        </div>
        <div className="glass-panel" style={{ padding: '1.5rem', borderLeft: '4px solid var(--color-terracotta)' }}>
          <h4>Diagnosis</h4>
          <p style={{ fontSize: '1.2rem', fontWeight: 'bold', color: 'var(--color-terracotta)' }}>High Water Stress Detected</p>
        </div>
      </div>
    </div>
  );
}

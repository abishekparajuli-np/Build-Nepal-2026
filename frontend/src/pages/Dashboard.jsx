import React from 'react';
import { useNavigate } from 'react-router-dom';
import HealthSummaryCard from '../components/HealthSummaryCard';

export default function Dashboard() {
  const navigate = useNavigate();

  return (
    <div style={{ padding: '2rem', maxWidth: '1200px', margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
        <h1 style={{ color: 'var(--color-forest)' }}>Field Dashboard</h1>
        <button className="btn btn-primary" onClick={() => navigate('/map/demo')}>View on Map</button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '2rem' }}>
        <HealthSummaryCard score={78} />
        
        <div className="glass-panel" style={{ padding: '2rem' }}>
          <h3>Statistics</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginTop: '1rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Total Area:</span> <strong>12.5 Hectares</strong></div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Analyzed Zones:</span> <strong>45</strong></div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Issues Detected:</span> <strong style={{ color: 'var(--color-terracotta)' }}>3</strong></div>
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '2rem' }}>
          <h3>Flagged Issues</h3>
          <ul style={{ listStyle: 'none', padding: 0, marginTop: '1rem' }}>
            <li style={{ padding: '1rem', background: 'rgba(183, 105, 53, 0.1)', borderRadius: '8px', borderLeft: '4px solid var(--color-terracotta)', marginBottom: '0.5rem' }}>
              <strong>Zone 12:</strong> Possible Blight (Confidence 85%)
            </li>
            <li style={{ padding: '1rem', background: 'rgba(255, 183, 3, 0.1)', borderRadius: '8px', borderLeft: '4px solid var(--color-gold)', marginBottom: '0.5rem' }}>
              <strong>Zone 8:</strong> Nitrogen Deficiency (Confidence 72%)
            </li>
          </ul>
        </div>
      </div>
    </div>
  );
}

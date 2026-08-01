import React, { useState } from 'react';
import FieldMap from '../components/FieldMap';
import IndexToggle from '../components/IndexToggle';

export default function MapView() {
  const [indexType, setIndexType] = useState('VARI');
  const [opacity, setOpacity] = useState(0.8);

  return (
    <div style={{ position: 'relative', height: '100%', width: '100%' }}>
      <FieldMap indexType={indexType} opacity={opacity} />
      
      <div style={{ position: 'absolute', top: '20px', right: '20px', zIndex: 1000, display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <IndexToggle active={indexType} onChange={setIndexType} />
        
        <div className="glass-panel" style={{ padding: '1rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>Overlay Opacity</label>
          <input 
            type="range" min="0" max="1" step="0.1" 
            value={opacity} onChange={(e) => setOpacity(parseFloat(e.target.value))} 
            style={{ width: '100%' }}
          />
        </div>

        <div className="glass-panel" style={{ padding: '1rem' }}>
          <h4 style={{ marginBottom: '0.5rem' }}>Legend ({indexType})</h4>
          <div style={{ height: '20px', background: 'linear-gradient(to right, red, yellow, green)', borderRadius: '4px' }} />
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', marginTop: '0.2rem' }}>
            <span>Low</span>
            <span>High</span>
          </div>
        </div>
      </div>
    </div>
  );
}

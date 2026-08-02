import React from 'react';

export default function CWSIGauge({ cwsi, stressColor }) {
  // Clamp CWSI to [0, 1]
  const clampedCWSI = Math.max(0, Math.min(1, cwsi || 0));
  
  // Mock session stats (in real app, these would come from backend)
  const avgCWSI = clampedCWSI * 0.95;
  const maxCWSI = clampedCWSI * 1.1;
  const minCWSI = clampedCWSI * 0.85;

  // Gradient color interpolation
  const getGradientColor = (position) => {
    if (position < 0.33) {
      const t = position / 0.33;
      return `rgb(${34 + (250 - 34) * t}, ${197 + (204 - 197) * t}, ${94 + (21 - 94) * t})`;
    } else if (position < 0.66) {
      const t = (position - 0.33) / 0.33;
      return `rgb(${250 + (249 - 250) * t}, ${204 + (115 - 204) * t}, ${21 + (22 - 21) * t})`;
    } else {
      const t = (position - 0.66) / 0.34;
      return `rgb(${249 + (185 - 249) * t}, ${115 + (28 - 115) * t}, ${22 + (28 - 22) * t})`;
    }
  };

  return (
    <div style={{ marginTop: '1rem' }}>
      {/* CWSI Index Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.8rem' }}>
        <h4 style={{ margin: 0, fontSize: '0.85rem', color: '#787887' }}>CWSI INDEX</h4>
        <span style={{ fontSize: '0.85rem', color: '#22c55e' }}>→ Stable</span>
      </div>

      {/* Big CWSI Number with Mini Stats */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem' }}>
        <div style={{ fontSize: '2.5rem', fontWeight: 'bold', color: `rgb(${stressColor.join(',')})` }}>
          {clampedCWSI.toFixed(4)}
        </div>
        <div style={{ fontSize: '0.8rem', color: '#787887', lineHeight: '1.5' }}>
          <div>AVG {avgCWSI.toFixed(4)}</div>
          <div style={{ color: 'rgb(239, 68, 68)' }}>HI {maxCWSI.toFixed(4)}</div>
          <div style={{ color: 'rgb(34, 197, 94)' }}>LO {minCWSI.toFixed(4)}</div>
        </div>
      </div>

      {/* CWSI Progress Bar */}
      <div style={{ position: 'relative', marginBottom: '0.5rem' }}>
        {/* Background track */}
        <div style={{
          height: '10px', borderRadius: '5px', background: '#232328',
          border: '1px solid #303038', overflow: 'hidden'
        }}>
          {/* Gradient fill */}
          <div style={{
            height: '100%', width: `${clampedCWSI * 100}%`,
            background: `linear-gradient(to right, 
              rgb(34, 197, 94) 0%, 
              rgb(250, 204, 21) 33%, 
              rgb(249, 115, 22) 66%, 
              rgb(185, 28, 28) 100%)`,
            transition: 'width 0.3s ease'
          }}></div>
        </div>
        
        {/* Thumb indicator */}
        <div style={{
          position: 'absolute', left: `${clampedCWSI * 100}%`, top: '50%',
          transform: 'translate(-50%, -50%)',
          width: '12px', height: '12px', borderRadius: '50%',
          background: '#f0f0f5', border: `2px solid rgb(${stressColor.join(',')})`,
          transition: 'left 0.3s ease'
        }}></div>
      </div>

      {/* Tick Labels */}
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', color: '#46464e' }}>
        {[0, 0.2, 0.4, 0.6, 0.8, 1.0].map(val => (
          <span key={val}>{val.toFixed(1)}</span>
        ))}
      </div>
    </div>
  );
}

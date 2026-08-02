import React from 'react';

export default function StressLadder({ currentCWSI }) {
  const levels = [
    { name: 'No Stress', min: 0.0, max: 0.2, color: 'rgb(34, 197, 94)' },
    { name: 'Mild', min: 0.2, max: 0.4, color: 'rgb(250, 204, 21)' },
    { name: 'Moderate', min: 0.4, max: 0.6, color: 'rgb(249, 115, 22)' },
    { name: 'High', min: 0.6, max: 0.8, color: 'rgb(239, 68, 68)' },
    { name: 'Severe', min: 0.8, max: 1.0, color: 'rgb(185, 28, 28)' },
  ];

  const isActive = (level) => {
    return currentCWSI >= level.min && (currentCWSI < level.max || (currentCWSI >= 0.8 && level.max === 1.0));
  };

  return (
    <div style={{ 
      background: '#1c1c21', padding: '1rem', borderRadius: '8px', 
      marginTop: '1rem',
      borderTop: '1px solid #303038'
    }}>
      <h4 style={{ margin: '0 0 0.8rem 0', fontSize: '0.85rem', color: '#787887' }}>
        STRESS SCALE
      </h4>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.3rem' }}>
        {levels.map((level, idx) => {
          const active = isActive(level);
          return (
            <div 
              key={idx}
              style={{
                display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                padding: '0.5rem 0.6rem', borderRadius: '4px',
                background: active ? '#26262c' : 'transparent',
                transition: 'all 0.2s'
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                <div style={{
                  width: '6px', height: '6px', borderRadius: '50%',
                  background: active ? level.color : '#46464e'
                }}></div>
                <span style={{ 
                  fontSize: '0.8rem', 
                  color: active ? level.color : '#46464e',
                  fontWeight: active ? 'bold' : 'normal'
                }}>
                  {level.name}
                </span>
              </div>
              
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem' }}>
                <span style={{ fontSize: '0.75rem', color: active ? level.color : '#46464e' }}>
                  {level.min.toFixed(1)}–{level.max.toFixed(1)}
                </span>
                {active && (
                  <span style={{ fontSize: '0.8rem', color: '#f0f0f5' }}>◀</span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

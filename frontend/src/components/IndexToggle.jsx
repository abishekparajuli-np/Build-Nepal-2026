import React from 'react';

export default function IndexToggle({ active, onChange }) {
  const indices = ['VARI', 'ExG', 'MGRVI', 'GLI'];

  return (
    <div className="glass-panel" style={{ padding: '0.5rem', display: 'flex', gap: '0.5rem' }}>
      {indices.map(idx => (
        <button
          key={idx}
          onClick={() => onChange(idx)}
          style={{
            padding: '0.5rem 1rem',
            border: 'none',
            borderRadius: '8px',
            cursor: 'pointer',
            fontWeight: 'bold',
            backgroundColor: active === idx ? 'var(--color-forest)' : 'transparent',
            color: active === idx ? 'white' : 'var(--text-main)',
            transition: 'all 0.2s'
          }}
        >
          {idx}
        </button>
      ))}
    </div>
  );
}

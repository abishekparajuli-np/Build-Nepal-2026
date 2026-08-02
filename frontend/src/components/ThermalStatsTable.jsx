import React from 'react';

export default function ThermalStatsTable({ metrics, roiActive }) {
  if (!metrics) return null;

  return (
    <div style={{ 
      background: '#1c1c21', padding: '1rem', borderRadius: '8px', 
      marginTop: '1rem',
      borderTop: '1px solid #303038'
    }}>
      <h4 style={{ margin: '0 0 0.8rem 0', fontSize: '0.85rem', color: '#787887' }}>
        TEMPERATURE (°C)
      </h4>

      {/* Header Row */}
      <div style={{ 
        display: 'grid', gridTemplateColumns: '60px 1fr 1fr 1fr 1fr', 
        gap: '0.5rem', fontSize: '0.75rem', color: '#46464e',
        paddingBottom: '0.5rem', borderBottom: '1px solid #303038', marginBottom: '0.5rem'
      }}>
        <div></div>
        <div>MEAN</div>
        <div>MIN</div>
        <div>MAX</div>
        <div>STD</div>
      </div>

      {/* Frame Row */}
      <div style={{ 
        display: 'grid', gridTemplateColumns: '60px 1fr 1fr 1fr 1fr', 
        gap: '0.5rem', fontSize: '0.8rem', padding: '0.4rem',
        borderRadius: '4px',
        background: roiActive ? 'transparent' : '#26262c',
        color: roiActive ? '#787887' : '#f0f0f5',
        marginBottom: '0.3rem'
      }}>
        <div style={{ 
          color: roiActive ? '#46464e' : '#8b5cf6',
          fontWeight: roiActive ? 'normal' : 'bold'
        }}>
          Frame
        </div>
        <div>{metrics.t_mean?.toFixed(1) || 'N/A'}</div>
        <div style={{ color: 'rgb(34, 197, 94)' }}>{metrics.t_min?.toFixed(1) || 'N/A'}</div>
        <div style={{ color: 'rgb(239, 68, 68)' }}>{metrics.t_max?.toFixed(1) || 'N/A'}</div>
        <div style={{ color: '#46464e' }}>{metrics.t_std?.toFixed(1) || 'N/A'}</div>
      </div>

      {/* ROI Row (if active) */}
      {roiActive && (
        <div style={{ 
          display: 'grid', gridTemplateColumns: '60px 1fr 1fr 1fr 1fr', 
          gap: '0.5rem', fontSize: '0.8rem', padding: '0.4rem',
          borderRadius: '4px',
          background: '#26262c',
          color: '#f0f0f5'
        }}>
          <div style={{ color: '#8b5cf6', fontWeight: 'bold' }}>ROI</div>
          <div>{metrics.t_mean?.toFixed(1) || 'N/A'}</div>
          <div style={{ color: 'rgb(34, 197, 94)' }}>{metrics.t_min?.toFixed(1) || 'N/A'}</div>
          <div style={{ color: 'rgb(239, 68, 68)' }}>{metrics.t_max?.toFixed(1) || 'N/A'}</div>
          <div style={{ color: '#46464e' }}>{metrics.t_std?.toFixed(1) || 'N/A'}</div>
        </div>
      )}
    </div>
  );
}

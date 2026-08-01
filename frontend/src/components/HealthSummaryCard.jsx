import React from 'react';

export default function HealthSummaryCard({ score = 85 }) {
  const radius = 60;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (score / 100) * circumference;
  
  let color = 'var(--color-meadow)';
  if (score < 50) color = 'var(--color-terracotta)';
  else if (score < 80) color = 'var(--color-gold)';

  return (
    <div className="glass-panel" style={{ padding: '2rem', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
      <h3 style={{ marginBottom: '1rem' }}>Overall Field Health</h3>
      <div style={{ position: 'relative', width: '150px', height: '150px' }}>
        <svg width="150" height="150" style={{ transform: 'rotate(-90deg)' }}>
          <circle cx="75" cy="75" r={radius} stroke="#eee" strokeWidth="12" fill="none" />
          <circle cx="75" cy="75" r={radius} stroke={color} strokeWidth="12" fill="none" 
                  strokeDasharray={circumference} strokeDashoffset={strokeDashoffset} 
                  style={{ transition: 'stroke-dashoffset 1s ease-in-out' }} strokeLinecap="round" />
        </svg>
        <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', fontSize: '2.5rem', fontWeight: 'bold', color: 'var(--text-main)' }}>
          {score}
        </div>
      </div>
      <p style={{ marginTop: '1rem', fontWeight: '600' }}>
        {score >= 80 ? 'Good Condition' : score >= 50 ? 'Needs Attention' : 'Critical Action Required'}
      </p>
    </div>
  );
}

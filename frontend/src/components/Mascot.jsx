import React, { useState } from 'react';

export default function Mascot({ state = 'idle' }) {
  const [showTip, setShowTip] = useState(false);

  const tips = [
    "Hi, I'm Woolter! I can help you analyze your farm.",
    "Did you know drones can spot crop stress before it's visible?",
    "Thermal imaging helps detect irrigation leaks!",
    "Baa! Keep your crops healthy!"
  ];

  const handleClick = () => {
    setShowTip(!showTip);
  };

  const getAnimation = () => {
    switch(state) {
      case 'loading': return 'spinWindmill 2s linear infinite';
      case 'success': return 'mascotBob 0.5s ease infinite';
      default: return 'mascotBob 2s ease infinite';
    }
  };

  return (
    <div style={{ position: 'relative', cursor: 'pointer', display: 'flex', flexDirection: 'column', alignItems: 'center' }} onClick={handleClick}>
      {showTip && (
        <div className="glass-panel" style={{
          position: 'absolute', bottom: '120px', padding: '1rem', width: '200px',
          textAlign: 'center', fontSize: '0.9rem', color: 'var(--color-dark)',
          animation: 'fadeInUp 0.3s ease'
        }}>
          {tips[Math.floor(Math.random() * tips.length)]}
          <div style={{
            position: 'absolute', bottom: '-10px', left: '50%', transform: 'translateX(-50%)',
            borderWidth: '10px 10px 0', borderStyle: 'solid', borderColor: 'var(--glass-bg) transparent transparent transparent'
          }} />
        </div>
      )}
      
      <svg width="100" height="100" viewBox="0 0 100 100" style={{ animation: getAnimation() }}>
        {/* Simple Sheep SVG */}
        <circle cx="50" cy="50" r="35" fill="#f0f0f0" />
        <circle cx="35" cy="40" r="15" fill="#f0f0f0" />
        <circle cx="65" cy="40" r="15" fill="#f0f0f0" />
        <circle cx="35" cy="65" r="15" fill="#f0f0f0" />
        <circle cx="65" cy="65" r="15" fill="#f0f0f0" />
        <path d="M40,55 Q50,75 60,55 Z" fill="#333" />
        <circle cx="45" cy="50" r="3" fill="white" />
        <circle cx="55" cy="50" r="3" fill="white" />
        {/* Rosy cheeks */}
        <circle cx="35" cy="60" r="4" fill="#ff9999" opacity="0.6" />
        <circle cx="65" cy="60" r="4" fill="#ff9999" opacity="0.6" />
      </svg>
    </div>
  );
}

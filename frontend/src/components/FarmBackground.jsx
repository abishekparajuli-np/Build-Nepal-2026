import React from 'react';

// Realistic Cloud Component
const Cloud = ({ style }) => {
  return (
    <div style={{
      position: 'relative',
      ...style
    }}>
      <div style={{
        position: 'absolute',
        width: '80px',
        height: '80px',
        borderRadius: '50%',
        background: 'linear-gradient(135deg, #fff 60%, #f0f4f8 100%)',
        boxShadow: '0 8px 32px rgba(31, 38, 135, 0.15)',
        filter: 'blur(1px)'
      }} />
      <div style={{
        position: 'absolute',
        left: '50px',
        top: '10px',
        width: '100px',
        height: '70px',
        borderRadius: '50%',
        background: 'linear-gradient(135deg, #fff 60%, #f0f4f8 100%)',
        boxShadow: '0 8px 32px rgba(31, 38, 135, 0.15)',
        filter: 'blur(1px)'
      }} />
      <div style={{
        position: 'absolute',
        left: '120px',
        top: '20px',
        width: '70px',
        height: '60px',
        borderRadius: '50%',
        background: 'linear-gradient(135deg, #fff 60%, #f0f4f8 100%)',
        boxShadow: '0 8px 32px rgba(31, 38, 135, 0.15)',
        filter: 'blur(1px)'
      }} />
      <div style={{
        position: 'absolute',
        left: '30px',
        top: '35px',
        width: '140px',
        height: '50px',
        borderRadius: '100px',
        background: 'linear-gradient(180deg, rgba(255,255,255,0.9) 0%, rgba(240,244,248,0.95) 100%)',
        boxShadow: '0 8px 32px rgba(31, 38, 135, 0.2)',
        filter: 'blur(0.5px)'
      }} />
    </div>
  );
};

// Realistic Drone Component
const Drone = ({ style }) => {
  return (
    <svg 
      width="80" 
      height="80" 
      viewBox="0 0 100 100" 
      style={{ filter: 'drop-shadow(0 4px 8px rgba(0,0,0,0.3))', ...style }}
    >
      {/* Propellers - with rotation animation */}
      <g style={{ transformOrigin: '25% 25%', animation: 'rotatePropeller 0.1s linear infinite' }}>
        <ellipse cx="20" cy="20" rx="15" ry="3" fill="#333" opacity="0.3"/>
        <ellipse cx="20" cy="20" rx="3" ry="15" fill="#333" opacity="0.3"/>
      </g>
      <g style={{ transformOrigin: '75% 25%', animation: 'rotatePropeller 0.1s linear infinite' }}>
        <ellipse cx="80" cy="20" rx="15" ry="3" fill="#333" opacity="0.3"/>
        <ellipse cx="80" cy="20" rx="3" ry="15" fill="#333" opacity="0.3"/>
      </g>
      <g style={{ transformOrigin: '25% 75%', animation: 'rotatePropeller 0.1s linear infinite' }}>
        <ellipse cx="20" cy="80" rx="15" ry="3" fill="#333" opacity="0.3"/>
        <ellipse cx="20" cy="80" rx="3" ry="15" fill="#333" opacity="0.3"/>
      </g>
      <g style={{ transformOrigin: '75% 75%', animation: 'rotatePropeller 0.1s linear infinite' }}>
        <ellipse cx="80" cy="80" rx="15" ry="3" fill="#333" opacity="0.3"/>
        <ellipse cx="80" cy="80" rx="3" ry="15" fill="#333" opacity="0.3"/>
      </g>

      {/* Arms */}
      <line x1="35" y1="45" x2="20" y2="20" stroke="#1a1a1a" strokeWidth="3"/>
      <line x1="65" y1="45" x2="80" y2="20" stroke="#1a1a1a" strokeWidth="3"/>
      <line x1="35" y1="55" x2="20" y2="80" stroke="#1a1a1a" strokeWidth="3"/>
      <line x1="65" y1="55" x2="80" y2="80" stroke="#1a1a1a" strokeWidth="3"/>

      {/* Motors */}
      <circle cx="20" cy="20" r="5" fill="#2c3e50"/>
      <circle cx="80" cy="20" r="5" fill="#2c3e50"/>
      <circle cx="20" cy="80" r="5" fill="#2c3e50"/>
      <circle cx="80" cy="80" r="5" fill="#2c3e50"/>

      {/* Main body */}
      <ellipse cx="50" cy="50" rx="18" ry="12" fill="#34495e"/>
      <ellipse cx="50" cy="50" rx="14" ry="9" fill="#3498db"/>
      
      {/* Camera */}
      <circle cx="50" cy="60" r="6" fill="#2c3e50"/>
      <circle cx="50" cy="60" r="4" fill="#1a1a1a"/>
      <circle cx="51" cy="59" r="1.5" fill="#fff" opacity="0.6"/>

      {/* LED lights */}
      <circle cx="45" cy="48" r="1.5" fill="#e74c3c"/>
      <circle cx="55" cy="48" r="1.5" fill="#2ecc71"/>
    </svg>
  );
};

export default function FarmBackground() {
  return (
    <div style={{
      position: 'absolute', top: 0, left: 0, right: 0, bottom: 0,
      background: 'linear-gradient(to bottom, #87ceeb 0%, #b0d8f0 50%, #c2e9fb 100%)',
      zIndex: 0, overflow: 'hidden'
    }}>
      {/* Sun */}
      <div style={{
        position: 'absolute', top: '8%', right: '12%',
        width: '120px', height: '120px', borderRadius: '50%',
        background: 'radial-gradient(circle, #ffd700 0%, #ffed4e 40%, transparent 70%)',
        boxShadow: '0 0 60px 20px rgba(255, 215, 0, 0.4)'
      }} />

      {/* Multiple realistic clouds at different depths */}
      <div style={{ position: 'absolute', top: '15%', width: '200%', display: 'flex', animation: 'floatClouds 80s linear infinite' }}>
        <Cloud style={{ margin: '0 8vw', opacity: 0.9, transform: 'scale(1.2)' }} />
        <Cloud style={{ margin: '0 25vw', opacity: 0.75, transform: 'scale(0.9) translateY(30px)' }} />
        <Cloud style={{ margin: '0 15vw', opacity: 0.85, transform: 'scale(1.0)' }} />
        <Cloud style={{ margin: '0 20vw', opacity: 0.7, transform: 'scale(0.8) translateY(-20px)' }} />
      </div>

      {/* Second cloud layer for depth */}
      <div style={{ position: 'absolute', top: '25%', width: '200%', display: 'flex', animation: 'floatClouds 100s linear infinite' }}>
        <Cloud style={{ margin: '0 18vw', opacity: 0.6, transform: 'scale(0.7) translateY(10px)' }} />
        <Cloud style={{ margin: '0 30vw', opacity: 0.65, transform: 'scale(0.85)' }} />
        <Cloud style={{ margin: '0 22vw', opacity: 0.55, transform: 'scale(0.75) translateY(-15px)' }} />
      </div>

      {/* Realistic Drone */}
      <div style={{
        position: 'absolute', 
        top: '28%', 
        left: '-10%',
        animation: 'droneFly 20s ease-in-out infinite',
      }}>
        <div style={{
          animation: 'droneHover 3s ease-in-out infinite'
        }}>
          <Drone />
        </div>
      </div>

      {/* Hills */}
      <svg viewBox="0 0 1440 320" style={{ position: 'absolute', bottom: 0, width: '100%', height: 'auto', minHeight: '300px' }} preserveAspectRatio="none">
        <path fill="var(--color-meadow)" fillOpacity="1" d="M0,192L48,197.3C96,203,192,213,288,229.3C384,245,480,267,576,250.7C672,235,768,181,864,181.3C960,181,1056,235,1152,234.7C1248,235,1344,181,1392,154.7L1440,128L1440,320L1392,320C1344,320,1248,320,1152,320C1056,320,960,320,864,320C768,320,672,320,576,320C480,320,384,320,288,320C192,320,96,320,48,320L0,320Z"></path>
      </svg>
      <svg viewBox="0 0 1440 320" style={{ position: 'absolute', bottom: 0, width: '100%', height: 'auto', minHeight: '200px' }} preserveAspectRatio="none">
        <path fill="var(--color-forest)" fillOpacity="1" d="M0,96L60,112C120,128,240,160,360,170.7C480,181,600,171,720,144C840,117,960,75,1080,74.7C1200,75,1320,117,1380,138.7L1440,160L1440,320L1380,320C1320,320,1200,320,1080,320C960,320,840,320,720,320C600,320,480,320,360,320C240,320,120,320,60,320L0,320Z"></path>
      </svg>
    </div>
  );
}

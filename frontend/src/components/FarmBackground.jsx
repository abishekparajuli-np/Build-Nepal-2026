import React from 'react';

export default function FarmBackground() {
  return (
    <div style={{
      position: 'absolute', top: 0, left: 0, right: 0, bottom: 0,
      background: 'linear-gradient(to bottom, #a1c4fd 0%, #c2e9fb 100%)',
      zIndex: 0, overflow: 'hidden'
    }}>
      {/* Sun */}
      <div style={{
        position: 'absolute', top: '10%', right: '15%',
        width: '100px', height: '100px', borderRadius: '50%',
        background: 'var(--color-gold)',
        boxShadow: '0 0 50px var(--color-gold)'
      }} />

      {/* Clouds */}
      <div style={{ position: 'absolute', top: '20%', width: '200%', display: 'flex', animation: 'floatClouds 60s linear infinite' }}>
        <div style={{ width: '150px', height: '50px', background: 'white', borderRadius: '50px', margin: '0 10vw', opacity: 0.8 }} />
        <div style={{ width: '200px', height: '60px', background: 'white', borderRadius: '50px', margin: '0 20vw', opacity: 0.6, transform: 'translateY(-30px)' }} />
        <div style={{ width: '120px', height: '40px', background: 'white', borderRadius: '50px', margin: '0 15vw', opacity: 0.9 }} />
      </div>

      {/* Drone */}
      <div style={{
        position: 'absolute', top: '30%', left: '-10%',
        animation: 'droneFly 15s linear infinite',
        fontSize: '2rem'
      }}>
        🚁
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

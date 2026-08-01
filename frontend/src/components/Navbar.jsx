import React from 'react';
import { NavLink } from 'react-router-dom';

export default function Navbar() {
  const toggleDarkMode = () => {
    if (document.documentElement.getAttribute('data-theme') === 'dark') {
      document.documentElement.removeAttribute('data-theme');
    } else {
      document.documentElement.setAttribute('data-theme', 'dark');
    }
  };

  return (
    <nav className="glass-panel" style={{
      position: 'sticky', top: 0, zIndex: 1000, 
      display: 'flex', justifyContent: 'space-between', alignItems: 'center',
      padding: '1rem 2rem', margin: '0', borderRadius: '0',
      borderLeft: 'none', borderRight: 'none', borderTop: 'none'
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
        <div style={{ width: '40px', height: '40px', backgroundColor: 'var(--color-meadow)', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'white', fontWeight: 'bold' }}>FW</div>
        <h2 style={{ color: 'var(--color-forest)', margin: 0 }}>FarmWatch</h2>
      </div>

      <div style={{ display: 'flex', gap: '2rem', alignItems: 'center' }}>
        <NavLink to="/dashboard/demo" className={({isActive}) => isActive ? 'nav-active' : ''} style={{ textDecoration: 'none', color: 'inherit' }}>Dashboard</NavLink>
        <NavLink to="/map/demo" className={({isActive}) => isActive ? 'nav-active' : ''} style={{ textDecoration: 'none', color: 'inherit' }}>Map View</NavLink>
        <NavLink to="/thermal" className={({isActive}) => isActive ? 'nav-active' : ''} style={{ textDecoration: 'none', color: 'inherit' }}>Thermal</NavLink>
        <NavLink to="/report/demo" className={({isActive}) => isActive ? 'nav-active' : ''} style={{ textDecoration: 'none', color: 'inherit' }}>Report</NavLink>
        <button onClick={toggleDarkMode} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: '1.2rem' }}>🌓</button>
      </div>
    </nav>
  );
}

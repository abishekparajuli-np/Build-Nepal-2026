import React from 'react';
import { NavLink, useParams, useLocation } from 'react-router-dom';

export default function Navbar() {
  const location = useLocation();
  
  // Extract session ID from current URL if available
  const pathParts = location.pathname.split('/');
  const sessionId = (pathParts.length >= 3 && ['dashboard', 'map', 'report'].includes(pathParts[1]))
    ? pathParts[2]
    : localStorage.getItem('farmwatch_session') || null;

  const toggleDarkMode = () => {
    if (document.documentElement.getAttribute('data-theme') === 'dark') {
      document.documentElement.removeAttribute('data-theme');
    } else {
      document.documentElement.setAttribute('data-theme', 'dark');
    }
  };

  // Save session ID when we have one
  if (sessionId && sessionId !== 'null') {
    localStorage.setItem('farmwatch_session', sessionId);
  }

  const dashLink = sessionId ? `/dashboard/${sessionId}` : '/upload';
  const mapLink = sessionId ? `/map/${sessionId}` : '/upload';
  const reportLink = sessionId ? `/report/${sessionId}` : '/upload';

  return (
    <nav className="glass-panel" style={{
      position: 'sticky', top: 0, zIndex: 1000, 
      display: 'flex', justifyContent: 'space-between', alignItems: 'center',
      padding: '1rem 2rem', margin: '0', borderRadius: '0',
      borderLeft: 'none', borderRight: 'none', borderTop: 'none'
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
        <div style={{ width: '40px', height: '40px', backgroundColor: 'var(--color-meadow)', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'white', fontWeight: 'bold' }}>FW</div>
        <NavLink to="/" style={{ textDecoration: 'none' }}><h2 style={{ color: 'var(--color-forest)', margin: 0 }}>FarmWatch</h2></NavLink>
      </div>

      <div style={{ display: 'flex', gap: '2rem', alignItems: 'center' }}>
        <NavLink to="/upload" className={({isActive}) => isActive ? 'nav-active' : ''} style={{ textDecoration: 'none', color: 'inherit' }}>Upload</NavLink>
        <NavLink to={dashLink} className={({isActive}) => isActive ? 'nav-active' : ''} style={{ textDecoration: 'none', color: 'inherit' }}>Dashboard</NavLink>
        <NavLink to={mapLink} className={({isActive}) => isActive ? 'nav-active' : ''} style={{ textDecoration: 'none', color: 'inherit' }}>Heatmaps</NavLink>
        <NavLink to="/thermal" className={({isActive}) => isActive ? 'nav-active' : ''} style={{ textDecoration: 'none', color: 'inherit' }}>Thermal</NavLink>
        <NavLink to={reportLink} className={({isActive}) => isActive ? 'nav-active' : ''} style={{ textDecoration: 'none', color: 'inherit' }}>Report</NavLink>
        <button onClick={toggleDarkMode} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: '1.2rem' }}>🌓</button>
      </div>
    </nav>
  );
}

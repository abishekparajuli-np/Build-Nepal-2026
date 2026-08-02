import React, { useState } from 'react';
import { Routes, Route, useLocation } from 'react-router-dom';
import Navbar from './components/Navbar';
import Landing from './pages/Landing';
import FlightControl from './pages/FlightControl';
import Dashboard from './pages/Dashboard';
import MapView from './pages/MapView';
import ThermalDashboard from './pages/ThermalDashboard';
import ThermalStreamMonitor from './pages/ThermalStreamMonitor';
import Report from './pages/Report';

function App() {
  const location = useLocation();
  const [currentFieldId, setCurrentFieldId] = useState('demo-field-123');

  const showNavbar = location.pathname !== '/';

  return (
    <div className="app-container">
      {showNavbar && <Navbar />}
      <main style={{ minHeight: showNavbar ? 'calc(100vh - 70px)' : '100vh' }}>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/upload" element={<FlightControl />} />
          <Route path="/dashboard/:fieldId" element={<Dashboard />} />
          <Route path="/map/:fieldId" element={<MapView />} />
          <Route path="/thermal" element={<ThermalStreamMonitor />} />
          <Route path="/report/:fieldId" element={<Report />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;

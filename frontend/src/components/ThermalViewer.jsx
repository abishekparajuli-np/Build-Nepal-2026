import React, { useRef, useState, useEffect } from 'react';

export default function ThermalViewer({ palette }) {
  const canvasRef = useRef(null);
  const [tooltip, setTooltip] = useState({ show: false, x: 0, y: 0, temp: 0 });

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    
    // Draw placeholder mock thermal image
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const gradient = ctx.createLinearGradient(0, 0, canvas.width, canvas.height);
    
    if (palette === 'Iron') {
      gradient.addColorStop(0, "black");
      gradient.addColorStop(0.3, "purple");
      gradient.addColorStop(0.6, "orange");
      gradient.addColorStop(1, "yellow");
    } else if (palette === 'Jet') {
      gradient.addColorStop(0, "blue");
      gradient.addColorStop(0.5, "green");
      gradient.addColorStop(1, "red");
    } else { // Inferno
      gradient.addColorStop(0, "black");
      gradient.addColorStop(0.5, "red");
      gradient.addColorStop(1, "yellow");
    }

    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Draw mock hotspot bounding box
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.8)';
    ctx.lineWidth = 2;
    ctx.strokeRect(canvas.width * 0.6, canvas.height * 0.3, 100, 80);
    
  }, [palette]);

  const handleMouseMove = (e) => {
    const rect = canvasRef.current.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    
    // Mock temperature calculation based on position
    const temp = (25 + (x / rect.width) * 10).toFixed(1);
    
    setTooltip({ show: true, x: e.clientX, y: e.clientY - 40, temp });
  };

  return (
    <div style={{ flex: 1, position: 'relative', overflow: 'hidden', borderRadius: '8px' }}>
      <canvas 
        ref={canvasRef} 
        width={800} height={600} 
        style={{ width: '100%', height: '100%', cursor: 'crosshair', objectFit: 'cover' }}
        onMouseMove={handleMouseMove}
        onMouseLeave={() => setTooltip({ ...tooltip, show: false })}
      />
      {tooltip.show && (
        <div style={{
          position: 'fixed', left: tooltip.x, top: tooltip.y,
          background: 'rgba(0,0,0,0.8)', color: 'white', padding: '4px 8px',
          borderRadius: '4px', pointerEvents: 'none', zIndex: 1000,
          transform: 'translateX(-50%)'
        }}>
          {tooltip.temp}°C
        </div>
      )}
    </div>
  );
}

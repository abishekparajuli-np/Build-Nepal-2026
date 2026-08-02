import React, { useRef, useState, useEffect } from 'react';

export default function ThermalViewer({ palette, thermalImage, onROISelect, selectedROI }) {
  const canvasRef = useRef(null);
  const imageRef = useRef(null);
  const [tooltip, setTooltip] = useState({ show: false, x: 0, y: 0, temp: 0 });
  const [isDrawing, setIsDrawing] = useState(false);
  const [startPos, setStartPos] = useState(null);
  const [currentROI, setCurrentROI] = useState(null);

  // Load thermal image when provided
  useEffect(() => {
    if (thermalImage) {
      const img = new Image();
      img.onload = () => {
        imageRef.current = img;
        drawCanvas();
      };
      img.src = thermalImage;
    }
  }, [thermalImage, palette]);

  // Redraw when ROI changes
  useEffect(() => {
    if (imageRef.current) {
      drawCanvas();
    }
  }, [selectedROI, currentROI]);

  const drawCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (imageRef.current) {
      // Draw thermal image
      ctx.drawImage(imageRef.current, 0, 0, canvas.width, canvas.height);
    } else {
      // Draw placeholder gradient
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
      } else {
        gradient.addColorStop(0, "black");
        gradient.addColorStop(0.5, "red");
        gradient.addColorStop(1, "yellow");
      }

      ctx.fillStyle = gradient;
      ctx.fillRect(0, 0, canvas.width, canvas.height);
    }

    // Draw ROI overlay
    const roiToDraw = currentROI || selectedROI;
    if (roiToDraw && onROISelect) {
      const { x1, y1, x2, y2 } = roiToDraw;
      
      // Main ROI box
      ctx.strokeStyle = 'rgba(139, 92, 246, 0.9)';
      ctx.lineWidth = 2;
      ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);

      // Corner accents
      const cornerSize = 8;
      ctx.strokeStyle = 'rgba(139, 92, 246, 1)';
      ctx.lineWidth = 3;
      
      // Top-left
      ctx.beginPath();
      ctx.moveTo(x1, y1 + cornerSize);
      ctx.lineTo(x1, y1);
      ctx.lineTo(x1 + cornerSize, y1);
      ctx.stroke();

      // Top-right
      ctx.beginPath();
      ctx.moveTo(x2 - cornerSize, y1);
      ctx.lineTo(x2, y1);
      ctx.lineTo(x2, y1 + cornerSize);
      ctx.stroke();

      // Bottom-left
      ctx.beginPath();
      ctx.moveTo(x1, y2 - cornerSize);
      ctx.lineTo(x1, y2);
      ctx.lineTo(x1 + cornerSize, y2);
      ctx.stroke();

      // Bottom-right
      ctx.beginPath();
      ctx.moveTo(x2 - cornerSize, y2);
      ctx.lineTo(x2, y2);
      ctx.lineTo(x2, y2 - cornerSize);
      ctx.stroke();

      // Label
      ctx.fillStyle = 'rgba(139, 92, 246, 0.9)';
      ctx.font = 'bold 12px sans-serif';
      ctx.fillText('ROI', x1 + 5, Math.max(y1 - 5, 15));
    }
  };

  const handleMouseDown = (e) => {
    if (!onROISelect) return;
    const rect = canvasRef.current.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * canvasRef.current.width;
    const y = ((e.clientY - rect.top) / rect.height) * canvasRef.current.height;
    
    setIsDrawing(true);
    setStartPos({ x, y });
    setCurrentROI(null);
  };

  const handleMouseMove = (e) => {
    const rect = canvasRef.current.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * canvasRef.current.width;
    const y = ((e.clientY - rect.top) / rect.height) * canvasRef.current.height;
    
    // Show temperature tooltip
    const temp = (25 + (x / canvasRef.current.width) * 15).toFixed(1);
    setTooltip({ show: true, x: e.clientX, y: e.clientY - 40, temp });

    // Update ROI during drawing
    if (isDrawing && startPos && onROISelect) {
      setCurrentROI({
        x1: Math.min(startPos.x, x),
        y1: Math.min(startPos.y, y),
        x2: Math.max(startPos.x, x),
        y2: Math.max(startPos.y, y),
      });
    }
  };

  const handleMouseUp = (e) => {
    if (!isDrawing || !startPos || !onROISelect) return;
    
    const rect = canvasRef.current.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * canvasRef.current.width;
    const y = ((e.clientY - rect.top) / rect.height) * canvasRef.current.height;
    
    const roi = {
      x1: Math.min(startPos.x, x),
      y1: Math.min(startPos.y, y),
      x2: Math.max(startPos.x, x),
      y2: Math.max(startPos.y, y),
    };

    // Only set ROI if it's large enough
    if (Math.abs(roi.x2 - roi.x1) > 10 && Math.abs(roi.y2 - roi.y1) > 10) {
      onROISelect(roi);
    }
    
    setIsDrawing(false);
    setStartPos(null);
    setCurrentROI(null);
  };

  return (
    <div style={{ flex: 1, position: 'relative', overflow: 'hidden', borderRadius: '8px', background: '#1a1a1a' }}>
      <canvas 
        ref={canvasRef} 
        width={800} 
        height={600} 
        style={{ 
          width: '100%', 
          height: '100%', 
          cursor: onROISelect ? 'crosshair' : 'default', 
          objectFit: 'contain' 
        }}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={() => {
          setTooltip({ ...tooltip, show: false });
          if (isDrawing) {
            setIsDrawing(false);
            setStartPos(null);
            setCurrentROI(null);
          }
        }}
      />
      {tooltip.show && (
        <div style={{
          position: 'fixed', left: tooltip.x, top: tooltip.y,
          background: 'rgba(0,0,0,0.9)', color: 'white', padding: '5px 10px',
          borderRadius: '4px', pointerEvents: 'none', zIndex: 1000,
          transform: 'translateX(-50%)', fontSize: '0.85rem', fontWeight: 'bold',
          border: '1px solid rgba(139, 92, 246, 0.5)'
        }}>
          {tooltip.temp}°C
        </div>
      )}
    </div>
  );
}

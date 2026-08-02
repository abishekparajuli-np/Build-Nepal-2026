import React, { useState, useEffect, useRef, useCallback } from 'react';

export default function ThermalStreamMonitor() {
  const [streamId, setStreamId] = useState(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [isConnecting, setIsConnecting] = useState(false);
  const [streamUrl, setStreamUrl] = useState('http://admin:12345@172.18.0.60:8081/live.flv');
  const [config, setConfig] = useState({
    t_wet: 25.0,
    t_dry: 35.0
  });
  const [analysis, setAnalysis] = useState(null);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState(null);
  
  const statsIntervalRef = useRef(null);
  const streamIdRef = useRef(null);

  // Keep ref in sync with state
  useEffect(() => {
    streamIdRef.current = streamId;
  }, [streamId]);

  // Fetch current stats using ref to avoid stale closure
  const fetchStats = useCallback(async () => {
    const currentId = streamIdRef.current;
    if (!currentId) return;

    try {
      const response = await fetch(`http://localhost:5001/api/thermal-stream/${currentId}/stats`);
      if (response.ok) {
        const data = await response.json();
        setStats(data.stats);
        setAnalysis(data.latest);
      }
    } catch (err) {
      console.error('Stats fetch error:', err);
    }
  }, []);

  // Start thermal stream
  const startStream = async () => {
    try {
      setError(null);
      setIsConnecting(true);
      const response = await fetch('http://localhost:5001/api/thermal-stream/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          stream_url: streamUrl,
          t_min: 20.0,
          t_max: 45.0,
          ...config
        })
      });

      if (!response.ok) {
        throw new Error('Failed to connect to camera');
      }

      const data = await response.json();
      streamIdRef.current = data.stream_id;
      setStreamId(data.stream_id);
      setIsStreaming(true);
      setIsConnecting(false);

      // Start polling for stats
      statsIntervalRef.current = setInterval(fetchStats, 1000);
    } catch (err) {
      setError(err.message);
      setIsConnecting(false);
      console.error('Stream start error:', err);
    }
  };

  // Stop thermal stream
  const stopStream = async () => {
    const currentId = streamIdRef.current;
    if (!currentId) return;

    try {
      await fetch(`http://localhost:5001/api/thermal-stream/${currentId}/stop`, {
        method: 'POST'
      });
      
      streamIdRef.current = null;
      setIsStreaming(false);
      setStreamId(null);
      setAnalysis(null);
      setStats(null);

      if (statsIntervalRef.current) {
        clearInterval(statsIntervalRef.current);
      }
    } catch (err) {
      console.error('Stream stop error:', err);
    }
  };

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (statsIntervalRef.current) {
        clearInterval(statsIntervalRef.current);
      }
      if (streamIdRef.current) {
        stopStream();
      }
    };
  }, []);

  // Get stress info
  const getStressInfo = (cwsi) => {
    if (cwsi < 0.2) return { level: 'NO STRESS', color: '#52B788', action: 'Crop is healthy & well-watered', desc: 'Stomata fully open · Transpiration normal' };
    if (cwsi < 0.4) return { level: 'MILD STRESS', color: '#FFB703', action: 'Monitor closely', desc: 'Slight water deficit · Stomata partially open' };
    if (cwsi < 0.6) return { level: 'MODERATE STRESS', color: '#B76935', action: 'Irrigation recommended', desc: 'Canopy warming · Stomata closing' };
    if (cwsi < 0.8) return { level: 'HIGH STRESS', color: '#ef4444', action: 'Irrigate immediately', desc: 'Significant deficit · Yield at risk' };
    return { level: 'SEVERE STRESS', color: '#b91c1c', action: 'CRITICAL — Act now', desc: 'Stomata closed · Crop damage likely' };
  };

  const cwsi = analysis?.cwsi || 0;
  const stressInfo = getStressInfo(cwsi);
  const canopyTemp = analysis?.canopy_temp || 0;

  return (
    <div style={{ 
      minHeight: '100vh', 
      background: 'var(--bg-color)',
      color: 'var(--text-main)',
      padding: '2rem'
    }}>
      <div style={{ maxWidth: '1600px', margin: '0 auto' }}>
        {/* Header */}
        <div style={{ marginBottom: '2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <h1 style={{ 
              margin: 0, fontSize: '2.5rem', fontWeight: 'bold',
              background: 'linear-gradient(135deg, var(--color-forest), var(--color-meadow))',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
              backgroundClip: 'text'
            }}>
              🌡️ CWSI Thermal Monitor
            </h1>
            <p style={{ margin: '0.5rem 0 0 0', fontSize: '1.1rem', color: 'var(--color-terracotta)' }}>
              Real-time crop water stress monitoring system
            </p>
          </div>
          {isStreaming && (
            <button
              onClick={stopStream}
              className="btn btn-secondary"
              style={{
                background: 'rgba(239, 68, 68, 0.1)', 
                color: '#ef4444',
                borderColor: '#ef4444'
              }}
            >
              ⏹️ DISCONNECT
            </button>
          )}
        </div>

        {/* Connection Setup */}
        {!isStreaming && (
          <div className="glass-panel" style={{
            padding: '3rem'
          }}>
            <h2 style={{ marginBottom: '2rem', fontSize: '1.8rem', color: 'var(--color-forest)' }}>
              🎥 Camera Connection
            </h2>
            
            <div style={{ display: 'grid', gap: '2rem' }}>
              {/* Stream URL */}
              <div>
                <label style={{ display: 'block', marginBottom: '0.8rem', fontWeight: '600', fontSize: '1rem', color: 'var(--text-main)' }}>
                  Stream URL
                </label>
                <input
                  type="text"
                  value={streamUrl}
                  onChange={(e) => setStreamUrl(e.target.value)}
                  placeholder="http://admin:pass@172.18.0.60:8081/live.flv"
                  style={{
                    width: '100%', padding: '1rem 1.5rem', borderRadius: '12px',
                    border: '2px solid var(--color-meadow)', fontSize: '1rem',
                    background: 'white', color: 'var(--text-main)',
                    outline: 'none', transition: 'all 0.2s'
                  }}
                  onFocus={(e) => e.target.style.borderColor = 'var(--color-forest)'}
                  onBlur={(e) => e.target.style.borderColor = 'var(--color-meadow)'}
                />
                <p style={{ fontSize: '0.85rem', color: '#6b7280', marginTop: '0.5rem' }}>
                  Supports: HikVision (HTTP-FLV), FLIR (RTSP), USB cameras
                </p>
              </div>

              {/* Baseline Config */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                <div>
                  <label style={{ display: 'block', marginBottom: '0.8rem', fontWeight: '600', fontSize: '0.95rem', color: 'var(--text-main)' }}>
                    T<sub>wet</sub> - Healthy Baseline (°C)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    value={config.t_wet}
                    onChange={(e) => setConfig({...config, t_wet: parseFloat(e.target.value)})}
                    style={{
                      width: '100%', padding: '0.8rem 1rem', borderRadius: '12px',
                      border: '2px solid var(--color-meadow)', fontSize: '1.1rem',
                      background: 'white', color: 'var(--color-meadow)', fontWeight: 'bold',
                      outline: 'none'
                    }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', marginBottom: '0.8rem', fontWeight: '600', fontSize: '0.95rem', color: 'var(--text-main)' }}>
                    T<sub>dry</sub> - Stressed Baseline (°C)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    value={config.t_dry}
                    onChange={(e) => setConfig({...config, t_dry: parseFloat(e.target.value)})}
                    style={{
                      width: '100%', padding: '0.8rem 1rem', borderRadius: '12px',
                      border: '2px solid var(--color-terracotta)', fontSize: '1.1rem',
                      background: 'white', color: 'var(--color-terracotta)', fontWeight: 'bold',
                      outline: 'none'
                    }}
                  />
                </div>
              </div>

              {/* Error Message */}
              {error && (
                <div style={{ 
                  padding: '1rem 1.5rem', borderRadius: '12px', 
                  background: 'rgba(239, 68, 68, 0.1)',
                  border: '2px solid #ef4444', 
                  color: '#ef4444'
                }}>
                  ⚠️ {error}
                </div>
              )}

              {/* Connect Button */}
              <button
                onClick={startStream}
                disabled={isConnecting}
                className="btn btn-primary"
                style={{
                  padding: '1.2rem 2rem',
                  fontSize: '1.2rem',
                  cursor: isConnecting ? 'not-allowed' : 'pointer',
                  opacity: isConnecting ? 0.6 : 1
                }}
              >
                {isConnecting ? '🔄 CONNECTING...' : '🎥 START LIVE STREAM'}
              </button>
            </div>
          </div>
        )}

        {/* Live Monitor View */}
        {isStreaming && streamId && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 480px', gap: '2rem', alignItems: 'start' }}>
            {/* Video Feed */}
            <div className="glass-panel" style={{
              padding: '2rem'
            }}>
              {/* Video Header */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '1rem' }}>
                <h3 style={{ margin: 0, fontSize: '1.3rem', color: 'var(--color-forest)' }}>
                  📹 LIVE FEED
                </h3>
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <div style={{
                      width: '10px', height: '10px', borderRadius: '50%',
                      background: 'var(--color-meadow)',
                      boxShadow: '0 0 10px var(--color-meadow)',
                      animation: 'pulse 2s infinite'
                    }}></div>
                    <span style={{ fontSize: '0.9rem', color: 'var(--color-meadow)', fontWeight: 'bold' }}>
                      LIVE
                    </span>
                  </div>
                  <span style={{ fontSize: '0.9rem', color: '#6b7280' }}>
                    {stats?.fps?.toFixed(1) || 0} fps • #{stats?.frames_analyzed || 0}
                  </span>
                </div>
              </div>

              {/* Video Display */}
              <div style={{ 
                position: 'relative', background: '#000', borderRadius: '16px',
                overflow: 'hidden', aspectRatio: '16/9'
              }}>
                <img
                  key={streamId}
                  src={`http://localhost:5001/api/thermal-stream/${streamId}/video`}
                  alt="Live thermal stream"
                  style={{ width: '100%', height: '100%', objectFit: 'contain' }}
                  onError={(e) => {
                    console.error('Stream error:', e);
                    setError('Stream connection lost');
                  }}
                  onLoad={() => console.log('Stream loaded successfully')}
                />
              </div>
            </div>

            {/* CWSI Monitor Panel */}
            <div className="glass-panel" style={{
              padding: '2rem',
              position: 'sticky',
              top: '2rem'
            }}>
              {/* Panel Header */}
              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                paddingBottom: '1rem',
                borderBottom: '1px solid var(--color-meadow)',
                marginBottom: '1.5rem'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.7rem' }}>
                  <span style={{ 
                    fontSize: '1.2rem', fontWeight: 'bold',
                    background: 'linear-gradient(135deg, var(--color-forest), var(--color-meadow))',
                    WebkitBackgroundClip: 'text',
                    WebkitTextFillColor: 'transparent'
                  }}>
                    CWSI
                  </span>
                  <span style={{ fontSize: '1.1rem', color: 'var(--text-main)', fontWeight: '500' }}>
                    MONITOR
                  </span>
                </div>
                <span style={{ fontSize: '0.85rem', color: '#6b7280', fontWeight: '500' }}>
                  FRAME • {stats?.frames_analyzed || 0}
                </span>
              </div>

              {/* Stress Badge */}
              <div style={{
                background: 'rgba(255, 255, 255, 0.5)',
                borderRadius: '16px',
                padding: '1.5rem',
                marginBottom: '1.5rem',
                borderLeft: `4px solid ${stressInfo.color}`,
                boxShadow: 'var(--shadow-sm)'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '0.8rem' }}>
                  <div style={{
                    width: '12px', height: '12px', borderRadius: '50%',
                    background: stressInfo.color,
                    boxShadow: `0 0 15px ${stressInfo.color}`
                  }}></div>
                  <h3 style={{ 
                    margin: 0, fontSize: '1.5rem', fontWeight: 'bold',
                    color: stressInfo.color,
                    textTransform: 'uppercase',
                    letterSpacing: '0.5px'
                  }}>
                    {stressInfo.level}
                  </h3>
                </div>
                <p style={{ margin: '0 0 0.5rem 0', fontSize: '0.95rem', color: 'var(--text-main)' }}>
                  {stressInfo.action}
                </p>
                <p style={{ margin: 0, fontSize: '0.85rem', color: '#6b7280' }}>
                  {stressInfo.desc}
                </p>
              </div>

              {/* CWSI Index Display */}
              <div style={{ marginBottom: '1.5rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '1rem' }}>
                  <span style={{ fontSize: '0.85rem', color: '#6b7280', fontWeight: '600', textTransform: 'uppercase', letterSpacing: '1px' }}>
                    CWSI INDEX
                  </span>
                  <span style={{ fontSize: '0.85rem', color: 'var(--color-meadow)', fontWeight: '600' }}>
                    ↓ Improving
                  </span>
                </div>

                {/* Big CWSI Number */}
                <div style={{ display: 'flex', alignItems: 'baseline', gap: '2rem', marginBottom: '1rem' }}>
                  <div style={{ 
                    fontSize: '4rem', fontWeight: 'bold', 
                    color: stressInfo.color,
                    lineHeight: 1,
                    textShadow: `0 2px 8px ${stressInfo.color}33`
                  }}>
                    {cwsi.toFixed(4)}
                  </div>
                  <div style={{ fontSize: '0.85rem', color: '#6b7280', lineHeight: 1.6 }}>
                    <div>AVG <span style={{ color: 'var(--text-main)', fontWeight: '600' }}>{(stats?.avg_cwsi || 0).toFixed(4)}</span></div>
                    <div style={{ color: '#ef4444' }}>HI <span style={{ fontWeight: '600' }}>{(stats?.max_cwsi || 0).toFixed(4)}</span></div>
                    <div style={{ color: 'var(--color-meadow)' }}>LO <span style={{ fontWeight: '600' }}>{(stats?.min_cwsi || 0).toFixed(4)}</span></div>
                  </div>
                </div>

                {/* CWSI Progress Bar */}
                <div style={{ marginBottom: '0.5rem' }}>
                  <div style={{
                    height: '12px', borderRadius: '6px',
                    background: 'rgba(200, 200, 200, 0.3)',
                    border: '1px solid var(--color-meadow)',
                    position: 'relative',
                    overflow: 'hidden'
                  }}>
                    <div style={{
                      position: 'absolute',
                      height: '100%',
                      width: `${cwsi * 100}%`,
                      background: `linear-gradient(to right, 
                        var(--color-meadow) 0%, 
                        var(--color-gold) 33%, 
                        var(--color-terracotta) 66%, 
                        #b91c1c 100%)`,
                      transition: 'width 0.3s ease',
                      boxShadow: `0 0 20px ${stressInfo.color}66`
                    }}></div>
                    <div style={{
                      position: 'absolute',
                      left: `${cwsi * 100}%`,
                      top: '50%',
                      transform: 'translate(-50%, -50%)',
                      width: '16px',
                      height: '16px',
                      borderRadius: '50%',
                      background: 'white',
                      border: `3px solid ${stressInfo.color}`,
                      boxShadow: `0 0 15px ${stressInfo.color}`,
                      transition: 'left 0.3s ease'
                    }}></div>
                  </div>
                </div>

                {/* Scale Labels */}
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', color: '#6b7280' }}>
                  {[0, 0.2, 0.4, 0.6, 0.8, 1.0].map(val => (
                    <span key={val}>{val.toFixed(1)}</span>
                  ))}
                </div>
              </div>

              {/* Formula Section */}
              <div style={{
                background: 'rgba(255, 255, 255, 0.4)',
                borderRadius: '12px',
                padding: '1rem',
                marginBottom: '1.5rem',
                border: '1px solid var(--color-mint)'
              }}>
                <div style={{ fontSize: '0.75rem', color: '#6b7280', marginBottom: '0.5rem', fontWeight: '600', textTransform: 'uppercase', letterSpacing: '1px' }}>
                  FORMULA
                </div>
                <div style={{ fontSize: '0.85rem', color: '#6b7280', marginBottom: '0.5rem', fontFamily: 'monospace' }}>
                  CWSI = (T<sub>c</sub> - T<sub>w</sub>) / (T<sub>d</sub> - T<sub>w</sub>)
                </div>
                <div style={{ fontSize: '0.9rem', color: 'var(--color-gold)', fontFamily: 'monospace', fontWeight: '600' }}>
                  = ({canopyTemp.toFixed(1)} - {config.t_wet.toFixed(0)}) / ({config.t_dry.toFixed(0)} - {config.t_wet.toFixed(0)}) = {cwsi.toFixed(3)}
                </div>
              </div>

              {/* Temperature Stats */}
              <div style={{
                background: 'rgba(255, 255, 255, 0.4)',
                borderRadius: '12px',
                padding: '1rem',
                marginBottom: '1.5rem',
                border: '1px solid var(--color-mint)'
              }}>
                <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginBottom: '0.8rem', fontWeight: '600', textTransform: 'uppercase', letterSpacing: '1px' }}>
                  TEMPERATURE (°C)
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '70px repeat(4, 1fr)', gap: '0.5rem', fontSize: '0.75rem', color: '#6b7280', marginBottom: '0.5rem' }}>
                  <div></div>
                  <div style={{ fontWeight: '600' }}>MEAN</div>
                  <div style={{ fontWeight: '600' }}>MIN</div>
                  <div style={{ fontWeight: '600' }}>MAX</div>
                  <div style={{ fontWeight: '600' }}>STD</div>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '70px repeat(4, 1fr)', gap: '0.5rem', fontSize: '0.85rem', padding: '0.6rem 0', background: 'rgba(82, 183, 136, 0.15)', borderRadius: '8px', paddingLeft: '0.5rem' }}>
                  <div style={{ color: 'var(--color-forest)', fontWeight: 'bold' }}>Frame</div>
                  <div style={{ color: 'var(--text-main)', fontWeight: '600' }}>{canopyTemp.toFixed(1)}</div>
                  <div style={{ color: 'var(--color-meadow)', fontWeight: '600' }}>{(canopyTemp * 0.95).toFixed(1)}</div>
                  <div style={{ color: '#ef4444', fontWeight: '600' }}>{(canopyTemp * 1.05).toFixed(1)}</div>
                  <div style={{ color: '#6b7280' }}>1.5</div>
                </div>
              </div>

              {/* Baselines */}
              <div style={{
                background: 'rgba(255, 255, 255, 0.4)',
                borderRadius: '12px',
                padding: '1rem',
                marginBottom: '1.5rem',
                border: '1px solid var(--color-mint)'
              }}>
                <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginBottom: '0.8rem', fontWeight: '600', textTransform: 'uppercase', letterSpacing: '1px' }}>
                  BASELINES
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.7rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.7rem' }}>
                    <div style={{ width: '4px', height: '24px', background: 'var(--color-meadow)', borderRadius: '2px' }}></div>
                    <span style={{ fontSize: '0.9rem', color: 'var(--color-meadow)', fontWeight: '600' }}>
                      T<sub>w</sub> (wet / healthy) {config.t_wet.toFixed(1)}°C
                    </span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.7rem' }}>
                    <div style={{ width: '4px', height: '24px', background: 'var(--color-terracotta)', borderRadius: '2px' }}></div>
                    <span style={{ fontSize: '0.9rem', color: 'var(--color-terracotta)', fontWeight: '600' }}>
                      T<sub>d</sub> (dry / stressed) {config.t_dry.toFixed(1)}°C
                    </span>
                  </div>
                </div>
              </div>

              {/* Stress Scale Ladder */}
              <div style={{
                background: 'rgba(255, 255, 255, 0.4)',
                borderRadius: '12px',
                padding: '1rem',
                border: '1px solid var(--color-mint)'
              }}>
                <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginBottom: '0.8rem', fontWeight: '600', textTransform: 'uppercase', letterSpacing: '1px' }}>
                  STRESS SCALE
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                  {[
                    { name: 'No Stress', min: 0.0, max: 0.2, color: '#52B788' },
                    { name: 'Mild', min: 0.2, max: 0.4, color: '#FFB703' },
                    { name: 'Moderate', min: 0.4, max: 0.6, color: '#B76935' },
                    { name: 'High', min: 0.6, max: 0.8, color: '#ef4444' },
                    { name: 'Severe', min: 0.8, max: 1.0, color: '#b91c1c' },
                  ].map((level) => {
                    const active = cwsi >= level.min && (cwsi < level.max || (cwsi >= 0.8 && level.max === 1.0));
                    return (
                      <div
                        key={level.name}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          padding: '0.6rem 0.8rem',
                          borderRadius: '8px',
                          background: active ? 'rgba(82, 183, 136, 0.15)' : 'transparent',
                          border: active ? `1px solid ${level.color}` : '1px solid transparent',
                          transition: 'all 0.2s'
                        }}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem' }}>
                          <div style={{
                            width: '8px',
                            height: '8px',
                            borderRadius: '50%',
                            background: active ? level.color : '#6b7280',
                            boxShadow: active ? `0 0 10px ${level.color}` : 'none'
                          }}></div>
                          <span style={{
                            fontSize: '0.85rem',
                            color: active ? level.color : '#6b7280',
                            fontWeight: active ? 'bold' : 'normal'
                          }}>
                            {level.name}
                          </span>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem' }}>
                          <span style={{
                            fontSize: '0.75rem',
                            color: active ? level.color : '#6b7280'
                          }}>
                            {level.min.toFixed(1)}–{level.max.toFixed(1)}
                          </span>
                          {active && (
                            <span style={{ color: level.color, fontSize: '0.9rem' }}>◀</span>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Footer Note */}
              <div style={{
                marginTop: '1.5rem',
                padding: '0.8rem',
                background: 'rgba(255, 255, 255, 0.3)',
                borderRadius: '8px',
                fontSize: '0.75rem',
                color: '#6b7280',
                textAlign: 'center',
                border: '1px solid var(--color-mint)'
              }}>
                Draw box to select ROI · R reset · Q quit
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Pulsing Animation */}
      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; transform: scale(1); }
          50% { opacity: 0.7; transform: scale(1.1); }
        }
      `}</style>
    </div>
  );
}

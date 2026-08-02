import React, { useState, useRef } from 'react';
import ThermalViewer from '../components/ThermalViewer';
import CWSIGauge from '../components/CWSIGauge';
import ThermalStatsTable from '../components/ThermalStatsTable';
import StressLadder from '../components/StressLadder';
import { uploadThermal, getThermalAnalysis, triggerThermalAIDiagnosis } from '../utils/api';

export default function ThermalDashboard() {
  const [palette, setPalette] = useState('Iron');
  const [loading, setLoading] = useState(false);
  const [aiLoading, setAiLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [thermalData, setThermalData] = useState(null);
  const [selectedROI, setSelectedROI] = useState(null); // ROI selection state
  const [showInteractiveMode, setShowInteractiveMode] = useState(false);

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setLoading(true);
    try {
      const res = await uploadThermal(file);
      const sessId = res.data.session_id;
      setSessionId(sessId);

      // Poll for analysis results
      let attempts = 0;
      const interval = setInterval(async () => {
        attempts++;
        try {
          const data = await getThermalAnalysis(sessId);
          if (data && data.metrics) {
            setThermalData(data);
            setLoading(false);
            clearInterval(interval);
          }
        } catch (err) {
          if (attempts > 15) {
            setLoading(false);
            clearInterval(interval);
          }
        }
      }, 1000);
    } catch (err) {
      console.error("Thermal upload failed", err);
      setLoading(false);
    }
  };

  const handleRefreshAI = async () => {
    if (!sessionId) return;
    setAiLoading(true);
    try {
      const res = await triggerThermalAIDiagnosis(sessionId);
      if (res && res.ai_diagnosis) {
        setThermalData(prev => ({ ...prev, ai_diagnosis: res.ai_diagnosis }));
      }
    } catch (err) {
      console.error("AI diagnosis refresh failed", err);
    } finally {
      setAiLoading(false);
    }
  };

  const ai = thermalData?.ai_diagnosis || null;
  const metrics = thermalData?.metrics || null;

  const getRiskColor = (score) => {
    if (score <= 3) return 'var(--color-leaf-green, #4CAF50)';
    if (score <= 6) return 'var(--color-gold, #FFC107)';
    return 'var(--color-terracotta, #E53935)';
  };

  // Compute enhanced metrics from thermal data
  const getEnhancedMetrics = () => {
    if (!thermalData || !metrics) return null;

    const stress = thermalData.stress || {};
    const t_wet = 25.0;  // Default baseline values
    const t_dry = 35.0;
    const t_canopy = metrics.t_mean || 0;
    const cwsi = metrics.cwsi || 0;

    return {
      canopy_temp: t_canopy,
      cwsi: cwsi,
      t_wet,
      t_dry,
      stress_level: stress.level || 'UNKNOWN',
      stress_color: stress.color_rgb || [128, 128, 128],
      action: stress.action || 'Analyzing...',
      description: stress.description || '',
      irrigation_needed: stress.irrigation_needed || false,
      ig_index: metrics.ig_index || 0,
    };
  };

  const enhanced = getEnhancedMetrics();

  return (
    <div style={{ padding: '2rem', maxWidth: '1400px', margin: '0 auto' }}>
      {/* Header controls */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 style={{ color: 'var(--color-terracotta)', margin: 0 }}>🌡️ Thermal CWSI Monitor</h1>
          <p style={{ color: '#666', marginTop: '0.3rem' }}>Real-time canopy water stress analysis with interactive ROI selection</p>
        </div>

        <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', flexWrap: 'wrap' }}>
          <label className="glass-panel" style={{
            padding: '0.6rem 1.2rem', cursor: 'pointer', fontWeight: 'bold',
            background: 'var(--color-terracotta)', color: 'white', borderRadius: '8px'
          }}>
            {loading ? 'Processing...' : '📁 Upload Thermal'}
            <input type="file" accept="image/*,.tif,.tiff" onChange={handleFileUpload} style={{ display: 'none' }} disabled={loading} />
          </label>

          <a 
            href="/thermal/stream"
            className="glass-panel"
            style={{
              padding: '0.6rem 1.2rem', fontWeight: 'bold', textDecoration: 'none',
              background: '#8b5cf6', color: 'white', borderRadius: '8px',
              border: 'none', cursor: 'pointer', display: 'inline-block'
            }}
          >
            📹 Live Stream Mode
          </a>

          {thermalData && (
            <button 
              onClick={() => setShowInteractiveMode(!showInteractiveMode)}
              className="glass-panel"
              style={{
                padding: '0.6rem 1.2rem', fontWeight: 'bold', cursor: 'pointer',
                background: showInteractiveMode ? 'var(--color-terracotta)' : 'white',
                color: showInteractiveMode ? 'white' : 'var(--text-main)',
                border: 'none', borderRadius: '8px', transition: 'all 0.2s'
              }}
            >
              {showInteractiveMode ? '📊 Basic Mode' : '🎯 Interactive Mode'}
            </button>
          )}

          <div className="glass-panel" style={{ padding: '0.5rem', display: 'flex', gap: '0.5rem' }}>
            {['Inferno', 'Iron', 'Jet'].map(p => (
              <button 
                key={p} onClick={() => setPalette(p)}
                style={{
                  padding: '0.5rem 1rem', borderRadius: '8px', border: 'none', cursor: 'pointer',
                  background: palette === p ? 'var(--color-terracotta)' : 'transparent',
                  color: palette === p ? 'white' : 'var(--text-main)',
                  fontWeight: 'bold', transition: 'all 0.2s'
                }}
              >
                {p}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Interactive CWSI Monitor Mode */}
      {showInteractiveMode && thermalData && enhanced && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 380px', gap: '1.5rem', marginBottom: '2rem' }}>
          {/* Left: Thermal Image with ROI */}
          <div className="glass-panel" style={{ padding: '1rem' }}>
            <h3 style={{ marginBottom: '1rem', display: 'flex', justifyContent: 'space-between' }}>
              <span>🎯 Thermal Image - Draw ROI</span>
              {selectedROI && (
                <button 
                  onClick={() => setSelectedROI(null)}
                  style={{
                    padding: '0.3rem 0.8rem', borderRadius: '6px', border: '1px solid #ccc',
                    background: 'white', cursor: 'pointer', fontSize: '0.85rem', fontWeight: 'bold'
                  }}
                >
                  Reset ROI
                </button>
              )}
            </h3>
            <ThermalViewer 
              palette={palette} 
              thermalImage={thermalData.false_color_png}
              onROISelect={setSelectedROI}
              selectedROI={selectedROI}
            />
            <p style={{ fontSize: '0.85rem', color: '#666', marginTop: '0.5rem', fontStyle: 'italic' }}>
              Click and drag to select Region of Interest (ROI) for focused analysis
            </p>
          </div>

          {/* Right: CWSI Monitor Panel */}
          <div className="glass-panel" style={{ padding: '1.5rem', background: '#0f0f12', color: '#f0f0f5' }}>
            {/* Top Bar */}
            <div style={{ 
              background: '#1c1c21', padding: '0.8rem 1rem', borderRadius: '8px', marginBottom: '1rem',
              borderBottom: '1px solid #303038'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <span style={{ color: '#8b5cf6', fontWeight: 'bold' }}>CWSI</span>
                  <span style={{ color: '#f0f0f5' }}>MONITOR</span>
                </div>
                <span style={{ fontSize: '0.85rem', color: '#787887' }}>
                  {selectedROI ? 'ROI' : 'FRAME'} • {thermalData.hotspots_count || 0} hotspots
                </span>
              </div>
            </div>

            {/* Stress Badge */}
            <div style={{
              background: '#232328', padding: '1rem', borderRadius: '8px', marginBottom: '1rem',
              borderLeft: `4px solid rgb(${enhanced.stress_color.join(',')})`
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem' }}>
                <div style={{
                  width: '8px', height: '8px', borderRadius: '50%',
                  background: `rgb(${enhanced.stress_color.join(',')})`
                }}></div>
                <div style={{ flex: 1 }}>
                  <h4 style={{ 
                    margin: 0, fontSize: '1.1rem', fontWeight: 'bold',
                    color: `rgb(${enhanced.stress_color.join(',')})`
                  }}>
                    {enhanced.stress_level}
                  </h4>
                  <p style={{ margin: '0.2rem 0 0 0', fontSize: '0.85rem', color: '#787887' }}>
                    {enhanced.action}
                  </p>
                </div>
              </div>
              <p style={{ 
                margin: '0.8rem 0 0 0', fontSize: '0.8rem', color: '#46464e',
                paddingTop: '0.8rem', borderTop: '1px solid #303038'
              }}>
                {enhanced.description}
              </p>
            </div>

            {/* CWSI Gauge */}
            <CWSIGauge cwsi={enhanced.cwsi} stressColor={enhanced.stress_color} />

            {/* Formula Display */}
            <div style={{ 
              background: '#1c1c21', padding: '1rem', borderRadius: '8px', 
              marginTop: '1rem', marginBottom: '1rem',
              borderTop: '1px solid #303038'
            }}>
              <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '0.85rem', color: '#787887' }}>FORMULA</h4>
              <p style={{ margin: '0 0 0.5rem 0', fontSize: '0.85rem', color: '#46464e' }}>
                CWSI = (Tc - Tw) / (Td - Tw)
              </p>
              <p style={{ margin: 0, fontSize: '0.9rem', color: '#fbbf24', fontFamily: 'monospace' }}>
                = ({enhanced.canopy_temp.toFixed(1)} - {enhanced.t_wet.toFixed(0)}) / ({enhanced.t_dry.toFixed(0)} - {enhanced.t_wet.toFixed(0)}) = {enhanced.cwsi.toFixed(3)}
              </p>
            </div>

            {/* Temperature Stats Table */}
            <ThermalStatsTable 
              metrics={metrics}
              roiActive={selectedROI !== null}
            />

            {/* Baselines */}
            <div style={{ 
              background: '#1c1c21', padding: '1rem', borderRadius: '8px', 
              marginTop: '1rem', marginBottom: '1rem',
              borderTop: '1px solid #303038'
            }}>
              <h4 style={{ margin: '0 0 0.8rem 0', fontSize: '0.85rem', color: '#787887' }}>BASELINES</h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ width: '3px', height: '20px', background: 'rgb(34, 197, 94)' }}></div>
                  <span style={{ fontSize: '0.85rem', color: 'rgb(34, 197, 94)' }}>
                    Tw (wet / healthy)  {enhanced.t_wet.toFixed(1)}°C
                  </span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ width: '3px', height: '20px', background: 'rgb(239, 68, 68)' }}></div>
                  <span style={{ fontSize: '0.85rem', color: 'rgb(239, 68, 68)' }}>
                    Td (dry / stressed)  {enhanced.t_dry.toFixed(1)}°C
                  </span>
                </div>
              </div>
            </div>

            {/* Stress Scale Ladder */}
            <StressLadder currentCWSI={enhanced.cwsi} />

            {/* Footer */}
            <div style={{ 
              background: '#1c1c21', padding: '0.6rem 1rem', borderRadius: '8px', 
              marginTop: '1rem',
              borderTop: '1px solid #303038'
            }}>
              <p style={{ margin: 0, fontSize: '0.75rem', color: '#46464e' }}>
                Draw box to select ROI · Reset button to clear
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Standard View Mode (Original) */}
      {(!showInteractiveMode || !thermalData) && (
        <>
          {/* Main Viewers Grid */}
          <div style={{ display: 'flex', gap: '2rem', minHeight: '50vh', marginBottom: '2rem', flexWrap: 'wrap' }}>
            <div className="glass-panel" style={{ flex: 1, minWidth: '320px', padding: '1rem', display: 'flex', flexDirection: 'column' }}>
              <h3 style={{ marginBottom: '1rem', display: 'flex', justifyContent: 'space-between' }}>
                <span>RGB Reference / Raw Input</span>
                <span style={{ fontSize: '0.85rem', color: '#666' }}>Standard Camera</span>
              </h3>
              <div style={{ flex: 1, background: '#1a1a1a', borderRadius: '8px', display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden' }}>
                {thermalData?.false_color_png ? (
                  <img src={thermalData.false_color_png} alt="False color" style={{ width: '100%', height: '100%', objectFit: 'contain' }} />
                ) : (
                  <span style={{ color: '#888' }}>Upload a thermal or 16-bit TIFF image</span>
                )}
              </div>
            </div>
            
            <div className="glass-panel" style={{ flex: 1, minWidth: '320px', padding: '1rem', display: 'flex', flexDirection: 'column' }}>
              <h3 style={{ marginBottom: '1rem', display: 'flex', justifyContent: 'space-between' }}>
                <span>Thermal Colormap ({palette})</span>
                <span style={{ fontSize: '0.85rem', color: 'var(--color-terracotta)', fontWeight: 'bold' }}>
                  {thermalData?.hotspots_count || 0} Hotspots Detected
                </span>
              </h3>
              <ThermalViewer palette={palette} thermalImage={thermalData?.false_color_png} />
            </div>
          </div>
        </>
      )}

      {/* Metrics Row - Only show if thermal data exists */}
      {thermalData && metrics && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1.5rem', marginBottom: '2rem' }}>
          <div className="glass-panel" style={{ padding: '1.2rem' }}>
            <h4 style={{ margin: 0, color: '#666', fontSize: '0.9rem' }}>Mean Temperature</h4>
            <p style={{ fontSize: '2rem', fontWeight: 'bold', color: 'var(--color-terracotta)', margin: '0.4rem 0 0 0' }}>
              {metrics.t_mean?.toFixed(1) || 'N/A'}°C
            </p>
          </div>

          <div className="glass-panel" style={{ padding: '1.2rem' }}>
            <h4 style={{ margin: 0, color: '#666', fontSize: '0.9rem' }}>Max / Min Canopy Temp</h4>
            <p style={{ fontSize: '1.8rem', fontWeight: 'bold', color: '#333', margin: '0.4rem 0 0 0' }}>
              {metrics.t_max?.toFixed(1) || 'N/A'}°C / {metrics.t_min?.toFixed(1) || 'N/A'}°C
            </p>
          </div>

          <div className="glass-panel" style={{ padding: '1.2rem' }}>
            <h4 style={{ margin: 0, color: '#666', fontSize: '0.9rem' }}>CWSI (Stress Index)</h4>
            <p style={{ fontSize: '2rem', fontWeight: 'bold', color: 'var(--color-gold)', margin: '0.4rem 0 0 0' }}>
              {metrics.cwsi?.toFixed(2) || 'N/A'}
            </p>
          </div>

          <div className="glass-panel" style={{ padding: '1.2rem' }}>
            <h4 style={{ margin: 0, color: '#666', fontSize: '0.9rem' }}>Max Temp Diff (MTD)</h4>
            <p style={{ fontSize: '2rem', fontWeight: 'bold', color: '#666', margin: '0.4rem 0 0 0' }}>
              {metrics.mtd?.toFixed(1) || 'N/A'}°C
            </p>
          </div>
        </div>
      )}

      {/* Groq AI Diagnosis Panel - Only show if AI diagnosis exists */}
      {thermalData && ai && (
        <div className="glass-panel" style={{ padding: '2rem', borderLeft: `6px solid ${getRiskColor(ai.risk_score || 5)}` }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', flexWrap: 'wrap', gap: '0.5rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem' }}>
              <span style={{
                background: 'linear-gradient(135deg, #f39c12, #e67e22)',
                color: 'white', padding: '0.3rem 0.8rem', borderRadius: '20px',
                fontSize: '0.8rem', fontWeight: 'bold', letterSpacing: '0.5px'
              }}>
                AI Analysis: {ai.ai_provider || 'Groq LLaMA 3.3 70B'}
              </span>
              <h2 style={{ margin: 0, color: 'var(--color-terracotta)' }}>
                {ai.diagnosis_title || 'Agricultural AI Diagnosis'}
              </h2>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
              <span style={{
                background: getRiskColor(ai.risk_score || 5), color: 'white',
                padding: '0.4rem 1rem', borderRadius: '12px', fontWeight: 'bold'
              }}>
                Risk Score: {ai.risk_score || 5}/10
              </span>

              {sessionId && (
                <button 
                  onClick={handleRefreshAI} disabled={aiLoading}
                  style={{
                    padding: '0.5rem 1rem', borderRadius: '8px', border: '1px solid #ccc',
                    background: 'white', cursor: 'pointer', fontWeight: 'bold'
                  }}
                >
                  {aiLoading ? 'Analyzing...' : 'Re-analyze with Groq AI'}
                </button>
              )}
            </div>
          </div>

          <div style={{ marginBottom: '1.5rem' }}>
            <h4 style={{ color: '#444', marginBottom: '0.3rem' }}>Primary Cause</h4>
            <p style={{ fontSize: '1.1rem', fontWeight: '500', color: '#222', margin: 0 }}>
              {ai.primary_cause || 'Awaiting analysis...'}
            </p>
          </div>

          <div style={{ marginBottom: '1.5rem' }}>
            <h4 style={{ color: '#444', marginBottom: '0.3rem' }}>Detailed Canopy Analysis</h4>
            <p style={{ color: '#555', lineHeight: '1.6', margin: 0 }}>
              {ai.detailed_analysis || 'Analysis in progress...'}
            </p>
          </div>

          {ai.actionable_recommendations && ai.actionable_recommendations.length > 0 && (
            <div>
              <h4 style={{ color: '#444', marginBottom: '0.5rem' }}>Actionable Recommendations</h4>
              <ul style={{ paddingLeft: '1.2rem', margin: 0, color: '#333', lineHeight: '1.8' }}>
                {ai.actionable_recommendations.map((rec, idx) => (
                  <li key={idx} style={{ fontWeight: '500' }}>{rec}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Show message if no data yet */}
      {!thermalData && !loading && (
        <div className="glass-panel" style={{ padding: '3rem', textAlign: 'center' }}>
          <div style={{ fontSize: '3rem', marginBottom: '1rem', opacity: 0.3 }}>📷</div>
          <h3 style={{ color: '#666', marginBottom: '0.5rem' }}>No Thermal Data Yet</h3>
          <p style={{ color: '#999' }}>Upload a thermal image to begin analysis</p>
        </div>
      )}
    </div>
  );
}

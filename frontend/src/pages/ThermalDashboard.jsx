import React, { useState } from 'react';
import ThermalViewer from '../components/ThermalViewer';
import { uploadThermal, getThermalAnalysis, triggerThermalAIDiagnosis } from '../utils/api';

export default function ThermalDashboard() {
  const [palette, setPalette] = useState('Iron');
  const [loading, setLoading] = useState(false);
  const [aiLoading, setAiLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [thermalData, setThermalData] = useState({
    metrics: { t_min: 21.2, t_max: 33.8, t_mean: 28.5, cwsi: 0.42, mtd: 12.6 },
    hotspots_count: 3,
    ai_diagnosis: {
      stress_level: "moderate_stress",
      diagnosis_title: "Moderate Water Stress & Thermal Anomaly",
      primary_cause: "Partial stomatal restriction causing canopy temperature rise under solar load.",
      detailed_analysis: "CWSI of 0.42 indicates noticeable transpiration reduction. Maximum canopy temperature reached 33.8°C with 3 localized stress hotspots.",
      actionable_recommendations: [
        "Increase irrigation volume by 15-20% across flagged sub-plots.",
        "Conduct ground-truth leaf porometer or soil moisture checks.",
        "Inspect drip irrigation lines for physical micro-blockages."
      ],
      risk_score: 7,
      ai_provider: "Groq LLaMA-3.3-70B"
    }
  });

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

  const ai = thermalData.ai_diagnosis || {};
  const metrics = thermalData.metrics || {};

  const getRiskColor = (score) => {
    if (score <= 3) return 'var(--color-leaf-green, #4CAF50)';
    if (score <= 6) return 'var(--color-gold, #FFC107)';
    return 'var(--color-terracotta, #E53935)';
  };

  return (
    <div style={{ padding: '2rem', maxWidth: '1200px', margin: '0 auto' }}>
      {/* Header controls */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 style={{ color: 'var(--color-terracotta)', margin: 0 }}>Thermal Infrared & AI Analytics</h1>
          <p style={{ color: '#666', marginTop: '0.3rem' }}>Radiometric canopy temperature, CWSI index & Groq LLaMA AI diagnosis</p>
        </div>

        <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
          <label className="glass-panel" style={{
            padding: '0.6rem 1.2rem', cursor: 'pointer', fontWeight: 'bold',
            background: 'var(--color-terracotta)', color: 'white', borderRadius: '8px'
          }}>
            {loading ? 'Processing Thermal Image...' : '📷 Upload Thermal Image'}
            <input type="file" accept="image/*,.tif,.tiff" onChange={handleFileUpload} style={{ display: 'none' }} disabled={loading} />
          </label>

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

      {/* Main Viewers Grid */}
      <div style={{ display: 'flex', gap: '2rem', minHeight: '50vh', marginBottom: '2rem', flexWrap: 'wrap' }}>
        <div className="glass-panel" style={{ flex: 1, minWidth: '320px', padding: '1rem', display: 'flex', flexDirection: 'column' }}>
          <h3 style={{ marginBottom: '1rem', display: 'flex', justifyContent: 'space-between' }}>
            <span>RGB Reference / Raw Input</span>
            <span style={{ fontSize: '0.85rem', color: '#666' }}>Standard Camera</span>
          </h3>
          <div style={{ flex: 1, background: '#1a1a1a', borderRadius: '8px', display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden' }}>
            {thermalData.false_color_png ? (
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
              {thermalData.hotspots_count || 0} Hotspots Detected
            </span>
          </h3>
          <ThermalViewer palette={palette} />
        </div>
      </div>

      {/* Metrics Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1.5rem', marginBottom: '2rem' }}>
        <div className="glass-panel" style={{ padding: '1.2rem' }}>
          <h4 style={{ margin: 0, color: '#666', fontSize: '0.9rem' }}>Mean Temperature</h4>
          <p style={{ fontSize: '2rem', fontWeight: 'bold', color: 'var(--color-terracotta)', margin: '0.4rem 0 0 0' }}>
            {metrics.t_mean ?? 28.5}°C
          </p>
        </div>

        <div className="glass-panel" style={{ padding: '1.2rem' }}>
          <h4 style={{ margin: 0, color: '#666', fontSize: '0.9rem' }}>Max / Min Canopy Temp</h4>
          <p style={{ fontSize: '1.8rem', fontWeight: 'bold', color: '#333', margin: '0.4rem 0 0 0' }}>
            {metrics.t_max ?? 33.8}°C / {metrics.t_min ?? 21.2}°C
          </p>
        </div>

        <div className="glass-panel" style={{ padding: '1.2rem' }}>
          <h4 style={{ margin: 0, color: '#666', fontSize: '0.9rem' }}>CWSI (Stress Index)</h4>
          <p style={{ fontSize: '2rem', fontWeight: 'bold', color: 'var(--color-gold)', margin: '0.4rem 0 0 0' }}>
            {metrics.cwsi ?? 0.42}
          </p>
        </div>

        <div className="glass-panel" style={{ padding: '1.2rem' }}>
          <h4 style={{ margin: 0, color: '#666', fontSize: '0.9rem' }}>Max Temp Diff (MTD)</h4>
          <p style={{ fontSize: '2rem', fontWeight: 'bold', color: '#666', margin: '0.4rem 0 0 0' }}>
            {metrics.mtd ?? 12.6}°C
          </p>
        </div>
      </div>

      {/* Groq AI Diagnosis Panel */}
      <div className="glass-panel" style={{ padding: '2rem', borderLeft: `6px solid ${getRiskColor(ai.risk_score || 5)}` }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', flexWrap: 'wrap', gap: '0.5rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem' }}>
            <span style={{
              background: 'linear-gradient(135deg, #f39c12, #e67e22)',
              color: 'white', padding: '0.3rem 0.8rem', borderRadius: '20px',
              fontSize: '0.8rem', fontWeight: 'bold', letterSpacing: '0.5px'
            }}>
              ⚡ {ai.ai_provider || 'Groq LLaMA 3.3 70B AI'}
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
                {aiLoading ? 'Analyzing...' : '🔄 Re-analyze with Groq AI'}
              </button>
            )}
          </div>
        </div>

        <div style={{ marginBottom: '1.5rem' }}>
          <h4 style={{ color: '#444', marginBottom: '0.3rem' }}>Primary Cause</h4>
          <p style={{ fontSize: '1.1rem', fontWeight: '500', color: '#222', margin: 0 }}>
            {ai.primary_cause || 'Stomatal restriction under thermal load.'}
          </p>
        </div>

        <div style={{ marginBottom: '1.5rem' }}>
          <h4 style={{ color: '#444', marginBottom: '0.3rem' }}>Detailed Canopy Analysis</h4>
          <p style={{ color: '#555', lineHeight: '1.6', margin: 0 }}>
            {ai.detailed_analysis || 'Canopy temperature measurements indicate localized transpiration deficit.'}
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
    </div>
  );
}

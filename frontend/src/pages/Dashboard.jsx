import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import HealthSummaryCard from '../components/HealthSummaryCard';
import PointCloudViewerSimple from '../components/PointCloudViewerSimple';
import { getVariSummary, getVariPlotUrl, getVariCsvUrl, getVariPointcloudUrl } from '../utils/api';

function healthToScore(assessment) {
  if (!assessment) return 50;
  const a = assessment.toLowerCase();
  if (a.includes('healthy')) return 85;
  if (a.includes('moderate')) return 65;
  if (a.includes('stressed')) return 40;
  if (a.includes('critical')) return 15;
  return 50;
}

export default function Dashboard() {
  const { fieldId } = useParams();
  const navigate = useNavigate();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    const fetchData = async () => {
      try {
        const data = await getVariSummary(fieldId);
        if (!cancelled) { setSummary(data); setLoading(false); }
      } catch (err) {
        if (!cancelled) {
          setError('VARI results not available yet. Processing may still be running.');
          setLoading(false);
        }
      }
    };
    fetchData();
    return () => { cancelled = true; };
  }, [fieldId]);

  if (loading) {
    return (
      <div style={{ padding: '4rem', textAlign: 'center' }}>
        <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>⏳</div>
        <h2>Loading analysis results...</h2>
        <p style={{ color: '#888' }}>Session: {fieldId}</p>
      </div>
    );
  }

  const score = summary ? healthToScore(summary.health_assessment) : 50;
  const variPlotUrl = getVariPlotUrl(fieldId);
  const variCsvUrl = getVariCsvUrl(fieldId);
  const variPlyUrl = getVariPointcloudUrl(fieldId);

  return (
    <div style={{ padding: '2rem', maxWidth: '1200px', margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem', flexWrap: 'wrap', gap: '1rem' }}>
        <h1 style={{ color: 'var(--color-forest)' }}>Field Dashboard</h1>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <button className="btn btn-primary" onClick={() => navigate(`/map/${fieldId}`)}>View on Map</button>
          <button className="btn btn-secondary" onClick={() => navigate('/upload')}>New Upload</button>
        </div>
      </div>

      {error && (
        <div className="glass-panel" style={{ padding: '1.5rem', marginBottom: '2rem', borderLeft: '4px solid var(--color-gold)', background: 'rgba(255,183,3,0.08)' }}>
          ⚠️ {error}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '2rem' }}>
        <HealthSummaryCard score={score} />
        
        {/* Statistics from VARI summary */}
        <div className="glass-panel" style={{ padding: '2rem' }}>
          <h3>VARI Statistics</h3>
          {summary ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', marginTop: '1rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Frames Analyzed:</span> <strong>{summary.num_frames}</strong></div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Mean VARI:</span> <strong>{summary.overall_vari_mean?.toFixed(4)}</strong></div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>VARI Std Dev:</span> <strong>{summary.overall_vari_std?.toFixed(4)}</strong></div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>VARI Range:</span> <strong>{summary.overall_vari_min?.toFixed(4)} – {summary.overall_vari_max?.toFixed(4)}</strong></div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Avg Vegetation:</span> <strong>{(summary.avg_vegetation_ratio * 100)?.toFixed(1)}%</strong></div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Veg Range:</span> <strong>{(summary.min_vegetation_ratio * 100)?.toFixed(1)}% – {(summary.max_vegetation_ratio * 100)?.toFixed(1)}%</strong></div>
            </div>
          ) : (
            <p style={{ color: '#888', marginTop: '1rem' }}>No data available</p>
          )}
        </div>

        {/* Health Assessment */}
        <div className="glass-panel" style={{ padding: '2rem' }}>
          <h3>Health Assessment</h3>
          {summary ? (
            <div style={{ marginTop: '1rem' }}>
              <div style={{ 
                padding: '1.5rem', borderRadius: '12px', textAlign: 'center',
                background: score > 70 ? 'rgba(82,183,136,0.15)' : score > 40 ? 'rgba(255,183,3,0.15)' : 'rgba(183,105,53,0.15)',
                borderLeft: `4px solid ${score > 70 ? 'var(--color-meadow)' : score > 40 ? 'var(--color-gold)' : 'var(--color-terracotta)'}`,
              }}>
                <div style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>
                  {score > 70 ? '🌿' : score > 40 ? '⚠️' : '🔴'}
                </div>
                <p style={{ fontWeight: 'bold', fontSize: '1.1rem' }}>{summary.health_assessment}</p>
              </div>
            </div>
          ) : (
            <p style={{ color: '#888', marginTop: '1rem' }}>No assessment available</p>
          )}
        </div>
      </div>

      {/* VARI Trend Plot */}
      <div className="glass-panel" style={{ padding: '2rem', marginTop: '2rem' }}>
        <h3 style={{ marginBottom: '1rem' }}>VARI Trend Analysis</h3>
        <img 
          src={variPlotUrl} 
          alt="VARI Trend Plot" 
          style={{ width: '100%', borderRadius: '12px', background: '#fff' }}
          onError={(e) => { e.target.style.display = 'none'; }}
        />
      </div>

      {/* 3D Point Cloud Viewer */}
      <div className="glass-panel" style={{ padding: '2rem', marginTop: '2rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', flexWrap: 'wrap', gap: '1rem' }}>
          <h3 style={{ margin: 0 }}>🌍 3D Field Reconstruction</h3>
          <div style={{ fontSize: '0.9rem', color: '#666' }}>
            Drag to rotate • Scroll to zoom • Right-click to pan
          </div>
        </div>
        <PointCloudViewerSimple fieldId={fieldId} vari={true} />
        <p style={{ marginTop: '1rem', fontSize: '0.9rem', color: '#666' }}>
          VARI-colored 3D point cloud showing vegetation health distribution across the field.
          Red areas indicate stress, green areas show healthy vegetation.
        </p>
      </div>

      {/* Download Links */}
      <div className="glass-panel" style={{ padding: '2rem', marginTop: '2rem' }}>
        <h3 style={{ marginBottom: '1rem' }}>Downloads</h3>
        <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
          <a href={variCsvUrl} download className="btn btn-secondary" style={{ textDecoration: 'none' }}>
            📄 VARI Statistics CSV
          </a>
          <a href={variPlyUrl} download className="btn btn-secondary" style={{ textDecoration: 'none' }}>
            🎨 VARI Point Cloud (PLY)
          </a>
          <a href={`/api/field/${fieldId}/pointcloud`} download className="btn btn-secondary" style={{ textDecoration: 'none' }}>
            🏔️ Raw Point Cloud (PLY)
          </a>
        </div>
      </div>
    </div>
  );
}

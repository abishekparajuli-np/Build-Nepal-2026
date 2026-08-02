import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { getVariSummary, getVariPlotUrl, getVariCsvUrl } from '../utils/api';
import api from '../utils/api';
import './Report.css';

export default function Report() {
  const { fieldId } = useParams();
  const [summary, setSummary] = useState(null);
  const [csvData, setCsvData] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const data = await getVariSummary(fieldId);
        setSummary(data);
      } catch { /* ignore */ }

      try {
        const { data: csvText } = await api.get(`/video/${fieldId}/vari-csv`, { responseType: 'text' });
        const rows = csvText.trim().split('\n');
        if (rows.length > 1) {
          const headers = rows[0].split(',');
          const parsed = rows.slice(1).map(row => {
            const vals = row.split(',');
            const obj = {};
            headers.forEach((h, i) => { obj[h.trim()] = vals[i]?.trim(); });
            return obj;
          });
          setCsvData(parsed);
        }
      } catch { /* ignore */ }

      setLoading(false);
    };
    fetchData();
  }, [fieldId]);

  const handleExportPdf = () => {
    window.print();
  };

  const handleDownloadFarmerReport = () => {
    window.open(`/api/video/${fieldId}/report`, '_blank');
  };

  if (loading) {
    return (
      <div style={{ padding: '4rem', textAlign: 'center' }}>
        <div style={{ fontSize: '3rem' }}>⏳</div>
        <h2>Loading report...</h2>
      </div>
    );
  }

  const score = summary ? (
    summary.health_assessment?.toLowerCase().includes('healthy') ? 85 :
    summary.health_assessment?.toLowerCase().includes('moderate') ? 65 :
    summary.health_assessment?.toLowerCase().includes('stressed') ? 40 : 20
  ) : 0;

  return (
    <div className="report-container">
      <div className="report-header">
        <div>
          <h1>📋 Field Report</h1>
          <p className="report-subtitle">Comprehensive analysis summary for Session: <strong>{fieldId?.slice(0, 8)}...</strong></p>
        </div>
        <div style={{ display: 'flex', gap: '1rem' }}>
          <button className="btn btn-primary" onClick={handleDownloadFarmerReport}>
            📄 Download Farmer Report
          </button>
          <button className="btn btn-secondary" onClick={handleExportPdf}>
            🖨️ Print Web View
          </button>
        </div>
      </div>

      <div className="report-grid">
        {/* Executive Summary */}
        <div className="report-card">
          <h3>🌾 Executive Summary</h3>
          <p>
            This report presents the vegetation health analysis results derived
            from RGB drone video imagery. VARI (Visible Atmospherically Resistant Index) 
            was computed per-frame and aggregated across all analyzed frames.
          </p>
          <div className="stat-row">
            <div className="stat-box">
              <div className="stat-value">{score}</div>
              <div className="stat-label">Overall Score</div>
            </div>
            <div className="stat-box">
              <div className="stat-value">{summary?.num_frames || '—'}</div>
              <div className="stat-label">Frames Analyzed</div>
            </div>
            <div className="stat-box">
              <div className="stat-value">{summary ? `${(summary.avg_vegetation_ratio * 100).toFixed(0)}%` : '—'}</div>
              <div className="stat-label">Avg Vegetation</div>
            </div>
          </div>
        </div>

        {/* Health Assessment */}
        <div className="report-card">
          <h3>🌡️ Health Assessment</h3>
          {summary ? (
            <>
              <div style={{
                padding: '1.5rem', borderRadius: '12px', textAlign: 'center', marginTop: '1rem',
                background: score > 70 ? 'rgba(82,183,136,0.15)' : score > 40 ? 'rgba(255,183,3,0.15)' : 'rgba(183,105,53,0.15)',
                borderLeft: `4px solid ${score > 70 ? 'var(--color-meadow)' : score > 40 ? 'var(--color-gold)' : 'var(--color-terracotta)'}`,
              }}>
                <div style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>
                  {score > 70 ? '🌿' : score > 40 ? '⚠️' : '🔴'}
                </div>
                <p style={{ fontWeight: 'bold' }}>{summary.health_assessment}</p>
              </div>
              <div style={{ marginTop: '1rem', fontSize: '0.9rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', padding: '0.3rem 0' }}><span>Mean VARI:</span><strong>{summary.overall_vari_mean?.toFixed(4)}</strong></div>
                <div style={{ display: 'flex', justifyContent: 'space-between', padding: '0.3rem 0' }}><span>VARI Std Dev:</span><strong>{summary.overall_vari_std?.toFixed(4)}</strong></div>
                <div style={{ display: 'flex', justifyContent: 'space-between', padding: '0.3rem 0' }}><span>VARI Range:</span><strong>{summary.overall_vari_min?.toFixed(4)} – {summary.overall_vari_max?.toFixed(4)}</strong></div>
              </div>
            </>
          ) : (
            <p style={{ color: '#888', marginTop: '1rem' }}>No data — process a video first.</p>
          )}
        </div>
      </div>

      {/* VARI Trend Plot */}
      <div className="report-card" style={{ marginTop: '2rem' }}>
        <h3>📈 VARI Trend Analysis</h3>
        <img
          src={getVariPlotUrl(fieldId)}
          alt="VARI Trend"
          style={{ width: '100%', borderRadius: '8px', marginTop: '1rem', background: '#fff' }}
          onError={(e) => { e.target.style.display = 'none'; }}
        />
      </div>

      {/* Per-Frame Table */}
      <div className="report-card" style={{ marginTop: '2rem' }}>
        <h3>📊 Per-Frame Analysis</h3>
        {csvData.length > 0 ? (
          <div style={{ overflowX: 'auto', marginTop: '1rem' }}>
            <table className="report-table">
              <thead>
                <tr>
                  <th>Frame</th>
                  <th>Mean VARI</th>
                  <th>Median</th>
                  <th>Std Dev</th>
                  <th>Vegetation %</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {csvData.map((row, i) => {
                  const mean = parseFloat(row.mean || 0);
                  const vegRatio = parseFloat(row.vegetation_ratio || 0);
                  const status = mean > 0.2 ? 'Healthy' : mean > 0.1 ? 'Moderate' : mean > 0.05 ? 'Stressed' : 'Critical';
                  const statusColor = mean > 0.2 ? '#52b788' : mean > 0.1 ? '#ffb703' : mean > 0.05 ? '#e07a5f' : '#d62828';
                  return (
                    <tr key={i}>
                      <td>{row.frame_idx}</td>
                      <td>{mean.toFixed(4)}</td>
                      <td>{parseFloat(row.median || 0).toFixed(4)}</td>
                      <td>{parseFloat(row.std || 0).toFixed(4)}</td>
                      <td>{(vegRatio * 100).toFixed(1)}%</td>
                      <td><span style={{ color: statusColor, fontWeight: 'bold' }}>{status}</span></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <p style={{ color: '#888', marginTop: '1rem', fontStyle: 'italic' }}>Frame data will populate after processing completes.</p>
        )}
      </div>

      {/* Downloads */}
      <div className="report-card" style={{ marginTop: '2rem' }}>
        <h3>📥 Export Data</h3>
        <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', marginTop: '1rem' }}>
          <a href={getVariCsvUrl(fieldId)} download className="btn btn-secondary" style={{ textDecoration: 'none' }}>
            📄 Download CSV
          </a>
          <a href={`/api/field/${fieldId}/pointcloud`} download className="btn btn-secondary" style={{ textDecoration: 'none' }}>
            🏔️ Point Cloud (PLY)
          </a>
        </div>
      </div>
    </div>
  );
}

import React from 'react';
import './ZonePopup.css';

/**
 * ZonePopup — styled popup content for Leaflet zone click events.
 * Shows zone ID, health class badge, index value, disease label,
 * confidence bar, and recommended action.
 */
const ZonePopup = ({ zone }) => {
  if (!zone) return null;

  const {
    zone_id = 'Unknown',
    health_class = 'unknown',
    mean_index = 0,
    area_m2 = 0,
    status = null,
    confidence = 0,
    disease_label = null,
    recommended_action = null,
  } = zone;

  const classColors = {
    healthy: { bg: '#d8f3dc', text: '#2d6a4f', label: '🟢 Healthy' },
    moderate: { bg: '#fff3cd', text: '#856404', label: '🟡 Moderate' },
    stressed: { bg: '#f8d7da', text: '#721c24', label: '🔴 Stressed' },
    unknown: { bg: '#e2e3e5', text: '#383d41', label: '⚪ Unknown' },
  };

  const classStyle = classColors[health_class] || classColors.unknown;
  const confidencePercent = Math.round(confidence * 100);

  return (
    <div className="zone-popup">
      {/* Header with zone ID and health badge */}
      <div className="zone-popup-header">
        <span className="zone-id">Zone {zone_id}</span>
        <span
          className="health-badge"
          style={{ background: classStyle.bg, color: classStyle.text }}
        >
          {classStyle.label}
        </span>
      </div>

      {/* Stats row */}
      <div className="zone-popup-stats">
        <div className="popup-stat">
          <span className="popup-stat-label">Index Value</span>
          <span className="popup-stat-value">{mean_index.toFixed(3)}</span>
        </div>
        <div className="popup-stat">
          <span className="popup-stat-label">Area</span>
          <span className="popup-stat-value">{area_m2.toFixed(1)} m²</span>
        </div>
      </div>

      {/* Disease detection section (only if flagged) */}
      {status && status !== 'healthy' && (
        <div className="zone-popup-disease">
          <div className="disease-header">
            <span className="disease-icon">
              {status === 'disease' ? '🦠' : status === 'water_stress' ? '💧' : '⚠️'}
            </span>
            <span className="disease-status">
              {status === 'disease'
                ? `Disease: ${disease_label || 'Unidentified'}`
                : status === 'water_stress'
                  ? 'Water / Nutrient Stress'
                  : 'Possible Pest / Unknown'}
            </span>
          </div>

          {/* Confidence bar */}
          {confidence > 0 && (
            <div className="confidence-section">
              <span className="confidence-label">Confidence</span>
              <div className="confidence-bar-track">
                <div
                  className="confidence-bar-fill"
                  style={{
                    width: `${confidencePercent}%`,
                    background:
                      confidencePercent >= 70
                        ? 'linear-gradient(90deg, #52b788, #2d6a4f)'
                        : confidencePercent >= 40
                          ? 'linear-gradient(90deg, #ffb703, #fb8500)'
                          : 'linear-gradient(90deg, #e76f51, #d62828)',
                  }}
                />
              </div>
              <span className="confidence-value">{confidencePercent}%</span>
            </div>
          )}
        </div>
      )}

      {/* Recommended action */}
      {recommended_action && (
        <div className="zone-popup-action">
          <span className="action-icon">💡</span>
          <span className="action-text">{recommended_action}</span>
        </div>
      )}
    </div>
  );
};

export default ZonePopup;

import React, { useState } from 'react';
import { downloadReport } from '../utils/api';
import './ReportExportButton.css';

/**
 * ReportExportButton — triggers PDF report generation and download.
 */
const ReportExportButton = ({ fieldId }) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleExport = async () => {
    setLoading(true);
    setError(null);
    try {
      const blob = await downloadReport(fieldId);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `farmwatch-report-${fieldId}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Report export failed:', err);
      setError('Failed to generate report. Make sure processing is complete.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="report-export-wrapper">
      <button
        className="btn btn-primary report-export-btn"
        onClick={handleExport}
        disabled={loading}
      >
        {loading ? (
          <>
            <span className="spinner" />
            Generating...
          </>
        ) : (
          <>
            <span className="export-icon">📄</span>
            Export PDF Report
          </>
        )}
      </button>
      {error && <p className="export-error">{error}</p>}
    </div>
  );
};

export default ReportExportButton;

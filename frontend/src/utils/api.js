import axios from 'axios';

const api = axios.create({
  baseURL: '/api'
});

export const uploadFiles = (files) => {
  const formData = new FormData();
  files.forEach(f => formData.append('files', f));
  return api.post('/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } });
};

export const triggerProcessing = (sessionId) => api.post('/process', { session_id: sessionId });

export const getStatus = (jobId) => api.get(`/status/${jobId}`);

export const getIndexTif = (fieldId) =>
  api.get(`/field/${fieldId}/index.tif`, { responseType: 'arraybuffer' })
    .then(res => res.data);

export const getZonesGeoJSON = (fieldId) =>
  api.get(`/field/${fieldId}/zones.geojson`)
    .then(res => res.data);

export const getFieldStats = (fieldId) =>
  api.get(`/field/${fieldId}/stats`)
    .then(res => res.data);

export const downloadReport = (fieldId) =>
  api.get(`/field/${fieldId}/report`, { responseType: 'blob' })
    .then(res => res.data);

export const getPointcloud = (fieldId) =>
  api.get(`/field/${fieldId}/pointcloud`, { responseType: 'blob' })
    .then(res => res.data);

export const uploadThermal = (file) => {
  const formData = new FormData();
  formData.append('file', file);
  return api.post('/thermal/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } });
};

export const getThermalAnalysis = (sessionId) =>
  api.get(`/thermal/${sessionId}/analysis`)
    .then(res => res.data);

export const triggerThermalAIDiagnosis = (sessionId) =>
  api.post(`/thermal/${sessionId}/ai-diagnosis`)
    .then(res => res.data);

// =================== Video Analysis Pipeline API ===================

export const uploadVideo = (file) => {
  const formData = new FormData();
  formData.append('file', file);
  return api.post('/video/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } });
};

export const triggerVideoProcessing = (sessionId, mode = 'both') =>
  api.post('/video/process', { session_id: sessionId, mode });

export const getVariSummary = (sessionId) =>
  api.get(`/video/${sessionId}/vari-summary`)
    .then(res => res.data);

export const getVariCsvUrl = (sessionId) => `/api/video/${sessionId}/vari-csv`;

export const getVariPlotUrl = (sessionId) => `/api/video/${sessionId}/vari-plot`;

export const getVariPointcloudUrl = (sessionId) => `/api/video/${sessionId}/pointcloud-vari`;

export default api;

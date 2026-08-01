import React from 'react';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import GeoTIFFLayer from './GeoTIFFLayer';

export default function FieldMap({ indexType, opacity }) {
  const nepalCenter = [27.7, 85.3];

  return (
    <MapContainer center={nepalCenter} zoom={13} style={{ height: '100%', width: '100%', zIndex: 1 }}>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <GeoTIFFLayer indexType={indexType} opacity={opacity} />
      
      {/* Mock Zone Marker */}
      <Marker position={[27.7, 85.3]}>
        <Popup>
          <div style={{ fontFamily: 'Plus Jakarta Sans', minWidth: '200px' }}>
            <h4 style={{ margin: '0 0 10px 0', color: 'var(--color-forest)' }}>Zone 1</h4>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '5px' }}>
              <span>Status:</span>
              <span style={{ color: 'var(--color-meadow)', fontWeight: 'bold' }}>Healthy</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '5px' }}>
              <span>{indexType} Value:</span>
              <span>0.65</span>
            </div>
            <button className="btn btn-primary" style={{ width: '100%', padding: '0.5rem', marginTop: '10px' }}>View Details</button>
          </div>
        </Popup>
      </Marker>
    </MapContainer>
  );
}

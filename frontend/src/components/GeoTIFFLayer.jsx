import { useEffect, useRef } from 'react';
import { useMap } from 'react-leaflet';
import parseGeoRaster from 'georaster';
import GeoRasterLayer from 'georaster-layer-for-leaflet';
import { indexToColor } from '../utils/colorRamps';

export default function GeoTIFFLayer({ indexType, opacity }) {
  const map = useMap();
  const layerRef = useRef(null);

  useEffect(() => {
    // In a real app, this would fetch from the backend: `/api/field/demo/index/${indexType}`
    // Since we don't have a real GeoTIFF in this demo, we'll mock the layer behavior
    // If a real ArrayBuffer was fetched:
    /*
    fetch(`/api/data.tif`)
      .then(res => res.arrayBuffer())
      .then(buffer => parseGeoRaster(buffer))
      .then(georaster => {
        const layer = new GeoRasterLayer({
          georaster,
          opacity: opacity,
          pixelValuesToColorFn: (values) => indexToColor(values[0], indexType),
          resolution: 256
        });
        layer.addTo(map);
        map.fitBounds(layer.getBounds());
        layerRef.current = layer;
      });
    */
    
    return () => {
      if (layerRef.current) {
        map.removeLayer(layerRef.current);
      }
    };
  }, [map, indexType]); // re-run if indexType changes

  useEffect(() => {
    if (layerRef.current) {
      layerRef.current.setOpacity(opacity);
    }
  }, [opacity]);

  return null;
}

// Color ramp functions for index overlays

// A simple RdYlGn (Red-Yellow-Green) interpolation
export function indexToColor(value, indexType) {
  // Normalize value to 0-1 based on expected index ranges
  // This is a simplification; actual ranges depend on the index
  let normalized = Math.max(0, Math.min(1, (value + 1) / 2)); 
  
  if (indexType === 'VARI') {
    normalized = Math.max(0, Math.min(1, value * 2));
  }

  // RdYlGn interpolation
  let r, g, b;
  if (normalized < 0.5) {
    // Red to Yellow
    r = 255;
    g = Math.round(510 * normalized);
    b = 0;
  } else {
    // Yellow to Green
    r = Math.round(255 - 510 * (normalized - 0.5));
    g = 255;
    b = 0;
  }

  return `rgb(${r},${g},${b})`;
}

export const colorStops = [
  { value: 'Low', color: 'rgb(255,0,0)' },
  { value: 'Medium', color: 'rgb(255,255,0)' },
  { value: 'High', color: 'rgb(0,255,0)' }
];

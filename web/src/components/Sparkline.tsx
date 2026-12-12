import React from 'react';
import type { PricePoint } from '../types';

interface SparklineProps {
  data: PricePoint[];
  width?: number;
  height?: number;
}

export const Sparkline: React.FC<SparklineProps> = ({ data, width = 104, height = 28 }) => {
  if (!data || data.length < 2) {
    return <span className="text-xs text-slate-400 dark:text-zinc-600">—</span>;
  }

  const values = data.map((d) => d.price);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const pad = 3;

  const points = values.map((val, idx) => {
    const x = pad + (idx / (values.length - 1)) * (width - pad * 2);
    const y = height - pad - ((val - min) / range) * (height - pad * 2);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  const first = values[0];
  const last = values[values.length - 1];
  const strokeColor = last < first ? '#10b981' : last > first ? '#f59e0b' : '#7c5cff';

  return (
    <div className="inline-flex items-center gap-1.5" title={`90d range: $${min.toFixed(0)} – $${max.toFixed(0)}`}>
      <svg width={width} height={height} className="overflow-visible">
        <polyline
          fill="none"
          stroke={strokeColor}
          strokeWidth="1.75"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={points.join(' ')}
        />
      </svg>
    </div>
  );
};

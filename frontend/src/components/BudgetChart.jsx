import React, { useState } from 'react';

export default function BudgetChart({ breakdown, currency = "INR" }) {
  const [hoveredIdx, setHoveredIdx] = useState(null);

  if (!breakdown) return null;

  const data = [
    { label: 'Travel', value: breakdown.travel_allocation, color: 'var(--primary-cyan)', icon: '✈️' },
    { label: 'Stay Lodging', value: breakdown.stay_allocation, color: 'var(--primary-violet)', icon: '🏨' },
    { label: 'Food & Dining', value: breakdown.food_allocation, color: 'var(--accent-pink)', icon: '🍽️' },
    { label: 'Activities', value: breakdown.activities_allocation, color: 'var(--accent-orange)', icon: '🎟️' },
    { label: 'Buffer Reserve', value: breakdown.buffer_allocation, color: 'var(--text-secondary)', icon: '🛡️' }
  ].filter(item => item.value > 0);

  const total = data.reduce((acc, curr) => acc + curr.value, 0);

  // SVG parameters
  const size = 200;
  const strokeWidth = 24;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const center = size / 2;

  let accumulatedAngle = -90; // Start at the top

  const formattedValue = (val) => {
    return new Intl.NumberFormat('en-IN', { style: 'currency', currency }).format(val);
  };

  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '40px', justifyContent: 'center' }}>
      
      {/* SVG Donut */}
      <div style={{ position: 'relative', width: size, height: size }}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
          {data.map((item, idx) => {
            const percentage = item.value / total;
            const strokeDashoffset = circumference - percentage * circumference;
            const rotation = accumulatedAngle;
            accumulatedAngle += percentage * 360;

            const isHovered = hoveredIdx === idx;

            return (
              <circle
                key={item.label}
                cx={center}
                cy={center}
                r={radius}
                fill="transparent"
                stroke={item.color}
                strokeWidth={isHovered ? strokeWidth + 4 : strokeWidth}
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                transform={`rotate(${rotation} ${center} ${center})`}
                strokeLinecap="round"
                style={{
                  transition: 'stroke-width 0.25s ease, opacity 0.25s ease',
                  cursor: 'pointer',
                  opacity: hoveredIdx !== null && !isHovered ? 0.4 : 1,
                }}
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
              />
            );
          })}
        </svg>

        {/* Inner Label Overlay */}
        <div style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          pointerEvents: 'none'
        }}>
          {hoveredIdx !== null ? (
            <>
              <span style={{ fontSize: '24px' }}>{data[hoveredIdx].icon}</span>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)', fontWeight: 500, marginTop: '2px' }}>
                {data[hoveredIdx].label}
              </span>
              <span style={{ fontSize: '16px', fontWeight: 700, color: data[hoveredIdx].color, marginTop: '2px' }}>
                {Math.round((data[hoveredIdx].value / total) * 100)}%
              </span>
            </>
          ) : (
            <>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600, letterSpacing: '0.05em' }}>
                Total Budget
              </span>
              <span style={{ fontSize: '18px', fontWeight: 800, color: 'var(--text-primary)', marginTop: '4px' }}>
                {formattedValue(total)}
              </span>
            </>
          )}
        </div>
      </div>

      {/* Legend */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', minWidth: '220px', flex: 1 }}>
        {data.map((item, idx) => {
          const isHovered = hoveredIdx === idx;
          return (
            <div
              key={item.label}
              onMouseEnter={() => setHoveredIdx(idx)}
              onMouseLeave={() => setHoveredIdx(null)}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '8px 12px',
                borderRadius: '8px',
                background: isHovered ? 'rgba(255,255,255,0.03)' : 'transparent',
                border: isHovered ? '1px solid var(--glass-border)' : '1px solid transparent',
                cursor: 'pointer',
                transition: 'var(--transition-fast)',
                opacity: hoveredIdx !== null && !isHovered ? 0.5 : 1
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{
                  width: '10px',
                  height: '10px',
                  borderRadius: '50%',
                  backgroundColor: item.color,
                  boxShadow: `0 0 8px ${item.color}`
                }} />
                <span style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>{item.icon} {item.label}</span>
              </div>
              <span style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-primary)' }}>
                {formattedValue(item.value)}
              </span>
            </div>
          );
        })}
      </div>
      
    </div>
  );
}

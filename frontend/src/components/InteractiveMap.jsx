import React, { useState, useEffect } from 'react';

export default function InteractiveMap({ attractions = [], isIsland = false }) {
  const [hoveredNode, setHoveredNode] = useState(null);
  const [projectedCoords, setProjectedCoords] = useState([]);

  // Map settings
  const width = 500;
  const height = 300;
  const padding = 50;

  useEffect(() => {
    if (!attractions || attractions.length === 0) {
      setProjectedCoords([]);
      return;
    }

    // Extract lats & lngs
    const lats = attractions.map(a => a.lat);
    const lngs = attractions.map(a => a.lng);

    const minLat = Math.min(...lats);
    const maxLat = Math.max(...lats);
    const minLng = Math.min(...lngs);
    const maxLng = Math.max(...lngs);

    const latRange = maxLat - minLat;
    const lngRange = maxLng - minLng;

    // Project to 2D SVG canvas with padding boundaries
    const projected = attractions.map((attr, idx) => {
      let x, y;
      if (attractions.length === 1) {
        x = width / 2;
        y = height / 2;
      } else {
        // Project proportionally (flip Y since SVG origin is top-left)
        x = padding + ((attr.lng - minLng) / (lngRange || 1)) * (width - 2 * padding);
        y = height - padding - ((attr.lat - minLat) / (latRange || 1)) * (height - 2 * padding);
      }
      return {
        ...attr,
        x,
        y,
        sequence: idx + 1
      };
    });

    setProjectedCoords(projected);
  }, [attractions]);

  if (projectedCoords.length === 0) return null;

  // Build the SVG path connecting sequence nodes
  let pathD = '';
  if (projectedCoords.length > 1) {
    pathD = `M ${projectedCoords[0].x} ${projectedCoords[0].y} ` +
      projectedCoords.slice(1).map(c => `L ${c.x} ${c.y}`).join(' ');
  }

  return (
    <div style={{ position: 'relative', width: '100%', height: `${height}px`, background: 'rgba(0,0,0,0.3)', borderRadius: '12px', border: '1px solid var(--glass-border)', overflow: 'hidden' }}>
      
      {/* Dynamic Ambient Ocean grid / canvas backdrop */}
      <div style={{
        position: 'absolute',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundImage: 'radial-gradient(var(--glass-border) 1px, transparent 1px)',
        backgroundSize: '20px 20px',
        opacity: 0.3
      }} />

      {/* SVG rendering paths & nodes */}
      <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`} style={{ position: 'relative', zIndex: 1 }}>
        {/* Connection Paths */}
        {pathD && (
          <>
            <path
              d={pathD}
              fill="none"
              stroke={isIsland ? "var(--primary-cyan)" : "var(--primary-violet)"}
              strokeWidth="3"
              strokeDasharray={isIsland ? "8,6" : "0"}
              style={{ opacity: 0.6 }}
            />
            {/* Animated travel dash glow */}
            <path
              d={pathD}
              fill="none"
              stroke="url(#path-gradient)"
              strokeWidth="3.5"
              strokeDasharray="15 30"
              style={{
                strokeDashoffset: 45,
                animation: 'dashRun 4s linear infinite',
              }}
            />
          </>
        )}

        {/* Custom Gradients */}
        <defs>
          <linearGradient id="path-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="var(--primary-cyan)" />
            <stop offset="50%" stopColor="var(--primary-violet)" />
            <stop offset="100%" stopColor="var(--accent-pink)" />
          </linearGradient>
          <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="4" result="blur" />
            <feComposite in="SourceGraphic" in2="blur" operator="over" />
          </filter>
        </defs>

        {/* Attraction nodes */}
        {projectedCoords.map((c, idx) => {
          const isHovered = hoveredNode === idx;
          return (
            <g
              key={c.place_name || c.name}
              onMouseEnter={() => setHoveredNode(idx)}
              onMouseLeave={() => setHoveredNode(null)}
              style={{ cursor: 'pointer' }}
            >
              {/* Outer halo */}
              <circle
                cx={c.x}
                cy={c.y}
                r={isHovered ? 18 : 12}
                fill={isIsland ? "rgba(6, 182, 212, 0.15)" : "rgba(139, 92, 246, 0.15)"}
                stroke={isIsland ? "var(--primary-cyan)" : "var(--primary-violet)"}
                strokeWidth="1.5"
                style={{
                  transition: 'all 0.2s ease',
                  filter: isHovered ? 'url(#glow)' : 'none'
                }}
              />
              {/* Inner core */}
              <circle
                cx={c.x}
                cy={c.y}
                r={isHovered ? 8 : 6}
                fill={isIsland ? "var(--primary-cyan)" : "var(--primary-violet)"}
                style={{ transition: 'all 0.2s ease' }}
              />
              {/* Node sequence number */}
              <text
                x={c.x}
                y={c.y - 18}
                textAnchor="middle"
                fill="var(--text-primary)"
                fontSize="11"
                fontWeight="700"
                style={{
                  pointerEvents: 'none',
                  textShadow: '0 2px 4px rgba(0,0,0,0.8)'
                }}
              >
                {c.sequence}
              </text>
            </g>
          );
        })}
      </svg>

      {/* Dynamic Popover HUD */}
      {hoveredNode !== null && (
        <div style={{
          position: 'absolute',
          bottom: '12px',
          left: '12px',
          right: '12px',
          background: 'rgba(7, 10, 16, 0.85)',
          backdropFilter: 'blur(10px)',
          border: '1px solid var(--glass-border)',
          borderRadius: '8px',
          padding: '10px 14px',
          zIndex: 2,
          display: 'flex',
          flexDirection: 'column',
          pointerEvents: 'none'
        }}>
          <span style={{ fontSize: '10px', color: isIsland ? 'var(--primary-cyan)' : 'var(--primary-violet)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Stop {projectedCoords[hoveredNode].sequence} • {projectedCoords[hoveredNode].visit_duration || '2 hours'}
          </span>
          <span style={{ fontSize: '14px', fontWeight: 700, color: '#fff', marginTop: '2px' }}>
            {projectedCoords[hoveredNode].place_name || projectedCoords[hoveredNode].name}
          </span>
          {projectedCoords[hoveredNode].estimated_cost > 0 && (
            <span style={{ fontSize: '11px', color: 'var(--accent-orange)', fontWeight: 500, marginTop: '2px' }}>
              Est. Entry Cost: {projectedCoords[hoveredNode].estimated_cost} INR
            </span>
          )}
        </div>
      )}

      {/* Embedded CSS animation for dashes */}
      <style dangerouslySetInnerHTML={{__html: `
        @keyframes dashRun {
          to {
            stroke-dashoffset: -100;
          }
        }
      `}} />
    </div>
  );
}

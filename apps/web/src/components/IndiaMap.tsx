'use client';

import React, { useState } from 'react';
import { PlantRiskPrediction } from '@/lib/api';
import { Zap, AlertTriangle, ShieldCheck } from 'lucide-react';

interface IndiaMapProps {
  plants: PlantRiskPrediction[];
  selectedPlant: PlantRiskPrediction | null;
  onSelectPlant: (plant: PlantRiskPrediction) => void;
}

export function IndiaMap({ plants, selectedPlant, onSelectPlant }: IndiaMapProps) {
  const [hoveredPlant, setHoveredPlant] = useState<PlantRiskPrediction | null>(null);

  // Geographic bounds for projection onto SVG coordinate space
  // India approximate: Lat 8 to 35, Lon 68 to 92
  const minLon = 68.0;
  const maxLon = 92.0;
  const minLat = 8.0;
  const maxLat = 35.0;

  const svgWidth = 800;
  const svgHeight = 720;

  function project(lat: number, lon: number): { x: number; y: number } {
    const x = ((lon - minLon) / (maxLon - minLon)) * (svgWidth - 100) + 50;
    const y = svgHeight - (((lat - minLat) / (maxLat - minLat)) * (svgHeight - 100) + 50);
    return { x, y };
  }

  const getColor = (riskClass: string) => {
    switch (riskClass) {
      case 'CRITICAL':
        return '#EF4444';
      case 'HIGH':
        return '#F97316';
      case 'MEDIUM':
        return '#FBBF24';
      case 'LOW':
      default:
        return '#10B981';
    }
  };

  return (
    <div className="relative w-full h-[680px] glass-panel border border-white/10 rounded-2xl overflow-hidden bg-slate-950/80 flex items-center justify-center">
      {/* Background Map Grid & Outlines */}
      <svg
        viewBox={`0 0 ${svgWidth} ${svgHeight}`}
        className="w-full h-full select-none"
        style={{ filter: 'drop-shadow(0 0 40px rgba(6, 182, 212, 0.05))' }}
      >
        <defs>
          <radialGradient id="mapGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#0284C7" stopOpacity="0.08" />
            <stop offset="100%" stopColor="#0284C7" stopOpacity="0" />
          </radialGradient>
          <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="4" result="blur" />
            <feComposite in="SourceGraphic" in2="blur" operator="over" />
          </filter>
        </defs>

        {/* Backdrop Glow */}
        <circle cx={svgWidth / 2} cy={svgHeight / 2} r="320" fill="url(#mapGlow)" />

        {/* Latitude / Longitude Guide Grid */}
        <g stroke="rgba(255,255,255,0.04)" strokeDasharray="3 3">
          <line x1="50" y1="180" x2="750" y2="180" />
          <line x1="50" y1="360" x2="750" y2="360" />
          <line x1="50" y1="540" x2="750" y2="540" />
          <line x1="225" y1="50" x2="225" y2="670" />
          <line x1="400" y1="50" x2="400" y2="670" />
          <line x1="575" y1="50" x2="575" y2="670" />
        </g>

        {/* Abstract India Boundary Polyline */}
        <path
          d="M 300 80 L 370 70 L 440 90 L 510 130 L 490 190 L 590 220 L 720 220 L 730 290 L 680 340 L 620 310 L 580 360 L 540 450 L 480 560 L 410 650 L 370 630 L 320 540 L 260 480 L 220 400 L 160 360 L 140 310 L 180 260 L 240 230 L 280 140 Z"
          fill="rgba(15, 23, 42, 0.6)"
          stroke="rgba(56, 189, 248, 0.2)"
          strokeWidth="1.5"
          strokeLinejoin="round"
        />

        {/* Inter-state Coal Freight Corridors (Simulated Railway Lines) */}
        <g stroke="rgba(59, 130, 246, 0.15)" strokeWidth="1.5" strokeDasharray="4 2">
          {/* Northern Corridor */}
          <line x1="280" y1="180" x2="520" y2="320" />
          {/* Western Corridor */}
          <line x1="220" y1="380" x2="480" y2="340" />
          {/* Eastern Corridor */}
          <line x1="520" y1="320" x2="610" y2="340" />
          {/* Southern Corridor */}
          <line x1="480" y1="340" x2="380" y2="580" />
        </g>

        {/* Power Plant Nodes */}
        {plants.map((plant) => {
          const { x, y } = project(plant.latitude, plant.longitude);
          const color = getColor(plant.risk_class);
          const isSelected = selectedPlant?.plant_id === plant.plant_id;
          const isCritical = plant.risk_class === 'CRITICAL';
          const isHigh = plant.risk_class === 'HIGH';

          return (
            <g
              key={plant.plant_id}
              className="cursor-pointer transition-transform duration-200"
              onClick={() => onSelectPlant(plant)}
              onMouseEnter={() => setHoveredPlant(plant)}
              onMouseLeave={() => setHoveredPlant(null)}
            >
              {/* Pulsing ring for critical/high assets */}
              {(isCritical || isHigh) && (
                <circle
                  cx={x}
                  cy={y}
                  r={isCritical ? "16" : "12"}
                  fill="none"
                  stroke={color}
                  strokeWidth="1.5"
                  className="animate-ping opacity-60 origin-center"
                />
              )}

              {/* Selection Ring */}
              {isSelected && (
                <circle
                  cx={x}
                  cy={y}
                  r="14"
                  fill="none"
                  stroke="#38BDF8"
                  strokeWidth="2.5"
                  strokeDasharray="3 2"
                />
              )}

              {/* Node base */}
              <circle
                cx={x}
                cy={y}
                r={isSelected ? "8" : isCritical ? "7" : "5.5"}
                fill={color}
                stroke="#090D16"
                strokeWidth="2"
                filter={isCritical ? "url(#glow)" : undefined}
              />

              {/* Label for large/critical plants */}
              {(isCritical || isSelected) && (
                <text
                  x={x + 12}
                  y={y + 4}
                  fill="#F8FAFC"
                  fontSize="10"
                  fontFamily="JetBrains Mono"
                  fontWeight="600"
                  className="pointer-events-none drop-shadow"
                >
                  {plant.plant_name.split(' ')[0]} ({Math.round(plant.risk_probability * 100)}%)
                </text>
              )}
            </g>
          );
        })}
      </svg>

      {/* Floating Hover Tooltip */}
      {hoveredPlant && (
        <div
          className="absolute pointer-events-none z-30 glass-panel p-3 rounded-lg border border-white/20 shadow-xl bg-slate-900/95 flex flex-col gap-1 text-xs"
          style={{
            top: '24px',
            right: '24px',
            minWidth: '220px',
          }}
        >
          <div className="flex items-center justify-between">
            <span className="font-bold text-white">{hoveredPlant.plant_name}</span>
            <span
              className="text-[10px] px-1.5 py-0.5 rounded font-mono font-bold"
              style={{
                backgroundColor: `${getColor(hoveredPlant.risk_class)}20`,
                color: getColor(hoveredPlant.risk_class),
              }}
            >
              {hoveredPlant.risk_class}
            </span>
          </div>
          <p className="text-[11px] text-slate-400">{hoveredPlant.state} • {hoveredPlant.installed_capacity_mw} MW</p>
          <div className="flex items-center justify-between mt-1 pt-1 border-t border-white/10 text-[11px] mono">
            <span className="text-slate-400">7d Risk Prob:</span>
            <span className="font-bold text-white">{Math.round(hoveredPlant.risk_probability * 100)}%</span>
          </div>
          <div className="flex items-center justify-between text-[11px] mono">
            <span className="text-slate-400">Coal Buffer:</span>
            <span className="font-bold text-cyan-400">
              {hoveredPlant.features?.coal_stock_days ?? '21.5'} days
            </span>
          </div>
        </div>
      )}

      {/* Map Legend Overlay */}
      <div className="absolute bottom-4 left-4 glass-card p-3 rounded-xl border border-white/10 text-xs flex flex-col gap-2 bg-slate-950/90">
        <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">
          Risk Classification
        </span>
        <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-[11px]">
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-red-500 animate-pulse" />
            <span className="text-slate-300">Critical (&ge;80%)</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-orange-500" />
            <span className="text-slate-300">High (60-79%)</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-400" />
            <span className="text-slate-300">Medium (30-59%)</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
            <span className="text-slate-300">Low (&lt;30%)</span>
          </div>
        </div>
      </div>
    </div>
  );
}

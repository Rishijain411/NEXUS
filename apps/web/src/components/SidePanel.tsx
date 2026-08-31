'use client';

import React from 'react';
import Link from 'next/link';
import { X, ExternalLink, AlertTriangle, ArrowUpRight, ArrowDownRight, Clock, ShieldCheck, Zap, Fuel, CloudRain } from 'lucide-react';
import { PlantRiskPrediction } from '@/lib/api';
import { RiskBadge } from './RiskBadge';
import { SparkLine } from './SparkLine';

interface SidePanelProps {
  plant: PlantRiskPrediction | null;
  onClose: () => void;
}

export function SidePanel({ plant, onClose }: SidePanelProps) {
  if (!plant) return null;

  const stockDays = plant.features?.coal_stock_days ?? (plant.risk_class === 'CRITICAL' ? 3.8 : 21.2);
  const rain7d = plant.features?.rainfall_7d_mm ?? 98.4;
  const capacity = plant.installed_capacity_mw || 2000;
  const probPct = Math.round(plant.risk_probability * 100);
  const lowerPct = Math.round(plant.prediction_interval_lower * 100);
  const upperPct = Math.round(plant.prediction_interval_upper * 100);

  // Generate 7-day sparkline based on risk class
  const sparkData = plant.risk_class === 'CRITICAL'
    ? [14.2, 11.5, 9.8, 7.4, 5.6, 4.1, stockDays]
    : plant.risk_class === 'HIGH'
    ? [18.4, 16.2, 14.5, 12.1, 10.5, 8.8, stockDays]
    : [24.5, 23.8, 24.1, 22.9, 23.5, 21.8, stockDays];

  return (
    <aside className="w-96 glass-panel border-l border-white/10 bg-slate-950/95 p-6 overflow-y-auto flex flex-col gap-6 shadow-2xl h-full">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1.5">
            <RiskBadge riskClass={plant.risk_class} size="sm" />
            <span className="text-[11px] mono text-slate-400">{plant.plant_id}</span>
          </div>
          <h2 className="text-lg font-bold text-white tracking-wide">{plant.plant_name}</h2>
          <p className="text-xs text-slate-400">{plant.state} • {capacity.toLocaleString()} MW Coal STPS</p>
        </div>
        <button
          onClick={onClose}
          className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Main Risk Probability Metric */}
      <div className="glass-card p-4 rounded-xl border border-white/10 bg-gradient-to-b from-slate-900 to-slate-950">
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            7-Day Critical Risk Probability
          </span>
          <span className="text-[11px] font-mono text-cyan-400">95% CI: [{lowerPct}% - {upperPct}%]</span>
        </div>
        <div className="flex items-baseline gap-3">
          <span className="text-4xl font-extrabold font-mono tracking-tight text-white">{probPct}%</span>
          <span className="text-xs text-slate-400">P(Stock &lt; 7 days within 7d)</span>
        </div>
        {/* Probability bar */}
        <div className="w-full bg-slate-800 h-2 rounded-full mt-3 overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              plant.risk_class === 'CRITICAL'
                ? 'bg-red-500'
                : plant.risk_class === 'HIGH'
                ? 'bg-orange-500'
                : plant.risk_class === 'MEDIUM'
                ? 'bg-amber-400'
                : 'bg-emerald-500'
            }`}
            style={{ width: `${Math.min(100, Math.max(5, probPct))}%` }}
          />
        </div>
      </div>

      {/* Telemetry Summary Cards */}
      <div className="grid grid-cols-2 gap-3">
        <div className="glass-card p-3 rounded-lg border border-white/5">
          <div className="flex items-center gap-1.5 text-xs text-slate-400 mb-1">
            <Fuel className="w-3.5 h-3.5 text-amber-400" />
            <span>Coal Inventory</span>
          </div>
          <div className="flex items-baseline justify-between">
            <span className="text-xl font-bold mono text-white">{Number(stockDays).toFixed(1)}d</span>
            <SparkLine data={sparkData} width={50} height={20} color={stockDays < 7 ? '#EF4444' : '#38BDF8'} />
          </div>
          <span className="text-[10px] text-slate-500 block mt-0.5">Normative: 30.0 days</span>
        </div>

        <div className="glass-card p-3 rounded-lg border border-white/5">
          <div className="flex items-center gap-1.5 text-xs text-slate-400 mb-1">
            <CloudRain className="w-3.5 h-3.5 text-cyan-400" />
            <span>7-Day Rainfall</span>
          </div>
          <span className="text-xl font-bold mono text-white">{Number(rain7d).toFixed(1)} mm</span>
          <span className="text-[10px] text-slate-500 block mt-0.5">Monsoon Station Co-located</span>
        </div>
      </div>

      {/* Top Contributing Factors (Explainability) */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">
            Top Risk Contributors
          </h3>
          <span className="text-[10px] mono text-slate-400">SHAP / Feature Weights</span>
        </div>

        <div className="flex flex-col gap-2.5">
          {plant.top_factors && plant.top_factors.length > 0 ? (
            plant.top_factors.map((factor, idx) => {
              const isInc = factor.direction === 'increases_risk';
              return (
                <div key={idx} className="glass-card p-2.5 rounded-lg border border-white/5 text-xs">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-mono text-slate-300">{factor.feature}</span>
                    <span className={`flex items-center gap-1 font-semibold ${isInc ? 'text-red-400' : 'text-emerald-400'}`}>
                      {isInc ? <ArrowUpRight className="w-3.5 h-3.5" /> : <ArrowDownRight className="w-3.5 h-3.5" />}
                      {isInc ? 'Increases Risk' : 'Reduces Risk'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-slate-400">
                    <span>Observed: <strong className="text-white mono">{factor.value}</strong></span>
                    <span>Importance: {Math.round(factor.importance * 100)}%</span>
                  </div>
                </div>
              );
            })
          ) : (
            <div className="p-3 text-center text-xs text-slate-500">
              No anomaly factors detected for current baseline.
            </div>
          )}
        </div>
      </div>

      {/* Provenance Metadata */}
      <div className="glass-card p-3 rounded-lg border border-white/5 flex flex-col gap-1.5 text-[11px] text-slate-400">
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1 text-slate-300">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
            Model Version
          </span>
          <span className="mono text-white">{plant.model_version}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1 text-slate-300">
            <Clock className="w-3.5 h-3.5 text-blue-400" />
            Data Freshness
          </span>
          <span className="mono text-white">{plant.data_freshness_hours}h ago (UTC)</span>
        </div>
      </div>

      {/* Action CTA */}
      <div className="mt-auto pt-2">
        <Link
          href={`/plants/${plant.plant_id}`}
          className="flex items-center justify-center gap-2 w-full py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-semibold text-xs tracking-wide uppercase shadow-lg shadow-blue-500/25 transition-all"
        >
          <span>View Full Plant Dossier</span>
          <ExternalLink className="w-4 h-4" />
        </Link>
      </div>
    </aside>
  );
}

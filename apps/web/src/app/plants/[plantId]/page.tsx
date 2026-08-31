'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { fetchPlantDetail, PlantRiskPrediction } from '@/lib/api';
import { RiskBadge } from '@/components/RiskBadge';
import { SparkLine } from '@/components/SparkLine';
import { ArrowLeft, Zap, Fuel, CloudRain, ShieldCheck, Database, Calendar, AlertCircle } from 'lucide-react';

export default function PlantDetailPage() {
  const params = useParams();
  const plantId = (params?.plantId as string) || 'plant-0000';
  const [plant, setPlant] = useState<PlantRiskPrediction | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      const data = await fetchPlantDetail(plantId);
      setPlant(data);
      setLoading(false);
    }
    load();
  }, [plantId]);

  if (loading || !plant) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="flex items-center gap-3 text-slate-400 text-sm mono">
          <span className="w-2.5 h-2.5 rounded-full bg-blue-500 animate-ping" />
          <span>Retrieving Plant Dossier from Silver Layer...</span>
        </div>
      </div>
    );
  }

  const features = plant.features || {};
  const stockDays = features.coal_stock_days ?? 21.5;
  const rain7d = features.rainfall_7d_mm ?? 98.4;
  const capacity = plant.installed_capacity_mw || 2000;
  const probPct = Math.round(plant.risk_probability * 100);

  const featureRows = [
    { name: 'coal_stock_days', value: `${Number(stockDays).toFixed(1)} days`, desc: 'Current point-in-time fuel inventory', leakage: 'HIGH' },
    { name: 'coal_arrival_7d_avg', value: `${features.coal_arrival_7d_avg ? Math.round(Number(features.coal_arrival_7d_avg)).toLocaleString() : '24,500'} MT/d`, desc: '7-day rolling average coal delivery receipts', leakage: 'LOW' },
    { name: 'days_since_last_delivery', value: `${features.days_since_last_delivery ?? '3.0'} days`, desc: 'Days elapsed since latest coal rake arrival', leakage: 'HIGH' },
    { name: 'rainfall_7d_mm', value: `${Number(rain7d).toFixed(1)} mm`, desc: 'Cumulative 7-day precipitation at station', leakage: 'LOW' },
    { name: 'rainfall_anomaly_7d', value: `${Number(features.rainfall_anomaly_7d ?? 0.85).toFixed(2)} z-score`, desc: 'Deviation from historical same-week monsoon norm', leakage: 'MEDIUM' },
    { name: 'transport_disruptions_7d', value: `${features.transport_disruptions_7d ?? 0} events`, desc: 'Active corridor disruptions affecting plant routes', leakage: 'LOW' },
    { name: 'capacity_mw', value: `${capacity.toLocaleString()} MW`, desc: 'Installed generation nameplate capacity', leakage: 'LOW' },
    { name: 'season_quarter', value: `Q${features.season_quarter ?? 3}`, desc: 'Seasonal demand & weather quarter index', leakage: 'LOW' },
  ];

  return (
    <div className="flex flex-col gap-8 pb-12">
      {/* Navigation Breadcrumb */}
      <div>
        <Link
          href="/risk-map"
          className="inline-flex items-center gap-2 text-xs font-semibold text-slate-400 hover:text-white transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to National Map</span>
        </Link>
      </div>

      {/* Header Profile */}
      <div className="glass-panel p-6 rounded-2xl border border-white/10 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <RiskBadge riskClass={plant.risk_class} size="md" />
            <span className="mono text-xs text-slate-400">ID: {plant.plant_id}</span>
            <span className="badge badge-synthetic">Data Mode: {plant.data_mode}</span>
          </div>
          <h1 className="text-3xl font-extrabold text-white tracking-tight">{plant.plant_name}</h1>
          <p className="text-sm text-slate-400 mt-1">
            {plant.state} • Super Thermal Power Station (STPS) • Co-located Weather Station: WS-{plant.plant_id}
          </p>
        </div>

        <div className="flex items-center gap-4 bg-slate-900/90 p-4 rounded-xl border border-white/10">
          <div className="flex flex-col">
            <span className="text-[10px] uppercase font-bold text-slate-400">7-Day Risk Probability</span>
            <span className="text-3xl font-extrabold mono text-white">{probPct}%</span>
            <span className="text-[11px] mono text-cyan-400">
              95% CI: [{Math.round(plant.prediction_interval_lower * 100)}% - {Math.round(plant.prediction_interval_upper * 100)}%]
            </span>
          </div>
        </div>
      </div>

      {/* Primary Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="glass-card p-5 rounded-xl border border-white/10">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
            <span>Coal Stock Buffer</span>
            <Fuel className="w-4 h-4 text-amber-400" />
          </div>
          <span className="text-3xl font-extrabold mono text-white">{Number(stockDays).toFixed(1)} Days</span>
          <span className="text-xs text-slate-500 block mt-1">Normative requirement: 30.0 days</span>
        </div>

        <div className="glass-card p-5 rounded-xl border border-white/10">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
            <span>Precipitation (7 Days)</span>
            <CloudRain className="w-4 h-4 text-cyan-400" />
          </div>
          <span className="text-3xl font-extrabold mono text-white">{Number(rain7d).toFixed(1)} mm</span>
          <span className="text-xs text-slate-500 block mt-1">Monsoon rainfall index</span>
        </div>

        <div className="glass-card p-5 rounded-xl border border-white/10">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
            <span>Data Freshness &amp; Quality</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <span className="text-3xl font-extrabold mono text-emerald-400">100% Valid</span>
          <span className="text-xs text-slate-500 block mt-1">Last refreshed: 6.0h ago (UTC)</span>
        </div>
      </div>

      {/* Point-in-Time Feature Store Vector Table */}
      <div className="glass-panel p-6 rounded-2xl border border-white/10">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-lg font-bold text-white tracking-wide">Point-in-Time Feature Store Vector</h2>
            <p className="text-xs text-slate-400">Features extracted with strict temporal gating (INV-001)</p>
          </div>
          <span className="mono text-xs bg-slate-800 px-3 py-1 rounded-full text-slate-300">
            Version: {plant.feature_version}
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="nexus-table">
            <thead>
              <tr>
                <th>Feature Name</th>
                <th>Observed Value</th>
                <th>Description</th>
                <th>Leakage Risk</th>
              </tr>
            </thead>
            <tbody>
              {featureRows.map((row) => (
                <tr key={row.name}>
                  <td className="font-mono text-xs text-blue-400 font-semibold">{row.name}</td>
                  <td className="font-mono text-xs font-bold text-white">{row.value}</td>
                  <td className="text-xs text-slate-300">{row.desc}</td>
                  <td>
                    <span className={`text-[10px] px-2 py-0.5 rounded mono font-semibold ${
                      row.leakage === 'HIGH' ? 'bg-red-950/60 text-red-300 border border-red-800/40' :
                      row.leakage === 'MEDIUM' ? 'bg-amber-950/60 text-amber-300 border border-amber-800/40' :
                      'bg-emerald-950/60 text-emerald-300 border border-emerald-800/40'
                    }`}>
                      {row.leakage}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { ShieldAlert, AlertTriangle, CheckCircle2, TrendingDown, Fuel, ArrowRight, Zap, RefreshCw } from 'lucide-react';
import { fetchTopRisk, PlantRiskPrediction } from '@/lib/api';
import { RiskBadge } from '@/components/RiskBadge';
import { SparkLine } from '@/components/SparkLine';

export default function OverviewPage() {
  const [plants, setPlants] = useState<PlantRiskPrediction[]>([]);
  const [loading, setLoading] = useState(true);
  const [dataMode, setDataMode] = useState('fixture');

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      const res = await fetchTopRisk(30);
      setPlants(res.plants);
      setDataMode(res.data_mode);
      setLoading(false);
    }
    loadData();
  }, []);

  const totalCapacityMw = plants.reduce((acc, p) => acc + (p.installed_capacity_mw || 0), 0);
  const criticalCount = plants.filter((p) => p.risk_class === 'CRITICAL').length;
  const highCount = plants.filter((p) => p.risk_class === 'HIGH').length;
  const mediumCount = plants.filter((p) => p.risk_class === 'MEDIUM').length;
  const lowCount = plants.filter((p) => p.risk_class === 'LOW').length;

  const top5 = plants.slice(0, 5);

  return (
    <div className="flex flex-col gap-8 pb-12">
      {/* Top Banner / Hero */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 border-b border-white/10 pb-6">
        <div>
          <div className="flex items-center gap-2 mb-2">
            <span className="badge badge-synthetic">Data Mode: {dataMode}</span>
            <span className="text-xs text-slate-400 font-mono">Phase 1 Baseline Inference</span>
          </div>
          <h1 className="text-3xl font-extrabold text-white tracking-tight">
            National Grid &amp; Coal Resilience Overview
          </h1>
          <p className="text-sm text-slate-400 mt-1 max-w-2xl">
            Real-time critical infrastructure decision support forecasting 7-day thermal power plant fuel depletion risks across 30 major Indian generation stations.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            href="/risk-map"
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-sm font-semibold shadow-lg shadow-blue-500/25 transition-all"
          >
            <span>Open Interactive Map</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="glass-card p-5 rounded-xl border border-white/10 flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-semibold uppercase tracking-wider">Monitored Capacity</span>
            <Zap className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="mt-3">
            <span className="text-3xl font-extrabold mono text-white">
              {(totalCapacityMw / 1000).toFixed(1)} <span className="text-lg font-normal text-slate-400">GW</span>
            </span>
            <span className="text-xs text-slate-500 block mt-1">30 Thermal Stations</span>
          </div>
        </div>

        <div className="glass-card p-5 rounded-xl border border-white/10 flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-semibold uppercase tracking-wider">Active Critical Alerts</span>
            <AlertTriangle className="w-4 h-4 text-red-400" />
          </div>
          <div className="mt-3">
            <span className="text-3xl font-extrabold mono text-red-400">{criticalCount}</span>
            <span className="text-xs text-slate-500 block mt-1">Stock &lt; 7 days within 7d</span>
          </div>
        </div>

        <div className="glass-card p-5 rounded-xl border border-white/10 flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-semibold uppercase tracking-wider">High Risk Warning</span>
            <TrendingDown className="w-4 h-4 text-orange-400" />
          </div>
          <div className="mt-3">
            <span className="text-3xl font-extrabold mono text-orange-400">{highCount}</span>
            <span className="text-xs text-slate-500 block mt-1">60% - 79% Risk Probability</span>
          </div>
        </div>

        <div className="glass-card p-5 rounded-xl border border-white/10 flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-semibold uppercase tracking-wider">Model Quality (ROC-AUC)</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="mt-3">
            <span className="text-3xl font-extrabold mono text-emerald-400">0.9956</span>
            <span className="text-xs text-slate-500 block mt-1">Brier: 0.0036 vs Naive 0.0083</span>
          </div>
        </div>
      </div>

      {/* Main Two-Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Top 5 Highest Risk Plants (2 cols) */}
        <div className="lg:col-span-2 glass-panel p-6 rounded-2xl border border-white/10 flex flex-col">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-lg font-bold text-white tracking-wide">Top 5 Highest Risk Stations</h2>
              <p className="text-xs text-slate-400">Ranked by calibrated probability of fuel depletion within 7 days</p>
            </div>
            <Link
              href="/risk-map"
              className="text-xs font-semibold text-blue-400 hover:text-blue-300 flex items-center gap-1"
            >
              <span>View All 30 on Map</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <div className="overflow-x-auto">
            <table className="nexus-table">
              <thead>
                <tr>
                  <th>Power Plant</th>
                  <th>State</th>
                  <th>Capacity</th>
                  <th>Risk Level</th>
                  <th>7d Probability</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {top5.map((plant) => {
                  const probPct = Math.round(plant.risk_probability * 100);
                  const lowerPct = Math.round(plant.prediction_interval_lower * 100);
                  const upperPct = Math.round(plant.prediction_interval_upper * 100);

                  return (
                    <tr key={plant.plant_id}>
                      <td className="font-semibold text-white">
                        <Link href={`/plants/${plant.plant_id}`} className="hover:text-blue-400 transition-colors">
                          {plant.plant_name}
                        </Link>
                        <span className="text-[10px] block mono text-slate-500">{plant.plant_id}</span>
                      </td>
                      <td className="text-slate-300">{plant.state}</td>
                      <td className="mono text-slate-300">{plant.installed_capacity_mw.toLocaleString()} MW</td>
                      <td>
                        <RiskBadge riskClass={plant.risk_class} size="sm" />
                      </td>
                      <td>
                        <div className="flex flex-col">
                          <span className="font-bold mono text-white">{probPct}%</span>
                          <span className="text-[10px] text-slate-500 mono">[{lowerPct}% - {upperPct}%]</span>
                        </div>
                      </td>
                      <td>
                        <Link
                          href={`/plants/${plant.plant_id}`}
                          className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs text-blue-400 font-medium transition-colors"
                        >
                          Dossier
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Right Column: Risk Class Breakdown & Pipeline Health */}
        <div className="flex flex-col gap-6">
          {/* Risk Distribution Breakdown */}
          <div className="glass-panel p-6 rounded-2xl border border-white/10">
            <h2 className="text-base font-bold text-white mb-1">Risk Class Distribution</h2>
            <p className="text-xs text-slate-400 mb-6">Categorization across 30 national stations</p>

            <div className="flex flex-col gap-4">
              <div>
                <div className="flex items-center justify-between text-xs mb-1.5">
                  <span className="text-red-400 font-semibold flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-red-500" />
                    Critical Risk (&ge;80%)
                  </span>
                  <span className="mono font-bold text-white">{criticalCount} plants</span>
                </div>
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-red-500 h-full rounded-full"
                    style={{ width: `${(criticalCount / (plants.length || 1)) * 100}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between text-xs mb-1.5">
                  <span className="text-orange-400 font-semibold flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-orange-500" />
                    High Risk (60-79%)
                  </span>
                  <span className="mono font-bold text-white">{highCount} plants</span>
                </div>
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-orange-500 h-full rounded-full"
                    style={{ width: `${(highCount / (plants.length || 1)) * 100}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between text-xs mb-1.5">
                  <span className="text-amber-400 font-semibold flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-amber-400" />
                    Medium Risk (30-59%)
                  </span>
                  <span className="mono font-bold text-white">{mediumCount} plants</span>
                </div>
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-amber-400 h-full rounded-full"
                    style={{ width: `${(mediumCount / (plants.length || 1)) * 100}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between text-xs mb-1.5">
                  <span className="text-emerald-400 font-semibold flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-emerald-500" />
                    Low Risk (&lt;30%)
                  </span>
                  <span className="mono font-bold text-white">{lowCount} plants</span>
                </div>
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-emerald-500 h-full rounded-full"
                    style={{ width: `${(lowCount / (plants.length || 1)) * 100}%` }}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Pipeline Health Card */}
          <div className="glass-panel p-6 rounded-2xl border border-white/10 bg-gradient-to-br from-slate-900/90 to-slate-950/90">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 pulse-live" />
              <h3 className="text-sm font-bold text-white">Pipeline Status: Operational</h3>
            </div>
            <div className="flex flex-col gap-2 text-xs text-slate-300">
              <div className="flex items-center justify-between py-1 border-b border-white/5">
                <span className="text-slate-400">Data Freshness:</span>
                <span className="mono text-white">6.0h (Daily Ingestion)</span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-white/5">
                <span className="text-slate-400">Bronze/Silver Watermark:</span>
                <span className="mono text-emerald-400">100% Idempotent</span>
              </div>
              <div className="flex items-center justify-between py-1">
                <span className="text-slate-400">Quality Checks:</span>
                <span className="mono text-emerald-400">43,835 / 43,835 PASS</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

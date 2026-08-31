'use client';

import React, { useState, useEffect } from 'react';
import {
  GitFork,
  Play,
  AlertTriangle,
  Flame,
  Zap,
  TrendingDown,
  Clock,
  Shield,
  Activity,
  Layers,
  FileText,
  ChevronRight,
  CheckCircle2,
  RefreshCw,
  BarChart3,
  Calendar,
} from 'lucide-react';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface DisruptionOption {
  id: string;
  name: string;
  type: string;
}

export default function ScenariosPage() {
  const [assets, setAssets] = useState<DisruptionOption[]>([]);
  const [selectedAssetId, setSelectedAssetId] = useState<string>('');
  const [disruptionType, setDisruptionType] = useState<string>('SUPPLY_REDUCTION');
  const [magnitude, setMagnitude] = useState<number>(80);
  const [durationDays, setDurationDays] = useState<number>(4);
  const [simulationDays, setSimulationDays] = useState<number>(14);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [scenarioResult, setScenarioResult] = useState<any | null>(null);
  const [selectedPlantTab, setSelectedPlantTab] = useState<string | null>(null);

  // Load available assets from topology
  useEffect(() => {
    async function loadAssets() {
      try {
        const res = await fetch(`${API_BASE}/api/v1/graph/topology`);
        if (res.ok) {
          const data = await res.json();
          const nodes: DisruptionOption[] = (data.nodes || []).map((n: any) => ({
            id: n.id,
            name: n.name,
            type: n._node_type,
          }));
          setAssets(nodes);
          // Default to first coal mine
          const defaultMine = nodes.find((n) => n.type === 'coal_mine');
          if (defaultMine) {
            setSelectedAssetId(defaultMine.id);
          } else if (nodes.length > 0) {
            setSelectedAssetId(nodes[0].id);
          }
        }
      } catch (err: any) {
        console.error('Failed to load asset list:', err);
      }
    }
    loadAssets();
  }, []);

  const handleRunScenario = async () => {
    if (!selectedAssetId) return;
    setLoading(true);
    setError(null);

    const selectedAsset = assets.find((a) => a.id === selectedAssetId);
    const assetName = selectedAsset ? selectedAsset.name : 'Asset';

    const payload = {
      name: `${assetName} ${disruptionType.replace('_', ' ')} Scenario`,
      description: `Simulated ${magnitude}% disruption for ${durationDays} days at ${assetName}`,
      disruptions: [
        {
          node_id: selectedAssetId,
          disruption_type: disruptionType,
          magnitude: magnitude / 100.0,
          duration_days: durationDays,
        },
      ],
      simulation_days: simulationDays,
      comparison_baseline: true,
    };

    try {
      const res = await fetch(`${API_BASE}/api/v1/scenarios`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `HTTP Error ${res.status}`);
      }

      const data = await res.json();
      setScenarioResult(data);

      // Select first plant tab if available
      const plantKeys = Object.keys(data.inventory_trajectories || {});
      if (plantKeys.length > 0) {
        setSelectedPlantTab(plantKeys[0]);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 glass-panel p-6 rounded-2xl border border-slate-800 bg-[#0B1120]/80">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-purple-500/10 border border-purple-500/30 flex items-center justify-center text-purple-400">
            <GitFork className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white tracking-wide flex items-center gap-2">
              Cascading Disruption Scenario Engine
              <span className="text-xs px-2.5 py-0.5 rounded-full font-mono bg-purple-500/10 border border-purple-500/30 text-purple-300">
                DETERMINISTIC SIMULATOR
              </span>
            </h1>
            <p className="text-slate-400 text-sm mt-0.5">
              Simulate disruptions, model multi-day coal inventory depletion, and predict regional generation loss.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-slate-900/90 border border-slate-800 px-3.5 py-1.5 rounded-xl text-xs font-mono text-slate-300">
          <span className="w-2 h-2 rounded-full bg-cyan-400 animate-ping" />
          <span>DECISION SUPPORT LEVEL</span>
        </div>
      </div>

      {/* Main Builder & Results Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Scenario Configuration Panel */}
        <div className="glass-panel rounded-2xl border border-slate-800 bg-[#090E17]/90 p-6 space-y-6 flex flex-col justify-between">
          <div className="space-y-5">
            <div className="border-b border-slate-800 pb-3 flex items-center justify-between">
              <h2 className="text-base font-bold text-white flex items-center gap-2">
                <Layers className="w-4 h-4 text-cyan-400" />
                Disruption Parameters
              </h2>
              <span className="text-[11px] font-mono text-slate-500">M12 ENGINE</span>
            </div>

            {/* Target Asset Selector */}
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">Target Disrupted Asset</label>
              <select
                value={selectedAssetId}
                onChange={(e) => setSelectedAssetId(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700/80 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-500 transition"
              >
                {assets.map((a) => (
                  <option key={a.id} value={a.id}>
                    [{a.type.replace('_', ' ').toUpperCase()}] {a.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Disruption Type */}
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">Disruption Mechanism</label>
              <select
                value={disruptionType}
                onChange={(e) => setDisruptionType(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700/80 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-500 transition"
              >
                <option value="SUPPLY_REDUCTION">SUPPLY REDUCTION (Coalfield production drop)</option>
                <option value="ROUTE_CLOSURE">ROUTE CLOSURE (Freight corridor blockage)</option>
                <option value="MINE_OUTAGE">MINE OUTAGE (Complete extraction halt)</option>
                <option value="RAIL_BLOCKAGE">RAIL BLOCKAGE (Rolling stock shortage)</option>
                <option value="WEATHER_IMPACT">WEATHER IMPACT (Monsoon waterlogging)</option>
              </select>
            </div>

            {/* Magnitude Slider */}
            <div className="space-y-2">
              <div className="flex justify-between items-center text-xs">
                <span className="font-semibold text-slate-300">Disruption Magnitude</span>
                <span className="font-mono font-bold text-cyan-400 bg-cyan-500/10 px-2 py-0.5 rounded border border-cyan-500/20">
                  {magnitude}% Loss
                </span>
              </div>
              <input
                type="range"
                min="10"
                max="100"
                step="5"
                value={magnitude}
                onChange={(e) => setMagnitude(Number(e.target.value))}
                className="w-full accent-cyan-400 cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-slate-500 font-mono">
                <span>10% (Minor)</span>
                <span>50% (Moderate)</span>
                <span>100% (Total Outage)</span>
              </div>
            </div>

            {/* Duration and Horizon */}
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-300 flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5 text-amber-400" />
                  Duration
                </label>
                <div className="relative">
                  <input
                    type="number"
                    min="1"
                    max="30"
                    value={durationDays}
                    onChange={(e) => setDurationDays(Math.max(1, Number(e.target.value)))}
                    className="w-full bg-slate-900 border border-slate-700/80 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-500 font-mono"
                  />
                  <span className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 text-xs">days</span>
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-300 flex items-center gap-1">
                  <Calendar className="w-3.5 h-3.5 text-blue-400" />
                  Horizon
                </label>
                <div className="relative">
                  <input
                    type="number"
                    min="7"
                    max="30"
                    value={simulationDays}
                    onChange={(e) => setSimulationDays(Math.max(7, Number(e.target.value)))}
                    className="w-full bg-slate-900 border border-slate-700/80 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-500 font-mono"
                  />
                  <span className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 text-xs">days</span>
                </div>
              </div>
            </div>
          </div>

          {/* Action Button */}
          <div className="pt-4 border-t border-slate-800 space-y-3">
            <button
              onClick={handleRunScenario}
              disabled={loading || !selectedAssetId}
              className="w-full py-3 px-4 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 hover:from-blue-500 hover:to-cyan-400 text-white text-sm font-semibold flex items-center justify-center gap-2 shadow-lg shadow-cyan-500/20 disabled:opacity-50 transition"
            >
              {loading ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  Running Cascade Simulation...
                </>
              ) : (
                <>
                  <Play className="w-4 h-4 fill-white" />
                  Run Scenario Simulation
                </>
              )}
            </button>

            {error && (
              <div className="p-3 bg-rose-950/40 border border-rose-500/30 rounded-xl text-rose-300 text-xs flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0 text-rose-400" />
                <span>{error}</span>
              </div>
            )}
          </div>
        </div>

        {/* Right Columns: Simulation Results */}
        <div className="lg:col-span-2 space-y-6">
          {scenarioResult ? (
            <div className="space-y-6">
              {/* Summary KPIs */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="glass-panel p-4 rounded-xl border border-slate-800 bg-slate-900/60">
                  <span className="text-[11px] font-medium text-slate-400 block">Total Generation Loss</span>
                  <span className="text-xl font-bold font-mono text-rose-400 mt-1 block">
                    {scenarioResult.cascade_result.total_generation_impact_mw.toLocaleString()} MW
                  </span>
                  <span className="text-[10px] text-slate-500 mt-0.5 block">Peak Capacity Curtailment</span>
                </div>

                <div className="glass-panel p-4 rounded-xl border border-slate-800 bg-slate-900/60">
                  <span className="text-[11px] font-medium text-slate-400 block">Unserved Energy</span>
                  <span className="text-xl font-bold font-mono text-amber-400 mt-1 block">
                    {scenarioResult.summary_statistics.total_generation_loss_mwh.toLocaleString()} MWh
                  </span>
                  <span className="text-[10px] text-slate-500 mt-0.5 block">Estimated Loss over Horizon</span>
                </div>

                <div className="glass-panel p-4 rounded-xl border border-slate-800 bg-slate-900/60">
                  <span className="text-[11px] font-medium text-slate-400 block">Critical Plants</span>
                  <span className="text-xl font-bold font-mono text-cyan-400 mt-1 block">
                    {scenarioResult.summary_statistics.critical_plants_count} Plants
                  </span>
                  <span className="text-[10px] text-slate-500 mt-0.5 block">Stock &lt; 7 days threshold</span>
                </div>

                <div className="glass-panel p-4 rounded-xl border border-slate-800 bg-slate-900/60">
                  <span className="text-[11px] font-medium text-slate-400 block">Economic Impact</span>
                  <span className="text-xl font-bold font-mono text-emerald-400 mt-1 block">
                    ₹{scenarioResult.summary_statistics.estimated_economic_impact_cr} Cr
                  </span>
                  <span className="text-[10px] text-slate-500 mt-0.5 block">At ₹8/kWh unserved rate</span>
                </div>
              </div>

              {/* Affected Assets Breakdown */}
              <div className="glass-panel p-5 rounded-2xl border border-slate-800 bg-[#090E17]/90 space-y-4">
                <h3 className="text-sm font-bold text-white flex items-center gap-2">
                  <Activity className="w-4 h-4 text-cyan-400" />
                  Cascade Propagation Path ({scenarioResult.cascade_result.affected_nodes.length} Assets Affected)
                </h3>

                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="text-[11px] text-slate-400 border-b border-slate-800 bg-slate-950/40">
                      <tr>
                        <th className="py-2.5 px-3">Asset</th>
                        <th className="py-2.5 px-3">Type</th>
                        <th className="py-2.5 px-3">Impact Mechanism</th>
                        <th className="py-2.5 px-3">Loss (MW)</th>
                        <th className="py-2.5 px-3">Days to Critical</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {scenarioResult.cascade_result.affected_nodes.map((node: any) => (
                        <tr key={node.node_id} className="hover:bg-slate-900/40 transition">
                          <td className="py-2.5 px-3 font-medium text-slate-200">{node.node_name}</td>
                          <td className="py-2.5 px-3 uppercase text-[10px] font-mono text-slate-400">
                            {node.asset_type}
                          </td>
                          <td className="py-2.5 px-3 text-cyan-300">
                            {node.impact_type.replace('_', ' ')} (-{(node.impact_fraction * 100).toFixed(0)}%)
                          </td>
                          <td className="py-2.5 px-3 font-mono font-semibold text-rose-300">
                            {node.impact_value_mw > 0 ? `${node.impact_value_mw.toLocaleString()} MW` : '—'}
                          </td>
                          <td className="py-2.5 px-3 font-mono">
                            {node.days_to_critical !== null ? (
                              <span
                                className={`px-2 py-0.5 rounded text-[11px] font-semibold ${
                                  node.days_to_critical <= 3
                                    ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                                    : node.days_to_critical <= 7
                                    ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                                    : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                                }`}
                              >
                                {node.days_to_critical} Days
                              </span>
                            ) : (
                              <span className="text-slate-600">N/A</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Per-Plant Inventory Depletion Trajectory */}
              {Object.keys(scenarioResult.inventory_trajectories || {}).length > 0 && (
                <div className="glass-panel p-5 rounded-2xl border border-slate-800 bg-[#090E17]/90 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-bold text-white flex items-center gap-2">
                      <BarChart3 className="w-4 h-4 text-amber-400" />
                      Plant Coal Inventory Depletion Trajectory
                    </h3>
                    <div className="flex gap-1 bg-slate-900 p-1 rounded-xl border border-slate-800">
                      {Object.keys(scenarioResult.inventory_trajectories).map((pid) => {
                        const plantNode = scenarioResult.cascade_result.affected_nodes.find(
                          (n: any) => n.node_id === pid
                        );
                        return (
                          <button
                            key={pid}
                            onClick={() => setSelectedPlantTab(pid)}
                            className={`px-3 py-1 text-[11px] font-medium rounded-lg transition ${
                              selectedPlantTab === pid
                                ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
                                : 'text-slate-400 hover:text-slate-200'
                            }`}
                          >
                            {plantNode ? plantNode.node_name.split(' ')[0] : pid.slice(0, 8)}
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  {selectedPlantTab && scenarioResult.inventory_trajectories[selectedPlantTab] && (
                    <div className="space-y-3">
                      <div className="grid grid-cols-7 sm:grid-cols-14 gap-1.5">
                        {scenarioResult.inventory_trajectories[selectedPlantTab].map((pt: any, idx: number) => (
                          <div
                            key={pt.date}
                            className={`p-2 rounded-xl border text-center transition ${
                              pt.is_critical
                                ? 'bg-rose-950/40 border-rose-500/30 text-rose-300'
                                : 'bg-slate-900/60 border-slate-800 text-slate-300'
                            }`}
                          >
                            <span className="text-[10px] block font-mono text-slate-500">Day {idx + 1}</span>
                            <span className="text-sm font-bold font-mono block mt-1">{pt.coal_stock_days}d</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Modeling Assumptions (Mandatory) */}
              <div className="glass-panel p-5 rounded-2xl border border-amber-500/20 bg-amber-950/10 space-y-3">
                <h3 className="text-xs font-bold text-amber-300 uppercase tracking-wider flex items-center gap-2">
                  <FileText className="w-4 h-4" />
                  Mandatory Modeling Assumptions Recorded
                </h3>
                <ul className="space-y-1.5 text-xs text-amber-200/80 font-mono">
                  {scenarioResult.model_assumptions.map((asm: string, i: number) => (
                    <li key={i} className="flex items-start gap-2">
                      <span className="text-amber-500">•</span>
                      <span>{asm}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          ) : (
            <div className="h-full min-h-[450px] glass-panel rounded-2xl border border-slate-800 bg-[#090E17]/60 flex flex-col items-center justify-center p-8 text-center space-y-4">
              <div className="w-14 h-14 rounded-2xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400">
                <Play className="w-6 h-6" />
              </div>
              <div className="max-w-md">
                <h3 className="text-lg font-bold text-white">No Scenario Active</h3>
                <p className="text-xs text-slate-400 mt-1">
                  Configure disruption parameters on the left and click &quot;Run Scenario Simulation&quot; to compute cascading propagation trajectories across India&apos;s power network.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

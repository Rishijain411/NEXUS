'use client';

import React, { useState, useEffect, useRef, useMemo } from 'react';
import dynamic from 'next/dynamic';
import {
  Share2,
  ZoomIn,
  ZoomOut,
  Maximize2,
  Filter,
  Search,
  Layers,
  ArrowUpRight,
  ArrowDownRight,
  Shield,
  Zap,
  Truck,
  Box,
  Globe,
  AlertTriangle,
  Info,
  RefreshCw,
} from 'lucide-react';

// Dynamic import of ForceGraph2D for SSR safety in Next.js
const ForceGraph2D = dynamic(() => import('react-force-graph-2d'), {
  ssr: false,
  loading: () => (
    <div className="w-full h-[650px] flex flex-col items-center justify-center bg-slate-950/70 border border-slate-800/80 rounded-2xl">
      <RefreshCw className="w-8 h-8 text-cyan-400 animate-spin mb-3" />
      <span className="text-slate-400 text-sm font-mono tracking-wider">INITIALIZING TOPOLOGY CANVAS...</span>
    </div>
  ),
});

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface GraphNodeData {
  id: string;
  name: string;
  _node_type: string;
  capacity?: number;
  installed_capacity_mw?: number;
  current_stock_days?: number;
  daily_consumption_tonnes?: number;
  state?: string;
  operator?: string;
  hub_type?: string;
  region_code?: string;
  peak_demand_mw?: number;
  [key: string]: any;
}

interface GraphLinkData {
  source: string | { id: string };
  target: string | { id: string };
  relationship: string;
  capacity_tonnes_per_day?: number;
  distance_km?: number;
  [key: string]: any;
}

const NODE_COLORS: Record<string, { bg: string; border: string; label: string }> = {
  coal_mine: { bg: '#f59e0b', border: '#fbbf24', label: 'Coal Mine' },
  power_plant: { bg: '#06b6d4', border: '#38bdf8', label: 'Power Plant' },
  transport_hub: { bg: '#a855f7', border: '#c084fc', label: 'Transport Hub' },
  grid_region: { bg: '#10b981', border: '#34d399', label: 'Grid Region' },
  load_center: { bg: '#3b82f6', border: '#60a5fa', label: 'Load Center' },
  weather_hazard: { bg: '#f43f5e', border: '#fb7185', label: 'Weather Hazard' },
};

export default function InfrastructurePage() {
  const [graphData, setGraphData] = useState<{ nodes: GraphNodeData[]; links: GraphLinkData[] }>({
    nodes: [],
    links: [],
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNodeData | null>(null);
  const [upstreamIds, setUpstreamIds] = useState<Set<string>>(new Set());
  const [downstreamIds, setDownstreamIds] = useState<Set<string>>(new Set());
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const graphRef = useRef<any>(null);

  useEffect(() => {
    async function loadTopology() {
      try {
        setLoading(true);
        const res = await fetch(`${API_BASE}/api/v1/graph/topology`);
        if (!res.ok) throw new Error(`HTTP error ${res.status}`);
        const data = await res.json();

        const formattedLinks = (data.edges || []).map((e: any) => ({
          source: e.source_id,
          target: e.target_id,
          relationship: e.relationship,
          ...e,
        }));

        setGraphData({
          nodes: data.nodes || [],
          links: formattedLinks,
        });
        setError(null);
      } catch (err: any) {
        setError(`Failed to load infrastructure topology: ${err.message}`);
      } finally {
        setLoading(false);
      }
    }
    loadTopology();
  }, []);

  // Handle node selection and dependency highlighting
  const handleNodeClick = async (node: any) => {
    setSelectedNode(node);
    try {
      const res = await fetch(`${API_BASE}/api/v1/graph/dependencies/${node.id}?depth=3`);
      if (res.ok) {
        const depData = await res.json();
        const ups = new Set<string>();
        const downs = new Set<string>();
        (depData.nodes || []).forEach((n: any) => {
          if (n.role === 'upstream') ups.add(n.id);
          if (n.role === 'downstream') downs.add(n.id);
        });
        setUpstreamIds(ups);
        setDownstreamIds(downs);
      }
    } catch {
      setUpstreamIds(new Set());
      setDownstreamIds(new Set());
    }
  };

  const handleClearSelection = () => {
    setSelectedNode(null);
    setUpstreamIds(new Set());
    setDownstreamIds(new Set());
  };

  // Filter nodes according to type & search query
  const filteredData = useMemo(() => {
    let filteredNodes = graphData.nodes;
    if (typeFilter !== 'all') {
      filteredNodes = filteredNodes.filter((n) => n._node_type === typeFilter);
    }
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      filteredNodes = filteredNodes.filter(
        (n) => n.name.toLowerCase().includes(q) || (n.state && n.state.toLowerCase().includes(q))
      );
    }

    const nodeIds = new Set(filteredNodes.map((n) => n.id));
    const filteredLinks = graphData.links.filter((l) => {
      const srcId = typeof l.source === 'object' ? (l.source as any).id : l.source;
      const tgtId = typeof l.target === 'object' ? (l.target as any).id : l.target;
      return nodeIds.has(srcId) && nodeIds.has(tgtId);
    });

    return { nodes: filteredNodes, links: filteredLinks };
  }, [graphData, typeFilter, searchQuery]);

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 glass-panel p-6 rounded-2xl border border-slate-800 bg-[#0B1120]/80">
        <div>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center text-cyan-400">
              <Share2 className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white tracking-wide flex items-center gap-2">
                Infrastructure Dependency Graph
                <span className="text-xs px-2.5 py-0.5 rounded-full font-mono bg-cyan-500/10 border border-cyan-500/30 text-cyan-300">
                  NETWORKX LAYER
                </span>
              </h1>
              <p className="text-slate-400 text-sm mt-0.5">
                Physical topology connecting Indian Coal Mines → Freight Transport Hubs → Thermal Power Plants → Regional Grids → Load Centers
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 bg-slate-900/90 border border-slate-800 px-3 py-1.5 rounded-xl text-xs font-mono text-slate-300">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>NODES: {graphData.nodes.length}</span>
            <span className="text-slate-600">|</span>
            <span>EDGES: {graphData.links.length}</span>
          </div>
          <button
            onClick={() => graphRef.current?.zoomToFit(400, 40)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium border border-slate-700 transition"
          >
            <Maximize2 className="w-3.5 h-3.5" />
            Reset View
          </button>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Graph Canvas Container */}
        <div className="lg:col-span-3 glass-panel rounded-2xl border border-slate-800 bg-[#070B14] p-4 relative overflow-hidden flex flex-col min-h-[680px]">
          {/* Controls Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4 z-10">
            <div className="flex items-center gap-2">
              <div className="relative">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Search asset or state..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="bg-slate-900/80 border border-slate-800 text-xs text-slate-200 pl-9 pr-3 py-1.5 rounded-lg focus:outline-none focus:border-cyan-500 w-48 transition"
                />
              </div>

              <div className="flex items-center gap-1 bg-slate-900/80 border border-slate-800 p-0.5 rounded-lg">
                {['all', 'coal_mine', 'power_plant', 'transport_hub', 'grid_region', 'load_center'].map((t) => (
                  <button
                    key={t}
                    onClick={() => setTypeFilter(t)}
                    className={`px-2.5 py-1 rounded text-xs capitalize transition ${
                      typeFilter === t
                        ? 'bg-blue-600/30 text-cyan-300 border border-cyan-500/40 font-medium'
                        : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {t.replace('_', ' ')}
                  </button>
                ))}
              </div>
            </div>

            {/* Legend */}
            <div className="hidden xl:flex items-center gap-3 text-[11px] font-mono text-slate-400">
              {Object.entries(NODE_COLORS).slice(0, 5).map(([key, config]) => (
                <div key={key} className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: config.bg }} />
                  <span>{config.label}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Graph Render Area */}
          <div className="flex-1 w-full rounded-xl bg-slate-950/60 border border-slate-900 relative">
            {error && (
              <div className="absolute inset-0 flex items-center justify-center p-6 text-center text-rose-400 text-sm">
                <AlertTriangle className="w-5 h-5 mr-2" />
                {error}
              </div>
            )}

            {!loading && !error && (
              <ForceGraph2D
                ref={graphRef}
                graphData={filteredData}
                nodeId="id"
                nodeLabel={(n: any) => `${n.name} (${n._node_type})`}
                nodeVal={(n: any) => (n._node_type === 'power_plant' ? 8 : n._node_type === 'coal_mine' ? 7 : 5)}
                nodeCanvasObject={(node: any, ctx: CanvasRenderingContext2D, globalScale: number) => {
                  const typeConfig = NODE_COLORS[node._node_type] || { bg: '#94a3b8', border: '#cbd5e1' };
                  const isSelected = selectedNode?.id === node.id;
                  const isUpstream = upstreamIds.has(node.id);
                  const isDownstream = downstreamIds.has(node.id);

                  const r = isSelected ? 9 : isUpstream || isDownstream ? 7 : 5.5;

                  // Outer ring for highlight
                  if (isSelected || isUpstream || isDownstream) {
                    ctx.beginPath();
                    ctx.arc(node.x, node.y, r + 4, 0, 2 * Math.PI, false);
                    ctx.fillStyle = isSelected
                      ? 'rgba(6, 182, 212, 0.4)'
                      : isUpstream
                      ? 'rgba(245, 158, 11, 0.35)'
                      : 'rgba(59, 130, 246, 0.35)';
                    ctx.fill();
                  }

                  // Main node circle
                  ctx.beginPath();
                  ctx.arc(node.x, node.y, r, 0, 2 * Math.PI, false);
                  ctx.fillStyle = typeConfig.bg;
                  ctx.fill();
                  ctx.strokeStyle = isSelected ? '#ffffff' : typeConfig.border;
                  ctx.lineWidth = isSelected ? 2 : 1;
                  ctx.stroke();

                  // Label text when zoomed in or selected
                  if (globalScale > 1.2 || isSelected || isUpstream || isDownstream) {
                    const fontSize = Math.max(10 / globalScale, 3);
                    ctx.font = `${fontSize}px sans-serif`;
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'top';
                    ctx.fillStyle = isSelected ? '#38bdf8' : '#e2e8f0';
                    ctx.fillText(node.name.slice(0, 18), node.x, node.y + r + 2);
                  }
                }}
                linkDirectionalParticles={(link: any) => (link.relationship === 'SUPPLIES' ? 2 : 0)}
                linkDirectionalParticleSpeed={0.006}
                linkDirectionalParticleWidth={2}
                linkColor={(link: any) => {
                  if (link.relationship === 'SUPPLIES') return '#38bdf840';
                  if (link.relationship === 'TRANSPORTS_VIA') return '#f59e0b40';
                  if (link.relationship === 'DEPENDS_ON') return '#10b98140';
                  return '#64748b30';
                }}
                linkWidth={(link: any) => (link.relationship === 'SUPPLIES' ? 1.5 : 1)}
                onNodeClick={handleNodeClick}
                cooldownTicks={100}
              />
            )}
          </div>
        </div>

        {/* Node Inspection Drawer */}
        <div className="glass-panel rounded-2xl border border-slate-800 bg-[#0B1120]/90 p-5 flex flex-col justify-between">
          {selectedNode ? (
            <div className="space-y-4">
              <div className="flex items-start justify-between border-b border-slate-800 pb-3">
                <div>
                  <span
                    className="text-[10px] font-mono px-2 py-0.5 rounded-full border uppercase"
                    style={{
                      backgroundColor: `${NODE_COLORS[selectedNode._node_type]?.bg}20`,
                      borderColor: `${NODE_COLORS[selectedNode._node_type]?.border}50`,
                      color: NODE_COLORS[selectedNode._node_type]?.border,
                    }}
                  >
                    {selectedNode._node_type?.replace('_', ' ')}
                  </span>
                  <h3 className="text-lg font-bold text-white mt-1.5">{selectedNode.name}</h3>
                  {selectedNode.state && <p className="text-xs text-slate-400">{selectedNode.state}</p>}
                </div>
                <button
                  onClick={handleClearSelection}
                  className="text-slate-500 hover:text-slate-300 text-xs px-2 py-1 bg-slate-900 rounded-lg border border-slate-800"
                >
                  Clear
                </button>
              </div>

              {/* Node Metrics Cards */}
              <div className="space-y-2.5 text-xs">
                {selectedNode.installed_capacity_mw && (
                  <div className="bg-slate-900/70 p-2.5 rounded-xl border border-slate-800 flex justify-between items-center">
                    <span className="text-slate-400 flex items-center gap-1.5">
                      <Zap className="w-3.5 h-3.5 text-cyan-400" />
                      Installed Capacity
                    </span>
                    <span className="font-mono font-bold text-cyan-300">
                      {selectedNode.installed_capacity_mw.toLocaleString()} MW
                    </span>
                  </div>
                )}

                {selectedNode.current_stock_days !== undefined && (
                  <div className="bg-slate-900/70 p-2.5 rounded-xl border border-slate-800 flex justify-between items-center">
                    <span className="text-slate-400 flex items-center gap-1.5">
                      <Box className="w-3.5 h-3.5 text-amber-400" />
                      Current Coal Stock
                    </span>
                    <span className="font-mono font-bold text-amber-300">
                      {selectedNode.current_stock_days} Days
                    </span>
                  </div>
                )}

                {selectedNode.daily_consumption_tonnes && (
                  <div className="bg-slate-900/70 p-2.5 rounded-xl border border-slate-800 flex justify-between items-center">
                    <span className="text-slate-400 flex items-center gap-1.5">
                      <Truck className="w-3.5 h-3.5 text-purple-400" />
                      Daily Consumption
                    </span>
                    <span className="font-mono font-bold text-purple-300">
                      {selectedNode.daily_consumption_tonnes.toLocaleString()} T/day
                    </span>
                  </div>
                )}

                {selectedNode.peak_demand_mw && (
                  <div className="bg-slate-900/70 p-2.5 rounded-xl border border-slate-800 flex justify-between items-center">
                    <span className="text-slate-400 flex items-center gap-1.5">
                      <Globe className="w-3.5 h-3.5 text-emerald-400" />
                      Peak Demand
                    </span>
                    <span className="font-mono font-bold text-emerald-300">
                      {selectedNode.peak_demand_mw.toLocaleString()} MW
                    </span>
                  </div>
                )}
              </div>

              {/* Upstream & Downstream Dependencies */}
              <div className="space-y-3 pt-2 border-t border-slate-800/80">
                <div>
                  <h4 className="text-xs font-semibold text-amber-400 flex items-center gap-1.5 mb-1.5">
                    <ArrowUpRight className="w-3.5 h-3.5" />
                    Upstream Suppliers ({upstreamIds.size})
                  </h4>
                  {upstreamIds.size === 0 ? (
                    <p className="text-[11px] text-slate-500 italic">No upstream dependency in graph.</p>
                  ) : (
                    <div className="flex flex-wrap gap-1">
                      {Array.from(upstreamIds).map((uid) => {
                        const unode = graphData.nodes.find((n) => n.id === uid);
                        return (
                          <span
                            key={uid}
                            className="text-[11px] px-2 py-0.5 rounded bg-amber-500/10 border border-amber-500/20 text-amber-200"
                          >
                            {unode ? unode.name : uid}
                          </span>
                        );
                      })}
                    </div>
                  )}
                </div>

                <div>
                  <h4 className="text-xs font-semibold text-blue-400 flex items-center gap-1.5 mb-1.5">
                    <ArrowDownRight className="w-3.5 h-3.5" />
                    Downstream Dependents ({downstreamIds.size})
                  </h4>
                  {downstreamIds.size === 0 ? (
                    <p className="text-[11px] text-slate-500 italic">No downstream dependents in graph.</p>
                  ) : (
                    <div className="flex flex-wrap gap-1">
                      {Array.from(downstreamIds).map((did) => {
                        const dnode = graphData.nodes.find((n) => n.id === did);
                        return (
                          <span
                            key={did}
                            className="text-[11px] px-2 py-0.5 rounded bg-blue-500/10 border border-blue-500/20 text-blue-200"
                          >
                            {dnode ? dnode.name : did}
                          </span>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            </div>
          ) : (
            <div className="h-full flex flex-col items-center justify-center text-center p-6 text-slate-500 space-y-3 my-auto">
              <Layers className="w-10 h-10 text-slate-600" />
              <div>
                <h4 className="text-sm font-semibold text-slate-300">Select an Asset Node</h4>
                <p className="text-xs text-slate-500 mt-1 max-w-[200px]">
                  Click any power plant, coal mine, or hub to inspect its supply chain & dependencies.
                </p>
              </div>
            </div>
          )}

          <div className="border-t border-slate-800/80 pt-3 mt-4 text-[11px] font-mono text-slate-500 flex items-center justify-between">
            <span>INVARIANT: INV-003</span>
            <span className="text-cyan-400">FIXTURE MODE</span>
          </div>
        </div>
      </div>
    </div>
  );
}

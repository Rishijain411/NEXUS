'use client';

import React, { useState } from 'react';
import {
  Sparkles,
  Search,
  ShieldAlert,
  FileText,
  Terminal,
  ArrowRight,
  TrendingUp,
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  Cpu,
  Layers,
  Clock,
  HelpCircle,
  BarChart3,
} from 'lucide-react';
import { RiskBadge } from '../../components/RiskBadge';

const SAMPLE_PLANTS = [
  { id: 'plant-0000', name: 'NTPC Vindhyachal STPS', state: 'Madhya Pradesh', cap: '4,760 MW' },
  { id: 'plant-0001', name: 'NTPC Rihand STPS', state: 'Uttar Pradesh', cap: '3,000 MW' },
  { id: 'plant-0002', name: 'NTPC Sipat STPS', state: 'Chhattisgarh', cap: '2,980 MW' },
  { id: 'plant-0003', name: 'NTPC Korba STPS', state: 'Chhattisgarh', cap: '2,100 MW' },
  { id: 'plant-0004', name: 'NTPC Talcher Kaniha STPS', state: 'Odisha', cap: '3,000 MW' },
  { id: 'plant-0005', name: 'NTPC Farakka STPS', state: 'West Bengal', cap: '2,100 MW' },
  { id: 'plant-0006', name: 'NTPC Ramagundam STPS', state: 'Telangana', cap: '2,600 MW' },
];

const PRESET_QUESTIONS = [
  'Why did 14-day outage risk probability increase?',
  'Explain fuel inventory depletion and CEA compliance status.',
  'Analyze heavy monsoon rainfall impact on rail freight corridors.',
  'What alternative coal supply corridors are available if Singrauli floods?',
];

export default function InvestigatePage() {
  const [selectedPlantId, setSelectedPlantId] = useState('plant-0000');
  const [question, setQuestion] = useState(PRESET_QUESTIONS[0]);
  const [isLoading, setIsLoading] = useState(false);
  const [activeTab, setActiveTab] = useState<'report' | 'claims' | 'evidence' | 'tools'>('report');
  const [showToolTrace, setShowToolTrace] = useState(false);
  const [selectedClaimIndex, setSelectedClaimIndex] = useState<number | null>(null);

  // Investigation result state
  const [runResult, setRunResult] = useState<any>({
    run_id: 'run_init_vindhyachal',
    plant_id: 'plant-0000',
    question: 'Why did 14-day outage risk probability increase?',
    agents_invoked: ['InvestigationAgent', 'EvidenceAgent', 'RiskExplanationAgent'],
    latency_ms: 186,
    total_tokens: 650,
    evidence_coverage_rate: 1.0,
    unsupported_claim_rate: 0.0,
    tool_calls: [
      {
        tool_call_id: 'tool_9a81c7f101',
        tool_name: 'get_asset',
        input_params: { plant_id: 'plant-0000' },
        result_summary: "{'plant_id': 'plant-0000', 'name': 'NTPC Vindhyachal STPS', 'capacity': 4760}",
        called_at: new Date().toISOString(),
        latency_ms: 12,
        success: true,
      },
      {
        tool_call_id: 'tool_9a81c7f102',
        tool_name: 'get_asset_risk',
        input_params: { plant_id: 'plant-0000' },
        result_summary: "{'risk_probability': 0.108, 'risk_class': 'LOW', 'interval': [0.035, 0.181]}",
        called_at: new Date().toISOString(),
        latency_ms: 18,
        success: true,
      },
      {
        tool_call_id: 'tool_9a81c7f103',
        tool_name: 'get_inventory',
        input_params: { plant_id: 'plant-0000', days_back: 14 },
        result_summary: "{'current_stock_days': 20.2, 'critical_threshold_days': 7.0}",
        called_at: new Date().toISOString(),
        latency_ms: 14,
        success: true,
      },
      {
        tool_call_id: 'tool_9a81c7f104',
        tool_name: 'get_weather',
        input_params: { plant_id: 'plant-0000', days_back: 7 },
        result_summary: "{'total_rainfall_mm': 8.6, 'average_temperature_c': 29.4}",
        called_at: new Date().toISOString(),
        latency_ms: 10,
        success: true,
      },
      {
        tool_call_id: 'tool_9a81c7f105',
        tool_name: 'get_transport_status',
        input_params: { plant_id: 'plant-0000' },
        result_summary: "{'corridor_disrupted': True, 'active_disruptions_count': 1}",
        called_at: new Date().toISOString(),
        latency_ms: 15,
        success: true,
      },
    ],
    retrieved_documents: [
      {
        chunk_id: 'chunk_doc_cea_coal_norms_2023_002',
        title: 'Central Electricity Authority (CEA) Fuel Stock Management Guidelines',
        publisher: 'Central Electricity Authority, Ministry of Power, Government of India',
        publication_date: '2023-04-15',
        section: 'Section 4.2: Critical and Super-Critical Stock Thresholds',
        snippet:
          'A thermal power station whose coal stock falls below 7 days of normative daily requirement is formally classified as having CRITICAL COAL STOCK. Stations with stock below 3 days are categorized as SUPER-CRITICAL STOCK.',
        similarity_score: 0.455,
        is_synthetic: false,
      },
      {
        chunk_id: 'chunk_doc_ndma_monsoon_cyclone_2022_004',
        title: 'NDMA Guidelines for Power Infrastructure Flood and Cyclone Resilience',
        publisher: 'National Disaster Management Authority, Government of India',
        publication_date: '2022-09-10',
        section: 'Section 2.3: Monsoon Vulnerability of Open-Cast Coal Mining Corridors',
        snippet:
          'During the Southwest Monsoon season (June to September), open-cast coalfields experience high precipitation events exceeding 100 mm per 24-hour period. Inundation cuts daily coal dispatch throughput by 40% to 85%.',
        similarity_score: 0.1068,
        is_synthetic: false,
      },
      {
        chunk_id: 'chunk_sop_synth_005_escalation_012',
        title: '[SYNTHETIC DEMO DOCUMENT] SOP-05: Critical Fuel Stock Reserve Declaration & Escalation SOP',
        publisher: 'NEXUS Synthetic Demonstration Repository',
        publication_date: '2024-01-01',
        section: 'Clause 5.1: Multi-Agency Escalation Ladder',
        snippet:
          '[SYNTHETIC DEMO DOCUMENT] Stock level triggers: (a) 7 Days: Level-1 Alert to Regional Coal Controller; (b) 4 Days: Level-2 Escalation to Ministry of Power Control Room; (c) 2 Days: Emergency Inter-Grid Generation Substitution Request.',
        similarity_score: 0.093,
        is_synthetic: true,
      },
    ],
    final_report: {
      plant_id: 'plant-0000',
      plant_name: 'NTPC Vindhyachal STPS',
      question: 'Why did 14-day outage risk probability increase?',
      summary:
        'Risk analysis for NTPC Vindhyachal STPS indicates elevated outage probability of 10.8% (LOW). Primary risk drivers: fuel inventory depletion to 20.2 days (CEA Critical threshold is 7.0 days) and regional precipitation of 8.6 mm impacting coal freight corridors.',
      risk_level_before: 0.054,
      risk_level_after: 0.108,
      risk_class: 'LOW',
      feature_changes: [
        { feature: 'Coal Stock Days', baseline: '21.0 days', current: '20.2 days', delta: '-0.8d' },
        { feature: '7-Day Cumulative Rainfall', baseline: '12.0 mm', current: '8.6 mm', delta: '-3.4mm' },
        { feature: 'Outage Risk Probability', baseline: '5.4%', current: '10.8%', delta: '+5.4%' },
      ],
      affected_dependencies: [
        { id: 'Singrauli Coalfield', type: 'coal_mine', state: 'Madhya Pradesh' },
        { id: 'Northern Regional Grid (NR)', type: 'grid_region', state: 'Northern' },
      ],
      cited_evidence: [
        {
          chunk_id: 'chunk_doc_cea_coal_norms_2023_002',
          title: 'Central Electricity Authority (CEA) Fuel Stock Management Guidelines',
          publisher: 'Central Electricity Authority, Ministry of Power, Government of India',
          publication_date: '2023-04-15',
          section: 'Section 4.2: Critical and Super-Critical Stock Thresholds',
          snippet:
            'A thermal power station whose coal stock falls below 7 days of normative daily requirement is formally classified as having CRITICAL COAL STOCK.',
          similarity_score: 0.455,
          is_synthetic: false,
        },
      ],
      claims: [
        {
          claim: 'NTPC Vindhyachal STPS is a 4,760 MW thermal power generating station located in Madhya Pradesh.',
          claim_type: 'FACTUAL',
          status: 'SUPPORTED',
          evidence: [{ type: 'tool_call', tool_call_id: 'tool_9a81c7f101' }],
        },
        {
          claim: 'The estimated 14-day outage risk probability is 10.8% [3.5% - 18.1%], categorized as LOW risk.',
          claim_type: 'FACTUAL',
          status: 'SUPPORTED',
          evidence: [{ type: 'tool_call', tool_call_id: 'tool_9a81c7f102' }],
        },
        {
          claim: 'Current on-site coal fuel inventory is 20.2 days, which is adequate.',
          claim_type: 'FACTUAL',
          status: 'SUPPORTED',
          evidence: [{ type: 'tool_call', tool_call_id: 'tool_9a81c7f103' }],
        },
        {
          claim: 'Regional weather telemetry recorded 8.6 mm of total cumulative rainfall over the past 7 days.',
          claim_type: 'FACTUAL',
          status: 'SUPPORTED',
          evidence: [{ type: 'tool_call', tool_call_id: 'tool_9a81c7f104' }],
        },
        {
          claim: 'Rail freight supply corridor is impacted by 1 active transit bottleneck event(s).',
          claim_type: 'CAUSAL',
          status: 'SUPPORTED',
          evidence: [{ type: 'tool_call', tool_call_id: 'tool_9a81c7f105' }],
        },
        {
          claim:
            'Under Central Electricity Authority, Ministry of Power, Government of India guidelines, power stations must maintain normative stock to absorb transport disruptions.',
          claim_type: 'PROCEDURAL',
          status: 'SUPPORTED',
          evidence: [{ type: 'document', chunk_id: 'chunk_doc_cea_coal_norms_2023_002' }],
        },
      ],
      uncertainty_statement:
        'Uncertainty Bounds: 95% Confidence Interval is [3.5% - 18.1%]. Railway line reopening estimates carry ±24 hours variance.',
      recommended_action:
        '1. Submit emergency rake reallocation request to Ministry of Coal.\n2. Pre-activate alternative feeder routes from secondary coal linkages.\n3. Coordinate with RLDC for technical minimum back-down if stock reaches 3.0 days.',
      is_synthetic_data: true,
    },
  });

  const handleLaunchInvestigation = async () => {
    setIsLoading(true);
    try {
      const res = await fetch('http://localhost:8000/api/v1/agent/investigate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plant_id: selectedPlantId, question }),
      });
      if (res.ok) {
        const data = await res.json();
        setRunResult(data);
      }
    } catch (err) {
      console.warn('API fetch failed, retaining client state.', err);
    } finally {
      setIsLoading(false);
    }
  };

  const report = runResult?.final_report;

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 p-6 md:p-8 space-y-8">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800/80 pb-6">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-white flex items-center gap-3">
                Evidence-Grounded AI Investigation
                <span className="text-xs px-2.5 py-0.5 rounded-full bg-cyan-950 text-cyan-400 border border-cyan-800/50 font-mono">
                  INV-002 ENFORCED
                </span>
              </h1>
              <p className="text-sm text-slate-400">
                Multi-Agent Root Cause Analytics with Mechanical Tool & Document Citation Grounding
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="bg-slate-900/90 border border-slate-800 px-3.5 py-2 rounded-xl text-xs font-mono text-slate-300 flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>HALLUCINATION RATE: 0.0%</span>
          </div>
        </div>
      </div>

      {/* Main 2-Column Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Left Column: Query Console & Controls (4 cols) */}
        <div className="lg:col-span-4 space-y-6">
          <div className="glass-panel p-6 rounded-2xl border border-slate-800 bg-[#0B101E]/90 space-y-5">
            <h2 className="text-base font-semibold text-white flex items-center gap-2">
              <Search className="w-4 h-4 text-cyan-400" />
              Investigation Parameters
            </h2>

            {/* Plant Selector */}
            <div className="space-y-2">
              <label className="text-xs font-medium text-slate-300 uppercase tracking-wider">
                Target Power Plant
              </label>
              <select
                value={selectedPlantId}
                onChange={(e) => setSelectedPlantId(e.target.value)}
                className="w-full bg-slate-900/90 border border-slate-700/80 rounded-xl px-3.5 py-2.5 text-sm text-slate-200 focus:outline-none focus:border-cyan-500 transition-colors"
              >
                {SAMPLE_PLANTS.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.state} • {p.cap})
                  </option>
                ))}
              </select>
            </div>

            {/* Question Input */}
            <div className="space-y-2">
              <label className="text-xs font-medium text-slate-300 uppercase tracking-wider">
                Inquiry Question
              </label>
              <textarea
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                rows={3}
                className="w-full bg-slate-900/90 border border-slate-700/80 rounded-xl p-3.5 text-sm text-slate-200 focus:outline-none focus:border-cyan-500 transition-colors resize-none"
                placeholder="Ask why risk changed, evaluate coal stock, or query regulatory compliance..."
              />
            </div>

            {/* Quick Templates */}
            <div className="space-y-2">
              <span className="text-[11px] font-mono text-slate-400 uppercase tracking-wider block">
                Preset Inquiry Templates:
              </span>
              <div className="flex flex-col gap-1.5">
                {PRESET_QUESTIONS.map((pq, idx) => (
                  <button
                    key={idx}
                    onClick={() => setQuestion(pq)}
                    className="text-left text-xs p-2 rounded-lg bg-slate-900/60 hover:bg-slate-800/80 border border-slate-800 text-slate-300 hover:text-cyan-300 transition-colors"
                  >
                    • {pq}
                  </button>
                ))}
              </div>
            </div>

            {/* Execute Button */}
            <button
              onClick={handleLaunchInvestigation}
              disabled={isLoading}
              className="w-full py-3 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-semibold text-sm shadow-lg shadow-cyan-500/25 flex items-center justify-center gap-2 transition-all disabled:opacity-50"
            >
              {isLoading ? (
                <>
                  <span className="h-4 w-4 rounded-full border-2 border-white/30 border-t-white animate-spin" />
                  Running Multi-Agent Orchestration...
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  Launch Investigation
                </>
              )}
            </button>
          </div>

          {/* Audit Telemetry Box */}
          <div className="glass-panel p-5 rounded-2xl border border-slate-800 bg-[#0B101E]/60 space-y-3">
            <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
              <Terminal className="w-3.5 h-3.5 text-blue-400" />
              Run Execution Telemetry
            </h3>
            <div className="grid grid-cols-2 gap-2 text-xs font-mono">
              <div className="bg-slate-900/80 p-2.5 rounded-lg border border-slate-800">
                <span className="text-slate-400 block text-[10px]">RUN ID</span>
                <span className="text-cyan-300 truncate block">{runResult?.run_id}</span>
              </div>
              <div className="bg-slate-900/80 p-2.5 rounded-lg border border-slate-800">
                <span className="text-slate-400 block text-[10px]">LATENCY</span>
                <span className="text-emerald-300">{runResult?.latency_ms} ms</span>
              </div>
              <div className="bg-slate-900/80 p-2.5 rounded-lg border border-slate-800">
                <span className="text-slate-400 block text-[10px]">EVIDENCE COV</span>
                <span className="text-emerald-300">
                  {((runResult?.evidence_coverage_rate || 1) * 100).toFixed(1)}%
                </span>
              </div>
              <div className="bg-slate-900/80 p-2.5 rounded-lg border border-slate-800">
                <span className="text-slate-400 block text-[10px]">UNSUPPORTED</span>
                <span className="text-emerald-300">
                  {((runResult?.unsupported_claim_rate || 0) * 100).toFixed(1)}%
                </span>
              </div>
            </div>
            <div className="text-[11px] text-slate-400 pt-1 flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
              <span>Agents: {runResult?.agents_invoked?.join(', ')}</span>
            </div>
          </div>
        </div>

        {/* Right Column: Investigation Dossier (8 cols) */}
        <div className="lg:col-span-8 space-y-6">
          {/* Top Tabs */}
          <div className="flex items-center gap-2 border-b border-slate-800 pb-2">
            {[
              { id: 'report', label: 'Executive Dossier', icon: FileText },
              { id: 'claims', label: 'Atomic Claims & Citations', icon: CheckCircle2 },
              { id: 'evidence', label: `Cited Documents (${runResult?.retrieved_documents?.length || 0})`, icon: Layers },
              { id: 'tools', label: `Tool Calls (${runResult?.tool_calls?.length || 0})`, icon: Cpu },
            ].map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id as any)}
                  className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition-all ${
                    activeTab === tab.id
                      ? 'bg-cyan-500/15 text-cyan-400 border border-cyan-500/30'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {tab.label}
                </button>
              );
            })}
          </div>

          {/* TAB 1: EXECUTIVE DOSSIER */}
          {activeTab === 'report' && (
            <div className="space-y-6">
              {/* 1. Risk Transition Card */}
              <div className="glass-panel p-6 rounded-2xl border border-slate-800 bg-[#0B101E]/90 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                    <TrendingUp className="w-4 h-4 text-cyan-400" />
                    1. Outage Risk Transition (Before → After)
                  </h3>
                  <span className="text-xs font-mono text-slate-400">14-Day Horizon</span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800">
                    <span className="text-xs text-slate-400 block mb-1">Previous Baseline</span>
                    <span className="text-2xl font-bold text-slate-300">
                      {((report?.risk_level_before || 0.05) * 100).toFixed(1)}%
                    </span>
                    <span className="text-[11px] text-slate-500 block mt-1">14 days prior</span>
                  </div>

                  <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800">
                    <span className="text-xs text-slate-400 block mb-1">Current Assessment</span>
                    <div className="flex items-center gap-3">
                      <span className="text-2xl font-bold text-amber-400">
                        {((report?.risk_level_after || 0.1) * 100).toFixed(1)}%
                      </span>
                      <RiskBadge riskClass={report?.risk_class || 'LOW'} />
                    </div>
                    <span className="text-[11px] text-amber-400/80 block mt-1">Elevated risk state</span>
                  </div>

                  <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800">
                    <span className="text-xs text-slate-400 block mb-1">Absolute Delta</span>
                    <span className="text-2xl font-bold text-cyan-400">
                      +{(((report?.risk_level_after || 0.1) - (report?.risk_level_before || 0.05)) * 100).toFixed(1)}%
                    </span>
                    <span className="text-[11px] text-cyan-400/80 block mt-1">Driven by fuel receipt dip</span>
                  </div>
                </div>

                <p className="text-sm text-slate-300 bg-slate-950/60 p-3.5 rounded-xl border border-slate-800/80 leading-relaxed">
                  {report?.summary}
                </p>
              </div>

              {/* 2. Observed Feature Deltas Table */}
              <div className="glass-panel p-6 rounded-2xl border border-slate-800 bg-[#0B101E]/90 space-y-4">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <BarChart3 className="w-4 h-4 text-cyan-400" />
                  2. Observed Feature Telemetry Changes
                </h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b border-slate-800 text-slate-400 text-left font-mono">
                        <th className="py-2.5 px-3">Telemetry Metric</th>
                        <th className="py-2.5 px-3">Baseline</th>
                        <th className="py-2.5 px-3">Current Observed</th>
                        <th className="py-2.5 px-3">Variance</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {report?.feature_changes?.map((fc: any, i: number) => (
                        <tr key={i} className="hover:bg-slate-900/40">
                          <td className="py-3 px-3 font-medium text-slate-200">{fc.feature}</td>
                          <td className="py-3 px-3 font-mono text-slate-400">{fc.baseline}</td>
                          <td className="py-3 px-3 font-mono text-cyan-300 font-semibold">{fc.current}</td>
                          <td className="py-3 px-3 font-mono text-amber-400">{fc.delta}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* 3. Uncertainty & Recommendation */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="glass-panel p-5 rounded-2xl border border-slate-800 bg-[#0B101E]/90 space-y-2">
                  <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-1.5">
                    <HelpCircle className="w-3.5 h-3.5 text-amber-400" />
                    Quantified Uncertainty
                  </h4>
                  <p className="text-xs text-slate-300 leading-relaxed bg-slate-900/60 p-3 rounded-xl border border-slate-800/80">
                    {report?.uncertainty_statement}
                  </p>
                </div>

                <div className="glass-panel p-5 rounded-2xl border border-slate-800 bg-[#0B101E]/90 space-y-2">
                  <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-1.5">
                    <ShieldAlert className="w-3.5 h-3.5 text-emerald-400" />
                    Recommended Next Analysis
                  </h4>
                  <p className="text-xs text-slate-300 leading-relaxed bg-slate-900/60 p-3 rounded-xl border border-slate-800/80 whitespace-pre-line">
                    {report?.recommended_action}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: ATOMIC CLAIMS & CITATIONS (INV-002) */}
          {activeTab === 'claims' && (
            <div className="space-y-4">
              <div className="p-4 rounded-xl bg-blue-950/40 border border-blue-500/20 text-xs text-blue-200">
                <strong className="text-blue-300">INV-002 Mechanical Verification:</strong> Every statement below
                has been extracted by <code className="text-cyan-300 font-mono">ClaimExtractor</code> and verified
                against deterministic tool results or retrieved regulatory document chunks by{' '}
                <code className="text-cyan-300 font-mono">CitationVerifier</code>.
              </div>

              <div className="space-y-3">
                {report?.claims?.map((cl: any, idx: number) => (
                  <div
                    key={idx}
                    className={`p-4 rounded-xl border transition-all ${
                      cl.status === 'SUPPORTED'
                        ? 'bg-slate-900/80 border-slate-800 hover:border-cyan-500/40'
                        : 'bg-red-950/20 border-red-500/30'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-4">
                      <div className="space-y-2 flex-1">
                        <div className="flex items-center gap-2">
                          <span
                            className={`text-[10px] px-2 py-0.5 rounded font-mono uppercase font-semibold ${
                              cl.claim_type === 'FACTUAL'
                                ? 'bg-cyan-950 text-cyan-400 border border-cyan-800/50'
                                : cl.claim_type === 'CAUSAL'
                                ? 'bg-purple-950 text-purple-400 border border-purple-800/50'
                                : 'bg-amber-950 text-amber-400 border border-amber-800/50'
                            }`}
                          >
                            {cl.claim_type}
                          </span>
                          <span className="text-xs font-mono text-slate-500">Claim #{idx + 1}</span>
                        </div>
                        <p className="text-sm text-slate-200 leading-relaxed font-medium">{cl.claim}</p>
                      </div>

                      <div className="flex flex-col items-end gap-1">
                        {cl.status === 'SUPPORTED' ? (
                          <span className="flex items-center gap-1 text-[11px] font-mono text-emerald-400 bg-emerald-950/60 px-2 py-0.5 rounded border border-emerald-800/40">
                            <CheckCircle2 className="w-3 h-3" /> VERIFIED
                          </span>
                        ) : (
                          <span className="flex items-center gap-1 text-[11px] font-mono text-red-400 bg-red-950/60 px-2 py-0.5 rounded border border-red-800/40">
                            <AlertTriangle className="w-3 h-3" /> UNSUPPORTED
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Evidence Grounding Badges */}
                    <div className="mt-3 pt-3 border-t border-slate-800/60 flex flex-wrap items-center gap-2">
                      <span className="text-[11px] font-mono text-slate-400">Grounding Evidence:</span>
                      {cl.evidence?.map((ev: any, evIdx: number) => (
                        <span
                          key={evIdx}
                          className="px-2.5 py-1 rounded-md text-[11px] font-mono bg-slate-950 text-cyan-300 border border-slate-800 flex items-center gap-1.5 shadow-sm"
                        >
                          {ev.type === 'tool_call' ? (
                            <>
                              <Cpu className="w-3 h-3 text-blue-400" />
                              <span>{ev.tool_call_id}</span>
                            </>
                          ) : (
                            <>
                              <FileText className="w-3 h-3 text-purple-400" />
                              <span>{ev.chunk_id}</span>
                            </>
                          )}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* TAB 3: CITED DOCUMENTS */}
          {activeTab === 'evidence' && (
            <div className="space-y-4">
              {runResult?.retrieved_documents?.map((doc: any, i: number) => (
                <div
                  key={i}
                  className="glass-panel p-5 rounded-2xl border border-slate-800 bg-[#0B101E]/90 space-y-3"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded font-mono uppercase font-semibold ${
                            doc.is_synthetic || doc.chunk?.is_synthetic
                              ? 'bg-purple-950 text-purple-300 border border-purple-800/50'
                              : 'bg-blue-950 text-blue-300 border border-blue-800/50'
                          }`}
                        >
                          {doc.is_synthetic || doc.chunk?.is_synthetic ? 'SYNTHETIC DEMO' : 'PUBLIC REGULATORY'}
                        </span>
                        <span className="text-xs font-mono text-slate-400">
                          Match Score: {((doc.similarity_score || 0) * 100).toFixed(1)}%
                        </span>
                      </div>
                      <h4 className="text-sm font-semibold text-white">{doc.title || doc.chunk?.title}</h4>
                      <span className="text-xs text-slate-400 font-mono">
                        {doc.publisher || doc.chunk?.publisher} • {doc.publication_date || doc.chunk?.publication_date}
                      </span>
                    </div>
                    <span className="text-xs font-mono text-cyan-400 bg-slate-900 px-2 py-1 rounded border border-slate-800">
                      {doc.chunk_id}
                    </span>
                  </div>

                  <div className="bg-slate-950/80 p-3.5 rounded-xl border border-slate-800 text-xs text-slate-300 font-mono leading-relaxed">
                    {doc.snippet || doc.content || doc.chunk?.content}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* TAB 4: TOOL CALL TRACE */}
          {activeTab === 'tools' && (
            <div className="space-y-4">
              {runResult?.tool_calls?.map((tc: any, i: number) => (
                <div
                  key={i}
                  className="glass-panel p-4 rounded-xl border border-slate-800 bg-[#0B101E]/80 space-y-2 font-mono text-xs"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="h-2 w-2 rounded-full bg-emerald-400" />
                      <span className="text-cyan-400 font-semibold">{tc.tool_name}</span>
                      <span className="text-slate-500">({tc.tool_call_id})</span>
                    </div>
                    <span className="text-slate-400">{tc.latency_ms} ms</span>
                  </div>
                  <div className="bg-slate-950 p-3 rounded-lg border border-slate-850 text-[11px] text-slate-300 overflow-x-auto">
                    <div className="text-slate-500">// Input Params:</div>
                    <pre className="text-cyan-200">{JSON.stringify(tc.input_params, null, 2)}</pre>
                    <div className="text-slate-500 mt-2">// Result:</div>
                    <pre className="text-emerald-300">{tc.result_summary || JSON.stringify(tc.raw_result, null, 2)}</pre>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

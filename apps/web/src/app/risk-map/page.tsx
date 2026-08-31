'use client';

import React, { useEffect, useState } from 'react';
import { fetchTopRisk, PlantRiskPrediction } from '@/lib/api';
import { IndiaMap } from '@/components/IndiaMap';
import { SidePanel } from '@/components/SidePanel';
import { Filter, RefreshCw, Search } from 'lucide-react';

export default function RiskMapPage() {
  const [plants, setPlants] = useState<PlantRiskPrediction[]>([]);
  const [selectedPlant, setSelectedPlant] = useState<PlantRiskPrediction | null>(null);
  const [selectedRisk, setSelectedRisk] = useState<string>('ALL');
  const [selectedState, setSelectedState] = useState<string>('ALL');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      const res = await fetchTopRisk(30);
      setPlants(res.plants);
      if (res.plants.length > 0) {
        setSelectedPlant(res.plants[0]); // Select first plant by default
      }
      setLoading(false);
    }
    loadData();
  }, []);

  const uniqueStates = Array.from(new Set(plants.map((p) => p.state))).sort();

  const filteredPlants = plants.filter((plant) => {
    const matchesRisk = selectedRisk === 'ALL' || plant.risk_class === selectedRisk;
    const matchesState = selectedState === 'ALL' || plant.state === selectedState;
    const matchesSearch =
      plant.plant_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      plant.state.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesRisk && matchesState && matchesSearch;
  });

  return (
    <div className="flex flex-col gap-6 pb-8">
      {/* Header & Filter Controls Bar */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 border-b border-white/10 pb-5">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">
            National Critical Infrastructure Map
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Geospatial tracking of thermal generation nodes, rail supply links, and 7-day cascading vulnerability
          </p>
        </div>

        {/* Filter Controls */}
        <div className="flex flex-wrap items-center gap-3 w-full md:w-auto">
          {/* Search box */}
          <div className="relative flex-1 md:w-56">
            <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search station or state..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 rounded-lg bg-slate-900 border border-white/10 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
            />
          </div>

          {/* Risk Level Filter */}
          <select
            value={selectedRisk}
            onChange={(e) => setSelectedRisk(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-white/10 text-xs text-white focus:outline-none focus:border-blue-500"
          >
            <option value="ALL">All Risk Classes</option>
            <option value="CRITICAL">Critical Risk (🔴)</option>
            <option value="HIGH">High Risk (🟠)</option>
            <option value="MEDIUM">Medium Risk (🟡)</option>
            <option value="LOW">Low Risk (🟢)</option>
          </select>

          {/* State Filter */}
          <select
            value={selectedState}
            onChange={(e) => setSelectedState(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-white/10 text-xs text-white focus:outline-none focus:border-blue-500"
          >
            <option value="ALL">All Indian States</option>
            {uniqueStates.map((st) => (
              <option key={st} value={st}>
                {st}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Main Map + Inspection Drawer Layout */}
      <div className="flex flex-col lg:flex-row gap-6 items-stretch h-[720px]">
        {/* Geographic Map Container */}
        <div className="flex-1 relative h-full">
          <IndiaMap
            plants={filteredPlants}
            selectedPlant={selectedPlant}
            onSelectPlant={(p) => setSelectedPlant(p)}
          />
        </div>

        {/* Side Panel Drawer */}
        <div className="w-full lg:w-96 flex-shrink-0 h-full">
          <SidePanel
            plant={selectedPlant}
            onClose={() => setSelectedPlant(null)}
          />
        </div>
      </div>
    </div>
  );
}

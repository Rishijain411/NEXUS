'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Activity, ShieldAlert, Map, Database, Cpu, Share2, GitFork, Sparkles } from 'lucide-react';

export default function Navbar() {
  const pathname = usePathname();

  const navItems = [
    { href: '/overview', label: 'Overview', icon: Activity },
    { href: '/investigate', label: 'AI Investigation', icon: Sparkles },
    { href: '/infrastructure', label: 'Infrastructure Graph', icon: Share2 },
    { href: '/scenarios', label: 'Scenario Engine', icon: GitFork },
    { href: '/risk-map', label: 'Risk Map', icon: Map },
    { href: '/data-quality', label: 'Data Quality', icon: Database },
    { href: '/model-performance', label: 'Model Metrics', icon: Cpu },
  ];

  return (
    <header className="sticky top-0 z-50 glass-panel border-b border-[var(--border-color)] bg-[#090D16]/90 backdrop-blur-md">
      {/* Synthetic Banner (INV-003) */}
      <div className="bg-purple-950/60 border-b border-purple-500/20 px-4 py-1.5 flex items-center justify-between text-xs text-purple-200">
        <div className="flex items-center gap-2 max-w-7xl mx-auto w-full">
          <span className="flex h-2 w-2 rounded-full bg-purple-400 animate-ping" />
          <span className="font-semibold text-purple-300">INV-003 ENFORCED:</span>
          <span>DATA_MODE: FIXTURE (30 Indian Thermal Plants • 2-Year Synthetic Baseline • CPU Decision Support)</span>
          <span className="ml-auto mono bg-purple-900/60 px-2 py-0.5 rounded text-[11px] border border-purple-700/40">
            SYSTEM HEALTH: OPTIMAL (64/64 GATES)
          </span>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        <div className="flex items-center gap-8">
          <Link href="/overview" className="flex items-center gap-3 group">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-tr from-blue-600 to-cyan-400 flex items-center justify-center shadow-lg shadow-blue-500/20 group-hover:scale-105 transition-transform">
              <ShieldAlert className="w-5 h-5 text-white" />
            </div>
            <div>
              <span className="font-bold text-lg tracking-wider text-white">NEXUS</span>
              <span className="text-[10px] block font-mono text-cyan-400 tracking-widest uppercase">Resilience OS</span>
            </div>
          </Link>

          <nav className="flex items-center gap-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = pathname === item.href || (item.href === '/overview' && pathname === '/');
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-2 px-3.5 py-2 rounded-lg text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-blue-600/15 text-blue-400 border border-blue-500/30'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-900/80 border border-slate-800 text-xs font-mono text-slate-300">
            <span className="h-2 w-2 rounded-full bg-emerald-500 pulse-live" />
            <span>HORIZON: 7-DAY INFERENCE</span>
          </div>
        </div>
      </div>
    </header>
  );
}

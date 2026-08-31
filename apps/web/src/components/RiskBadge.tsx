import React from 'react';

interface RiskBadgeProps {
  riskClass: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' | string;
  size?: 'sm' | 'md' | 'lg';
}

export function RiskBadge({ riskClass, size = 'md' }: RiskBadgeProps) {
  const normalized = (riskClass || 'LOW').toUpperCase();

  const config = {
    CRITICAL: {
      label: 'Critical Risk',
      bg: 'rgba(239, 68, 68, 0.15)',
      text: '#F87171',
      border: 'rgba(239, 68, 68, 0.35)',
      dot: '#EF4444',
    },
    HIGH: {
      label: 'High Risk',
      bg: 'rgba(249, 115, 22, 0.15)',
      text: '#FB923C',
      border: 'rgba(249, 115, 22, 0.35)',
      dot: '#F97316',
    },
    MEDIUM: {
      label: 'Medium Risk',
      bg: 'rgba(251, 191, 36, 0.15)',
      text: '#FCD34D',
      border: 'rgba(251, 191, 36, 0.35)',
      dot: '#FBBF24',
    },
    LOW: {
      label: 'Low Risk',
      bg: 'rgba(16, 185, 129, 0.15)',
      text: '#34D399',
      border: 'rgba(16, 185, 129, 0.35)',
      dot: '#10B981',
    },
  }[normalized] || {
    label: normalized,
    bg: 'rgba(148, 163, 184, 0.15)',
    text: '#94A3B8',
    border: 'rgba(148, 163, 184, 0.35)',
    dot: '#94A3B8',
  };

  const sizeClasses = {
    sm: 'text-[10px] px-2 py-0.5',
    md: 'text-xs px-2.5 py-1',
    lg: 'text-sm px-3.5 py-1.5',
  }[size];

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-semibold font-mono tracking-wider uppercase ${sizeClasses}`}
      style={{
        backgroundColor: config.bg,
        color: config.text,
        border: `1px solid ${config.border}`,
      }}
    >
      <span
        className="w-1.5 h-1.5 rounded-full animate-pulse"
        style={{ backgroundColor: config.dot }}
      />
      {config.label}
    </span>
  );
}

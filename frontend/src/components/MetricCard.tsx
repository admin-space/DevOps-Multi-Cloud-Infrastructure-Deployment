import React from 'react';
import * as Icons from 'lucide-react';

interface MetricCardProps {
  title: string;
  value: string;
  subtext: string;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
  iconName: keyof typeof Icons;
  isLoading?: boolean;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtext,
  trend,
  trendValue,
  iconName,
  isLoading = false
}) => {
  const IconComponent = Icons[iconName] as React.ComponentType<{ className?: string }>;

  if (isLoading) {
    return (
      <div className="glass-card rounded-2xl p-6 pulse-glow-border min-h-[140px] flex flex-col justify-between">
        <div className="flex justify-between items-start">
          <div className="h-4 w-24 bg-slate-800 rounded animate-pulse" />
          <div className="h-8 w-8 bg-slate-800 rounded-lg animate-pulse" />
        </div>
        <div>
          <div className="h-8 w-32 bg-slate-800 rounded animate-pulse mb-2" />
          <div className="h-3 w-40 bg-slate-800 rounded animate-pulse" />
        </div>
      </div>
    );
  }

  return (
    <div className="glass-card rounded-2xl p-6 transition-all duration-300 flex flex-col justify-between min-h-[140px]">
      <div className="flex justify-between items-start">
        <span className="text-slate-400 text-sm font-medium tracking-wide">{title}</span>
        <div className="p-2 bg-brand-border/40 rounded-xl text-brand-glow">
          {IconComponent && <IconComponent className="h-5 w-5" />}
        </div>
      </div>
      
      <div className="mt-4">
        <h3 className="text-2xl font-bold tracking-tight text-white glow-text">{value}</h3>
        <div className="flex items-center mt-1 space-x-1.5">
          {trend && trendValue && (
            <span className={`text-xs font-semibold px-1.5 py-0.5 rounded flex items-center ${
              trend === 'down' 
                ? 'bg-emerald-500/10 text-emerald-400' 
                : trend === 'up'
                  ? 'bg-rose-500/10 text-rose-400'
                  : 'bg-slate-500/10 text-slate-400'
            }`}>
              {trend === 'down' ? (
                <Icons.ArrowDownRight className="h-3.5 w-3.5 mr-0.5" />
              ) : trend === 'up' ? (
                <Icons.ArrowUpRight className="h-3.5 w-3.5 mr-0.5" />
              ) : null}
              {trendValue}
            </span>
          )}
          <span className="text-xs text-slate-400 font-normal">{subtext}</span>
        </div>
      </div>
    </div>
  );
};

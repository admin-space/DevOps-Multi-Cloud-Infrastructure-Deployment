import React from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend
} from 'recharts';

interface CostTrendPoint {
  date: string;
  aws: number;
  azure: number;
  gcp: number;
}

interface CostDistributionPoint {
  name: string;
  value: number;
  cost: number;
}

interface CostChartProps {
  type: 'trend' | 'distribution';
  trendData?: CostTrendPoint[];
  distributionData?: CostDistributionPoint[];
  isLoading?: boolean;
}

const PROVIDER_COLORS: Record<string, string> = {
  AWS: '#2563EB',     // Blue
  AZURE: '#0EA5E9',   // Light blue
  GCP: '#10B981',     // Emerald
  TOTAL: '#6366F1'    // Indigo
};

export const CostChart: React.FC<CostChartProps> = ({
  type,
  trendData = [],
  distributionData = [],
  isLoading = false
}) => {
  if (isLoading) {
    return (
      <div className="glass-card rounded-2xl p-6 h-[320px] flex items-center justify-center">
        <div className="flex flex-col items-center space-y-3">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-brand-glow"></div>
          <span className="text-slate-400 text-sm">Loading visual metrics...</span>
        </div>
      </div>
    );
  }

  if (type === 'trend') {
    return (
      <div className="glass-card rounded-2xl p-6 h-[320px]">
        <h4 className="text-slate-200 text-sm font-semibold mb-4">Daily Cost Trend (Last 30 Days)</h4>
        <div className="w-full h-[240px]">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={trendData} margin={{ top: 5, right: 5, left: -20, bottom: 0 }}>
              <defs>
                <linearGradient id="colorAws" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={PROVIDER_COLORS.AWS} stopOpacity={0.4}/>
                  <stop offset="95%" stopColor={PROVIDER_COLORS.AWS} stopOpacity={0.0}/>
                </linearGradient>
                <linearGradient id="colorAzure" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={PROVIDER_COLORS.AZURE} stopOpacity={0.4}/>
                  <stop offset="95%" stopColor={PROVIDER_COLORS.AZURE} stopOpacity={0.0}/>
                </linearGradient>
                <linearGradient id="colorGcp" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={PROVIDER_COLORS.GCP} stopOpacity={0.4}/>
                  <stop offset="95%" stopColor={PROVIDER_COLORS.GCP} stopOpacity={0.0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(42, 59, 86, 0.2)" />
              <XAxis 
                dataKey="date" 
                stroke="#64748B" 
                fontSize={10} 
                tickLine={false}
                tickFormatter={(val) => {
                  const parts = val.split('-');
                  return parts.length > 2 ? `${parts[1]}/${parts[2]}` : val;
                }}
              />
              <YAxis 
                stroke="#64748B" 
                fontSize={10} 
                tickLine={false}
                tickFormatter={(val) => `$${val}`}
              />
              <Tooltip 
                contentStyle={{ 
                  backgroundColor: '#0F172A', 
                  borderColor: '#2A3B56', 
                  borderRadius: '12px',
                  color: '#F8FAFC' 
                }}
                labelStyle={{ fontWeight: 'bold', fontSize: '11px', marginBottom: '4px' }}
                itemStyle={{ fontSize: '11px', padding: '2px 0' }}
                formatter={(val) => [`$${Number(val).toFixed(2)}`, '']}
              />
              <Area type="monotone" dataKey="aws" name="AWS" stroke={PROVIDER_COLORS.AWS} fillOpacity={1} fill="url(#colorAws)" />
              <Area type="monotone" dataKey="azure" name="Azure" stroke={PROVIDER_COLORS.AZURE} fillOpacity={1} fill="url(#colorAzure)" />
              <Area type="monotone" dataKey="gcp" name="GCP" stroke={PROVIDER_COLORS.GCP} fillOpacity={1} fill="url(#colorGcp)" />
              <Legend verticalAlign="top" height={36} iconType="circle" iconSize={8} wrapperStyle={{ fontSize: '11px', color: '#94A3B8' }} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    );
  }

  // Pie Chart for distribution
  const RADIAN = Math.PI / 180;
  const renderCustomizedLabel = ({ cx, cy, midAngle, innerRadius, outerRadius, percent }: any) => {
    const radius = innerRadius + (outerRadius - innerRadius) * 0.5;
    const x = cx + radius * Math.cos(-midAngle * RADIAN);
    const y = cy + radius * Math.sin(-midAngle * RADIAN);

    return (
      <text x={x} y={y} fill="white" textAnchor="middle" dominantBaseline="central" fontSize={10} fontWeight="bold">
        {percent > 0.05 ? `${(percent * 100).toFixed(0)}%` : ''}
      </text>
    );
  };

  return (
    <div className="glass-card rounded-2xl p-6 h-[320px] flex flex-col justify-between">
      <div>
        <h4 className="text-slate-200 text-sm font-semibold">Spend Allocation</h4>
        <p className="text-slate-400 text-xs mt-0.5">By Cloud Provider (Last 30 Days)</p>
      </div>
      <div className="w-full h-[180px] relative mt-2">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={distributionData}
              cx="50%"
              cy="45%"
              labelLine={false}
              label={renderCustomizedLabel}
              outerRadius={70}
              innerRadius={30}
              fill="#8884d8"
              dataKey="cost"
            >
              {distributionData.map((entry, index) => {
                const color = PROVIDER_COLORS[entry.name.toUpperCase()] || '#CBD5E1';
                return <Cell key={`cell-${index}`} fill={color} />;
              })}
            </Pie>
            <Tooltip
              contentStyle={{ 
                backgroundColor: '#0F172A', 
                borderColor: '#2A3B56', 
                borderRadius: '12px',
                color: '#F8FAFC' 
              }}
              itemStyle={{ fontSize: '11px' }}
              formatter={(val) => [`$${Number(val).toLocaleString()}`, 'Monthly Spend']}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <div className="flex justify-center space-x-4 text-[10px] text-slate-400">
        {distributionData.map((entry, index) => {
          const color = PROVIDER_COLORS[entry.name.toUpperCase()] || '#CBD5E1';
          return (
            <div key={index} className="flex items-center space-x-1">
              <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: color }}></span>
              <span className="font-medium">{entry.name}: ${entry.cost.toLocaleString()} ({entry.value} resources)</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

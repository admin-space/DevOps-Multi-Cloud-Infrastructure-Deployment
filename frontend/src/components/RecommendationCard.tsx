import React, { useState } from 'react';
import { Sparkles, Check, Trash2, HelpCircle } from 'lucide-react';

export interface RecommendationData {
  id: number;
  resource_id: number;
  resource_name: string;
  resource_type: string;
  provider: string;
  current_state: Record<string, any>;
  recommended_state: Record<string, any>;
  estimated_savings: number;
  ai_explanation: string;
  risk_assessment: string;
  confidence_score: number;
  status: string;
}

interface RecommendationCardProps {
  data: RecommendationData;
  onApply: (id: number) => Promise<void>;
  onDismiss: (id: number) => Promise<void>;
  onAskAI: (resourceName: string, provider: string, potentialSavings: number) => void;
}

export const RecommendationCard: React.FC<RecommendationCardProps> = ({
  data,
  onApply,
  onDismiss,
  onAskAI
}) => {
  const [submitting, setSubmitting] = useState<string | null>(null);

  const providerColors: Record<string, { bg: string; text: string; border: string }> = {
    aws: { bg: 'bg-blue-500/10', text: 'text-blue-400', border: 'border-blue-500/20' },
    azure: { bg: 'bg-sky-500/10', text: 'text-sky-400', border: 'border-sky-500/20' },
    gcp: { bg: 'bg-emerald-500/10', text: 'text-emerald-400', border: 'border-emerald-500/20' }
  };

  const riskColors: Record<string, { bg: string; text: string }> = {
    Low: { bg: 'bg-emerald-500/10', text: 'text-emerald-400' },
    Medium: { bg: 'bg-amber-500/10', text: 'text-amber-400' },
    High: { bg: 'bg-rose-500/10', text: 'text-rose-400' }
  };

  const pColor = providerColors[data.provider.toLowerCase()] || { bg: 'bg-slate-500/10', text: 'text-slate-400', border: 'border-slate-500/20' };
  const rColor = riskColors[data.risk_assessment] || { bg: 'bg-slate-500/10', text: 'text-slate-400' };

  const handleApply = async () => {
    setSubmitting('apply');
    try {
      await onApply(data.id);
    } finally {
      setSubmitting(null);
    }
  };

  const handleDismiss = async () => {
    setSubmitting('dismiss');
    try {
      await onDismiss(data.id);
    } finally {
      setSubmitting(null);
    }
  };

  return (
    <div className="glass-card rounded-2xl p-6 transition-all duration-300 border border-brand-border/40 hover:border-brand-glow/40">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div className="flex items-center space-x-3">
          <span className={`text-[10px] font-bold tracking-widest uppercase px-2.5 py-1 rounded-md border ${pColor.bg} ${pColor.text} ${pColor.border}`}>
            {data.provider}
          </span>
          <span className="text-slate-400 text-xs font-mono">{data.resource_type}</span>
        </div>
        <div className="flex items-center space-x-2">
          <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${rColor.bg} ${rColor.text}`}>
            {data.risk_assessment} Risk
          </span>
          <span className="text-slate-500 text-xs font-medium">
            Conf: {(data.confidence_score * 100).toFixed(0)}%
          </span>
        </div>
      </div>

      {/* Resource Name */}
      <h4 className="text-white font-bold text-lg mt-3.5 tracking-tight">{data.resource_name}</h4>

      {/* Cost Delta Grid */}
      <div className="grid grid-cols-2 gap-4 bg-slate-900/40 rounded-xl p-3.5 mt-4 border border-brand-border/20">
        <div>
          <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Current State</span>
          <div className="text-slate-300 font-medium text-sm mt-1">
            {data.current_state.instance_type || data.current_state.vm_size || data.current_state.machine_type || `${data.current_state.size_gb || 0} GB`}
          </div>
          <div className="text-slate-400 text-xs mt-0.5">
            ${data.current_state.monthly_cost || 0}/mo
            {data.current_state.avg_cpu !== undefined && ` • ${data.current_state.avg_cpu}% CPU`}
          </div>
        </div>
        <div className="border-l border-brand-border/20 pl-4">
          <span className="text-[10px] text-emerald-500 font-bold uppercase tracking-wider">Estimated Savings</span>
          <div className="text-emerald-400 font-bold text-base mt-0.5 glow-text">
            +${data.estimated_savings}/mo
          </div>
          <div className="text-slate-400 text-xs mt-0.5">
            {data.recommended_state.action === "delete" ? "Terminating volume" : data.recommended_state.recommended_type || data.recommended_state.recommended_size || "Resize allocation"}
          </div>
        </div>
      </div>

      {/* AI Explanation */}
      <div className="mt-4 flex items-start space-x-2.5 bg-brand-indigo/5 rounded-xl p-4 border border-brand-indigo/10">
        <Sparkles className="h-5 w-5 text-brand-glow shrink-0 mt-0.5" />
        <p className="text-slate-300 text-xs leading-relaxed font-normal">
          {data.ai_explanation}
        </p>
      </div>

      {/* Actions */}
      <div className="flex justify-between items-center mt-5 pt-4 border-t border-brand-border/20">
        <button
          onClick={() => onAskAI(data.resource_name, data.provider, data.estimated_savings)}
          className="flex items-center text-xs font-semibold text-brand-glow hover:text-white transition-colors duration-200"
          id={`ask-ai-${data.id}`}
        >
          <HelpCircle className="h-4 w-4 mr-1.5" />
          Ask Copilot
        </button>
        
        <div className="flex space-x-3">
          <button
            onClick={handleDismiss}
            disabled={submitting !== null}
            className="flex items-center px-3.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg transition-colors border border-brand-border/20 disabled:opacity-50"
            id={`dismiss-${data.id}`}
          >
            <Trash2 className="h-3.5 w-3.5 mr-1.5" />
            {submitting === 'dismiss' ? 'Dismissing...' : 'Dismiss'}
          </button>
          
          <button
            onClick={handleApply}
            disabled={submitting !== null}
            className="flex items-center px-4 py-1.5 bg-brand-blue hover:bg-blue-600 text-white text-xs font-semibold rounded-lg shadow-glow transition-all duration-200 disabled:opacity-50"
            id={`apply-${data.id}`}
          >
            <Check className="h-3.5 w-3.5 mr-1.5" />
            {submitting === 'apply' ? 'Applying...' : 'Approve'}
          </button>
        </div>
      </div>
    </div>
  );
};

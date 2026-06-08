import React, { useState, useEffect } from 'react';
import {
  LayoutDashboard,
  Compass,
  CheckSquare,
  Settings,
  Sparkles,
  LogOut,
  FileDown,
  User as UserIcon,
  ShieldCheck,
  AlertTriangle
} from 'lucide-react';
import { api } from './api';
import { MetricCard } from './components/MetricCard';
import { CostChart } from './components/CostChart';
import { RecommendationCard } from './components/RecommendationCard';
import type { RecommendationData } from './components/RecommendationCard';
import { CopilotChat } from './components/CopilotChat';
import { CloudExplorer } from './components/CloudExplorer';

type ActivePage = 'overview' | 'explorer' | 'optimizations' | 'settings';

export default function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [activePage, setActivePage] = useState<ActivePage>('overview');
  const [role, setRole] = useState<string | null>(null);
  const [email, setEmail] = useState<string | null>(null);

  // Auth Form State
  const [authMode, setAuthMode] = useState<'login' | 'register'>('login');
  const [authEmail, setAuthEmail] = useState('');
  const [authPassword, setAuthPassword] = useState('');
  const [authRole, setAuthRole] = useState('viewer');
  const [authError, setAuthError] = useState('');

  // Dashboard Metrics State
  const [overviewData, setOverviewData] = useState<any>(null);
  const [recommendations, setRecommendations] = useState<RecommendationData[]>([]);
  const [loading, setLoading] = useState(true);

  // Budgets state for settings page
  const [budgetAws, setBudgetAws] = useState(12000);
  const [budgetAzure, setBudgetAzure] = useState(8000);
  const [budgetGcp, setBudgetGcp] = useState(5000);
  const [budgetTotal, setBudgetTotal] = useState(25000);
  const [budgetSuccessMsg, setBudgetSuccessMsg] = useState('');

  // AI Chat Drawer State
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [prefilledChatPrompt, setPrefilledChatPrompt] = useState<string | undefined>(undefined);

  // Check login state on mount
  useEffect(() => {
    const token = api.getToken();
    if (token) {
      setIsLoggedIn(true);
      setRole(api.getRole());
      setEmail(api.getEmail());
    }
  }, []);

  // Fetch data when logged in
  const fetchData = async () => {
    if (!isLoggedIn) return;
    setLoading(true);
    try {
      const overview = await api.get("/costs/overview");
      setOverviewData(overview);

      await api.get("/costs/explorer"); // explorer data is used inside CloudExplorer
      const recs = await api.get("/optimizations/active");
      setRecommendations(recs);

      const budgetList = await api.get("/budgets");

      // Populate budget form values
      budgetList.forEach((b: any) => {
        if (b.provider === 'aws') setBudgetAws(b.amount);
        if (b.provider === 'azure') setBudgetAzure(b.amount);
        if (b.provider === 'gcp') setBudgetGcp(b.amount);
        if (b.provider === 'total') setBudgetTotal(b.amount);
      });
    } catch (err) {
      console.error("Error fetching dashboard data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [isLoggedIn]);

  // Auth Handlers
  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError('');
    try {
      if (authMode === 'login') {
        const res = await api.post("/auth/login", {
          email: authEmail,
          password: authPassword
        }, { auth: false });
        api.setSession(res.access_token, res.refresh_token, res.role, res.email);
        setRole(res.role);
        setEmail(res.email);
        setIsLoggedIn(true);
      } else {
        await api.post("/auth/register", {
          email: authEmail,
          password: authPassword,
          role: authRole
        }, { auth: false });
        setAuthMode('login');
        setAuthError("Registration successful! Please login.");
      }
    } catch (err: any) {
      setAuthError(err.message || "Authentication failed");
    }
  };

  const handleLogout = () => {
    api.logout();
    setIsLoggedIn(false);
    setRole(null);
    setEmail(null);
  };

  // Recommendation Actions
  const handleApplyRecommendation = async (id: number) => {
    try {
      await api.post("/optimizations/action", {
        recommendation_id: id,
        action: 'apply'
      });
      // Refresh state
      await fetchData();
    } catch (err: any) {
      alert(`Failed to apply optimization: ${err.message}`);
    }
  };

  const handleDismissRecommendation = async (id: number) => {
    try {
      await api.post("/optimizations/action", {
        recommendation_id: id,
        action: 'dismiss'
      });
      // Refresh state
      await fetchData();
    } catch (err: any) {
      alert(`Failed to dismiss optimization: ${err.message}`);
    }
  };

  const handleAskAI = (resourceName: string, provider: string, savings: number) => {
    setPrefilledChatPrompt(`Explain how to optimize resource "${resourceName}" in ${provider.toUpperCase()} and recover the $${savings}/mo savings.`);
    setIsChatOpen(true);
  };

  // Reports Export
  const handleDownloadPDF = async () => {
    try {
      const blob = await api.get("/reports/pdf");
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `CloudWise_AI_FinOps_Report_${new Date().toISOString().split('T')[0]}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (err) {
      alert("Failed to export PDF report");
    }
  };

  const handleDownloadCSV = async () => {
    try {
      const blob = await api.get("/reports/csv");
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `CloudWise_AI_FinOps_Report_${new Date().toISOString().split('T')[0]}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (err) {
      alert("Failed to export CSV report");
    }
  };

  // Update Budget thresholds settings
  const handleSaveBudgets = async (e: React.FormEvent) => {
    e.preventDefault();
    setBudgetSuccessMsg('');
    try {
      await api.post("/budgets", { provider: 'aws', amount: budgetAws });
      await api.post("/budgets", { provider: 'azure', amount: budgetAzure });
      await api.post("/budgets", { provider: 'gcp', amount: budgetGcp });
      await api.post("/budgets", { provider: 'total', amount: budgetTotal });

      setBudgetSuccessMsg('Budgets updated successfully!');
      setTimeout(() => setBudgetSuccessMsg(''), 3000);
      await fetchData();
    } catch (err: any) {
      setBudgetSuccessMsg(`Error: ${err.message}`);
    }
  };

  // Login view layout
  if (!isLoggedIn) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-brand-dark px-4">
        <div className="w-full max-w-md bg-slate-950/80 border border-brand-border/40 p-8 rounded-3xl backdrop-blur-xl shadow-glass pulse-glow-border">
          <div className="text-center mb-6">
            <h1 className="text-3xl font-extrabold tracking-tight text-white flex items-center justify-center gap-2">
              <span className="text-brand-glow">Owl</span>Wise <span className="text-brand-glow">AI</span>
            </h1>
            <p className="text-slate-400 text-xs mt-1.5 font-medium">Multi-Cloud Cost Optimization & FinOps</p>
          </div>

          <form onSubmit={handleAuthSubmit} className="space-y-4">
            <div>
              <label className="block text-[10px] uppercase font-bold tracking-wider text-slate-400 mb-1">Email Address</label>
              <input
                type="email"
                required
                value={authEmail}
                onChange={(e) => setAuthEmail(e.target.value)}
                placeholder="developer@company.com"
                className="w-full bg-slate-900 border border-brand-border/40 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-brand-glow placeholder-slate-500"
              />
            </div>

            <div>
              <label className="block text-[10px] uppercase font-bold tracking-wider text-slate-400 mb-1">Password</label>
              <input
                type="password"
                required
                value={authPassword}
                onChange={(e) => setAuthPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full bg-slate-900 border border-brand-border/40 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-brand-glow placeholder-slate-500"
              />
            </div>

            {authMode === 'register' && (
              <div>
                <label className="block text-[10px] uppercase font-bold tracking-wider text-slate-400 mb-1">System Role</label>
                <select
                  value={authRole}
                  onChange={(e) => setAuthRole(e.target.value)}
                  className="w-full bg-slate-900 border border-brand-border/40 rounded-xl px-4 py-2.5 text-xs text-slate-200 focus:outline-none focus:border-brand-glow"
                >
                  <option value="viewer">Viewer (Read-Only)</option>
                  <option value="manager">Manager (Apply Recommendations)</option>
                  <option value="admin">Admin (Modify Budgets & Auth)</option>
                </select>
              </div>
            )}

            {authError && (
              <div className="bg-rose-500/10 border border-rose-500/30 text-rose-400 rounded-xl p-3 text-center text-xs font-semibold">
                {authError}
              </div>
            )}

            <button
              type="submit"
              className="w-full bg-brand-blue hover:bg-blue-600 text-white font-bold py-2.5 rounded-xl transition-all duration-200 text-xs shadow-glow uppercase tracking-wider"
            >
              {authMode === 'login' ? 'Access Control System' : 'Create User Profile'}
            </button>
          </form>

          <div className="text-center mt-5">
            <button
              onClick={() => {
                setAuthMode(authMode === 'login' ? 'register' : 'login');
                setAuthError('');
              }}
              className="text-slate-400 hover:text-brand-glow text-xs font-medium transition-colors"
            >
              {authMode === 'login' ? "Need a profile? Request Registration" : 'Already have a profile? Sign In'}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Dashboard Layout
  return (
    <div className="flex min-h-screen bg-brand-dark text-slate-200 font-sans">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-950/80 border-r border-brand-border/40 p-6 flex flex-col justify-between backdrop-blur-xl">
        <div className="space-y-8">
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight text-white flex items-center gap-1.5">
              <span className="text-brand-glow">Cloud</span>Wise <span className="text-brand-glow text-xs px-1 bg-brand-glow/20 rounded">AI</span>
            </h1>
            <p className="text-[10px] text-slate-400 uppercase tracking-widest font-bold mt-1.5">FinOps Infrastructure</p>
          </div>

          <nav className="space-y-1">
            <button
              onClick={() => setActivePage('overview')}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-xs font-semibold transition-all duration-200 ${activePage === 'overview'
                  ? 'bg-brand-blue/15 text-brand-glow border-l-2 border-brand-blue'
                  : 'text-slate-400 hover:bg-slate-900/60 hover:text-white'
                }`}
            >
              <LayoutDashboard className="h-4 w-4" />
              <span>Overview Controls</span>
            </button>

            <button
              onClick={() => setActivePage('explorer')}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-xs font-semibold transition-all duration-200 ${activePage === 'explorer'
                  ? 'bg-brand-blue/15 text-brand-glow border-l-2 border-brand-blue'
                  : 'text-slate-400 hover:bg-slate-900/60 hover:text-white'
                }`}
            >
              <Compass className="h-4 w-4" />
              <span>Cloud Cost Explorer</span>
            </button>

            <button
              onClick={() => setActivePage('optimizations')}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-xs font-semibold transition-all duration-200 ${activePage === 'optimizations'
                  ? 'bg-brand-blue/15 text-brand-glow border-l-2 border-brand-blue'
                  : 'text-slate-400 hover:bg-slate-900/60 hover:text-white'
                }`}
            >
              <CheckSquare className="h-4 w-4" />
              <span>Optimization Center</span>
            </button>

            <button
              onClick={() => setActivePage('settings')}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-xs font-semibold transition-all duration-200 ${activePage === 'settings'
                  ? 'bg-brand-blue/15 text-brand-glow border-l-2 border-brand-blue'
                  : 'text-slate-400 hover:bg-slate-900/60 hover:text-white'
                }`}
            >
              <Settings className="h-4 w-4" />
              <span>Budget Configurations</span>
            </button>
          </nav>
        </div>

        {/* Footer Sidebar Profile */}
        <div className="space-y-4 pt-6 border-t border-brand-border/20">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-slate-900 rounded-lg text-slate-400">
              <UserIcon className="h-4 w-4" />
            </div>
            <div className="overflow-hidden">
              <p className="text-xs font-bold text-white truncate max-w-[140px]">{email}</p>
              <span className="text-[10px] text-slate-400 uppercase font-semibold flex items-center gap-1">
                <ShieldCheck className="h-3 w-3 text-emerald-400" />
                {role}
              </span>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center justify-center space-x-2 bg-slate-900 hover:bg-rose-950/20 hover:text-rose-400 text-slate-400 border border-brand-border/20 rounded-xl py-2 text-xs font-semibold transition-colors duration-200"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span>Sign Out Session</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Header */}
        <header className="h-16 border-b border-brand-border/40 px-8 flex justify-between items-center bg-slate-950/30 backdrop-blur-md">
          <div className="flex items-center space-x-4">
            <h2 className="text-white font-extrabold text-sm uppercase tracking-wider">
              {activePage === 'overview' && 'Cost Efficiency Console'}
              {activePage === 'explorer' && 'Multi-Cloud Inventory Explorer'}
              {activePage === 'optimizations' && 'Active Optimization Pipeline'}
              {activePage === 'settings' && 'Global Threshold Panel'}
            </h2>
            {overviewData?.potential_savings > 0 && (
              <span className="bg-amber-500/10 border border-amber-500/30 text-amber-400 text-[10px] font-bold px-2 py-0.5 rounded-full flex items-center gap-1.5 animate-pulse">
                <AlertTriangle className="h-3 w-3" />
                Potential Monthly Leak: ${overviewData.potential_savings.toLocaleString()}
              </span>
            )}
          </div>

          <div className="flex items-center space-x-4">
            <button
              onClick={() => setIsChatOpen(true)}
              className="flex items-center bg-brand-blue/10 hover:bg-brand-blue/20 text-brand-glow border border-brand-blue/30 rounded-xl px-4 py-2 text-xs font-bold transition-all duration-200"
            >
              <Sparkles className="h-4 w-4 mr-1.5" />
              Ask Copilot
            </button>

            <div className="flex bg-slate-900 border border-brand-border/30 rounded-xl p-0.5">
              <button
                onClick={handleDownloadPDF}
                className="flex items-center hover:bg-slate-800 text-slate-300 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors"
                title="Download PDF Executive Report"
              >
                <FileDown className="h-3.5 w-3.5 mr-1" />
                PDF
              </button>
              <button
                onClick={handleDownloadCSV}
                className="flex items-center hover:bg-slate-800 text-slate-300 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors"
                title="Export CSV Data"
              >
                CSV
              </button>
            </div>
          </div>
        </header>

        {/* Content View */}
        <main className="flex-1 overflow-y-auto p-8">
          {loading ? (
            <div className="h-full flex flex-col items-center justify-center space-y-4">
              <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-brand-glow"></div>
              <p className="text-slate-400 text-xs">Assembling FinOps intelligence metrics...</p>
            </div>
          ) : (
            <>
              {/* VIEW: OVERVIEW */}
              {activePage === 'overview' && (
                <div className="space-y-8">
                  {/* KPI Row */}
                  <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                    <MetricCard
                      title="Total Monthly Spend"
                      value={`$${overviewData?.total_monthly_cost.toLocaleString()}`}
                      subtext="Across active integrations"
                      iconName="LayoutDashboard"
                    />
                    <MetricCard
                      title="Projected Annual Cost"
                      value={`$${overviewData?.total_annual_cost.toLocaleString()}`}
                      subtext="Based on current monthly runrate"
                      iconName="TrendingUp"
                    />
                    <MetricCard
                      title="Target Opportunities"
                      value={`${overviewData?.optimization_opportunities}`}
                      subtext="Identified leak sources"
                      iconName="CheckSquare"
                    />
                    <MetricCard
                      title="Monthly Savings Target"
                      value={`$${overviewData?.potential_savings.toLocaleString()}`}
                      subtext={`Approx. ${(overviewData?.potential_savings / overviewData?.total_monthly_cost * 100).toFixed(1)}% savings`}
                      iconName="Sparkles"
                      trend="down"
                      trendValue={`${(overviewData?.potential_savings / overviewData?.total_monthly_cost * 100).toFixed(0)}%`}
                    />
                  </div>

                  {/* Charts Grid */}
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    <div className="md:col-span-2">
                      <CostChart
                        type="trend"
                        trendData={overviewData?.cost_trend}
                      />
                    </div>
                    <div>
                      <CostChart
                        type="distribution"
                        distributionData={overviewData?.resource_distribution}
                      />
                    </div>
                  </div>

                  {/* Quick Top Savings Opportunities */}
                  <div className="glass-card rounded-2xl p-6">
                    <h4 className="text-white font-bold text-sm mb-4">Top Cost Leaks Detected</h4>
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs border-collapse">
                        <thead>
                          <tr className="border-b border-brand-border/30 text-slate-400 pb-2">
                            <th className="py-2.5">Resource Target</th>
                            <th>Cloud Provider</th>
                            <th>Cost Category</th>
                            <th>Est. Savings (Monthly)</th>
                            <th>Operational Risk</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-brand-border/20 text-slate-300">
                          {recommendations.slice(0, 4).map((rec) => (
                            <tr key={rec.id} className="hover:bg-slate-900/40">
                              <td className="py-3 font-bold text-slate-200">{rec.resource_name}</td>
                              <td className="uppercase font-semibold text-[10px]">{rec.provider}</td>
                              <td className="text-slate-400">{rec.resource_type}</td>
                              <td className="text-emerald-400 font-bold">+${rec.estimated_savings}</td>
                              <td>
                                <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${rec.risk_assessment === 'Low' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-amber-500/10 text-amber-400'
                                  }`}>
                                  {rec.risk_assessment}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* VIEW: COST EXPLORER */}
              {activePage === 'explorer' && (
                <CloudExplorer />
              )}

              {/* VIEW: OPTIMIZATION CENTER */}
              {activePage === 'optimizations' && (
                <div className="space-y-6">
                  <div>
                    <h3 className="text-white font-bold text-lg">Waste Optimization Pipeline</h3>
                    <p className="text-slate-400 text-xs mt-0.5">Review and approve cost reduction recommendations generated by AI Agents.</p>
                  </div>

                  {recommendations.length === 0 ? (
                    <div className="glass-card rounded-2xl p-12 text-center text-slate-500 text-xs">
                      🎉 No active cost recommendations detected! Your cloud environment is highly optimized.
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      {recommendations.map((rec) => (
                        <RecommendationCard
                          key={rec.id}
                          data={rec}
                          onApply={handleApplyRecommendation}
                          onDismiss={handleDismissRecommendation}
                          onAskAI={handleAskAI}
                        />
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* VIEW: SETTINGS */}
              {activePage === 'settings' && (
                <div className="max-w-2xl bg-slate-950/80 border border-brand-border/40 rounded-3xl p-8 shadow-glass">
                  <h3 className="text-white font-bold text-lg mb-2">Budget Threshold Configurations</h3>
                  <p className="text-slate-400 text-xs mb-6 leading-relaxed">
                    Set baseline cost limit allocations for active clouds. The FinOps engine monitors aggregate spending daily and triggers notifications via Email or Slack webhooks when threshold milestones are exceeded.
                  </p>

                  <form onSubmit={handleSaveBudgets} className="space-y-6">
                    <div className="grid grid-cols-2 gap-6">
                      <div>
                        <label className="block text-[10px] uppercase font-bold tracking-wider text-slate-400 mb-1">AWS Monthly Budget ($)</label>
                        <input
                          type="number"
                          value={budgetAws}
                          onChange={(e) => setBudgetAws(Number(e.target.value))}
                          className="w-full bg-slate-900 border border-brand-border/40 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-brand-glow"
                        />
                      </div>
                      <div>
                        <label className="block text-[10px] uppercase font-bold tracking-wider text-slate-400 mb-1">Azure Monthly Budget ($)</label>
                        <input
                          type="number"
                          value={budgetAzure}
                          onChange={(e) => setBudgetAzure(Number(e.target.value))}
                          className="w-full bg-slate-900 border border-brand-border/40 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-brand-glow"
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-6">
                      <div>
                        <label className="block text-[10px] uppercase font-bold tracking-wider text-slate-400 mb-1">GCP Monthly Budget ($)</label>
                        <input
                          type="number"
                          value={budgetGcp}
                          onChange={(e) => setBudgetGcp(Number(e.target.value))}
                          className="w-full bg-slate-900 border border-brand-border/40 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-brand-glow"
                        />
                      </div>
                      <div>
                        <label className="block text-[10px] uppercase font-bold tracking-wider text-slate-400 mb-1">Global Total Budget ($)</label>
                        <input
                          type="number"
                          value={budgetTotal}
                          onChange={(e) => setBudgetTotal(Number(e.target.value))}
                          className="w-full bg-slate-900 border border-brand-border/40 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-brand-glow"
                        />
                      </div>
                    </div>

                    {budgetSuccessMsg && (
                      <div className="bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 rounded-xl p-3 text-center text-xs font-semibold">
                        {budgetSuccessMsg}
                      </div>
                    )}

                    <button
                      type="submit"
                      disabled={role !== 'admin'}
                      className="w-full bg-brand-blue hover:bg-blue-600 disabled:bg-slate-800 disabled:text-slate-500 text-white font-bold py-2.5 rounded-xl transition-all duration-200 text-xs shadow-glow uppercase tracking-wider"
                    >
                      {role === 'admin' ? 'Publish Budget Limits' : 'Administrative Access Required'}
                    </button>
                  </form>
                </div>
              )}
            </>
          )}
        </main>
      </div>

      {/* Floating RAG Chat Panel */}
      <CopilotChat
        isOpen={isChatOpen}
        onClose={() => setIsChatOpen(false)}
        prefilledPrompt={prefilledChatPrompt}
        onClearPrefilled={() => setPrefilledChatPrompt(undefined)}
      />
    </div>
  );
}

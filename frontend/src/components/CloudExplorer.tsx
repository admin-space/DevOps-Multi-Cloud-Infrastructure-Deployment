import React, { useState, useEffect } from 'react';
import { Search, Cloud, Database, Network, HardDrive, RefreshCw } from 'lucide-react';
import { api } from '../api';

interface ResourceItem {
  id: number;
  provider: string;
  resource_id: string;
  name: string;
  type: string;
  region: string;
  monthly_cost: number;
  details: Record<string, any>;
  status: string;
}

export const CloudExplorer: React.FC = () => {
  const [activeProvider, setActiveProvider] = useState<'all' | 'aws' | 'azure' | 'gcp'>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [resources, setResources] = useState<ResourceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [scannedMsg, setScannedMsg] = useState<string | null>(null);

  const fetchInventory = async () => {
    setLoading(true);
    try {
      // In our design, active optimizations are linked to resources.
      // We can fetch resources via an endpoint or by querying the recommendations to list their resources.
      // Let's fetch recommendations and pull resources from them, OR we can fetch from a generic /explorer endpoint
      // that returns a resource breakdown. The backend /costs/explorer endpoint returns providers & service costs.
      // Let's fetch the optimizations, which contains the resource fields!
      // To get the full inventory, we can query our backend optimizations list or fetch resource list directly.
      // Let's implement fetch from recommendations / optimizations first, or /costs/explorer.
      // Wait, we can fetch active recommendations and display resources associated with waste.
      // Let's fetch active recommendations, which gives us a detailed list of cloud resources.
      // Better yet, let's write a quick request to `/optimizations/active` to grab details, or mock them if offline.
      const recs = await api.get("/optimizations/active");
      const items = recs.map((r: any) => ({
        id: r.resource_id,
        provider: r.provider,
        resource_id: r.resource_id,
        name: r.resource_name,
        type: r.resource_type,
        region: r.current_state.region || "us-east-1",
        monthly_cost: r.current_state.monthly_cost || 120.0,
        status: r.status === 'applied' ? 'terminated' : 'active',
        details: r.current_state
      }));
      setResources(items);
    } catch (err) {
      console.error("Failed to load inventory:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInventory();
  }, []);

  const handleScan = async () => {
    setScannedMsg("Scanning cloud resources...");
    try {
      const res = await api.post("/optimizations/scan");
      setScannedMsg(res.message);
      await fetchInventory();
    } catch (err: any) {
      setScannedMsg(`Scan failed: ${err.message}`);
    }
    setTimeout(() => setScannedMsg(null), 4000);
  };

  const getResourceIcon = (type: string) => {
    const t = type.toLowerCase();
    if (t.includes('db') || t.includes('rds') || t.includes('sql')) {
      return <Database className="h-4 w-4 text-emerald-400" />;
    } else if (t.includes('ip') || t.includes('network') || t.includes('eip')) {
      return <Network className="h-4 w-4 text-amber-400" />;
    } else if (t.includes('vol') || t.includes('disk') || t.includes('storage') || t.includes('snap')) {
      return <HardDrive className="h-4 w-4 text-sky-400" />;
    }
    return <Cloud className="h-4 w-4 text-indigo-400" />;
  };

  // Filter resources
  const filteredResources = resources.filter(res => {
    const matchesProvider = activeProvider === 'all' || res.provider.toLowerCase() === activeProvider;
    const matchesSearch = res.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      res.type.toLowerCase().includes(searchQuery.toLowerCase()) ||
      res.resource_id.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesProvider && matchesSearch;
  });

  return (
    <div className="space-y-6">
      {/* Search and Filter Panel */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        {/* Cloud Tabs */}
        <div className="flex bg-slate-900 border border-brand-border/40 p-1 rounded-xl">
          {(['all', 'aws', 'azure', 'gcp'] as const).map((prov) => (
            <button
              key={prov}
              onClick={() => setActiveProvider(prov)}
              className={`px-4 py-1.5 rounded-lg text-xs font-semibold uppercase tracking-wider transition-all duration-200 ${activeProvider === prov
                  ? 'bg-brand-blue text-white shadow-glow'
                  : 'text-slate-400 hover:text-white'
                }`}
            >
              {prov === 'all' ? 'All Providers' : prov}
            </button>
          ))}
        </div>

        {/* Action Panel */}
        <div className="flex items-center space-x-3">
          <div className="relative flex-1 md:w-64">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search resource ID, name..."
              className="w-full bg-slate-900 border border-brand-border/40 rounded-xl pl-9 pr-4 py-2 text-xs focus:outline-none focus:border-brand-glow text-slate-200 placeholder-slate-500"
            />
          </div>

          <button
            onClick={handleScan}
            className="flex items-center bg-slate-800 hover:bg-slate-700 text-slate-200 border border-brand-border/30 rounded-xl px-4 py-2 text-xs font-semibold transition-colors duration-200"
          >
            <RefreshCw className="h-3.5 w-3.5 mr-2 animate-spin-hover" />
            Re-scan Cloud
          </button>
        </div>
      </div>

      {scannedMsg && (
        <div className="bg-brand-indigo/10 border border-brand-indigo/25 text-brand-glow rounded-xl p-3.5 text-xs font-semibold animate-pulse">
          ℹ️ {scannedMsg}
        </div>
      )}

      {/* Inventory Table */}
      <div className="glass-card rounded-2xl border border-brand-border/40 overflow-hidden">
        <div className="px-6 py-4 border-b border-brand-border/40 flex justify-between items-center bg-brand-dark/40">
          <h4 className="text-white font-bold text-sm">Resource Waste Directory</h4>
          <span className="text-slate-400 text-xs font-medium">{filteredResources.length} items detected</span>
        </div>

        {loading ? (
          <div className="p-12 flex flex-col items-center justify-center space-y-3">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-brand-glow"></div>
            <span className="text-slate-400 text-xs">Querying multi-cloud inventory...</span>
          </div>
        ) : filteredResources.length === 0 ? (
          <div className="p-12 text-center text-slate-500 text-xs">
            No active resources match the filters. Try refreshing or running a new scan.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-brand-border/30 text-slate-400 bg-slate-900/30 uppercase tracking-wider font-semibold">
                  <th className="px-6 py-3.5">Resource Name / ID</th>
                  <th className="px-6 py-3.5">Provider</th>
                  <th className="px-6 py-3.5">Type</th>
                  <th className="px-6 py-3.5">Region</th>
                  <th className="px-6 py-3.5">Monthly Cost</th>
                  <th className="px-6 py-3.5">Waste Profile</th>
                  <th className="px-6 py-3.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-brand-border/20 text-slate-300">
                {filteredResources.map((res) => (
                  <tr key={res.id} className="hover:bg-slate-900/40 transition-colors duration-150">
                    <td className="px-6 py-4">
                      <div className="font-bold text-slate-200">{res.name}</div>
                      <div className="text-[10px] text-slate-500 font-mono mt-0.5 truncate max-w-[180px]" title={res.resource_id}>
                        {res.resource_id}
                      </div>
                    </td>
                    <td className="px-6 py-4 uppercase font-semibold text-[10px] tracking-wide">
                      <span className={`px-2 py-0.5 rounded ${res.provider === 'aws'
                          ? 'bg-blue-500/10 text-blue-400'
                          : res.provider === 'azure'
                            ? 'bg-sky-500/10 text-sky-400'
                            : 'bg-emerald-500/10 text-emerald-400'
                        }`}>
                        {res.provider}
                      </span>
                    </td>
                    <td className="px-6 py-4 flex items-center space-x-2 mt-2 border-0">
                      {getResourceIcon(res.type)}
                      <span>{res.type}</span>
                    </td>
                    <td className="px-6 py-4 font-mono text-[10px]">{res.region}</td>
                    <td className="px-6 py-4 font-bold text-slate-100">${res.monthly_cost.toFixed(2)}</td>
                    <td className="px-6 py-4 text-slate-400">
                      {res.details.avg_cpu !== undefined && (
                        <span>Avg CPU: {res.details.avg_cpu}%</span>
                      )}
                      {res.details.size_gb !== undefined && (
                        <span>Size: {res.details.size_gb} GB</span>
                      )}
                      {res.details.days_idle !== undefined && (
                        <span className="text-amber-400 font-medium"> • Idle {res.details.days_idle}d</span>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${res.status === 'active'
                          ? 'bg-emerald-500/10 text-emerald-400'
                          : 'bg-rose-500/10 text-rose-400'
                        }`}>
                        {res.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

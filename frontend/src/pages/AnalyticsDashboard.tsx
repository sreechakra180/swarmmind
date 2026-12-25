import { useState, useEffect } from "react";
import { api } from "@/services/api";
import ModelComparisonPanel from "@/components/ModelComparisonPanel";
import { SkeletonStatRow, SkeletonCard } from "@/components/LoadingSkeleton";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Cell,
} from "recharts";
import { BarChart3, RefreshCw } from "lucide-react";

// Mock analytics data
const queryTypeDistribution = [
  { name: "Factual",    count: 42 },
  { name: "Analytical", count: 28 },
  { name: "Creative",   count: 15 },
  { name: "Procedural", count: 20 },
  { name: "Opinion",    count: 10 },
];

const modeDistribution = [
  { name: "RAG",    count: 35 },
  { name: "Swarm",  count: 25 },
  { name: "Hybrid", count: 30 },
  { name: "Direct", count: 10 },
];

const QUERY_COLORS = ['#7C3AED', '#6366F1', '#06B6D4', '#10B981', '#F59E0B'];
const MODE_COLORS  = ['#7C3AED', '#06B6D4', '#10B981', '#6B7280'];

const TOOLTIP_STYLE = {
  background: 'rgba(0,0,0,0.85)',
  backdropFilter: 'blur(12px)',
  border: '1px solid rgba(255,255,255,0.08)',
  borderRadius: '12px',
  fontFamily: 'Inter',
  fontWeight: 300,
  fontSize: '11px',
  color: 'var(--aura-text-primary)',
  padding: '6px 10px',
};

export default function AnalyticsDashboard() {
  const [metrics, setMetrics] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => { loadMetrics(); }, []);

  const loadMetrics = async () => {
    setLoading(true);
    try {
      const data = await api.getAnalyticsMetrics();
      setMetrics(data);
    } catch {
      // silently fail if backend not ready
    } finally {
      setLoading(false);
    }
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    await loadMetrics();
    setRefreshing(false);
  };

  return (
    <div style={{ maxWidth: '1000px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '16px' }}>
      {/* Page header */}
      <div className="animate-fade-in">
        <span className="badge-accent" style={{ marginBottom: '10px', display: 'inline-flex' }}>Analytics</span>
        <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', marginTop: '8px' }}>
          <div>
            <h1 className="page-title">Analytics</h1>
            <p style={{
              fontFamily: 'Inter', fontWeight: 300, fontSize: '12px',
              color: 'var(--aura-text-secondary)', marginTop: '6px', opacity: 0.6,
            }}>
              System performance metrics and query distribution
            </p>
          </div>
          <button
            onClick={handleRefresh}
            className="btn-secondary"
            style={{ display: 'flex', alignItems: 'center', gap: '5px' }}
          >
            <RefreshCw style={{
              width: 11, height: 11,
              ...(refreshing ? { animation: 'spin-slow 1s linear infinite' } : {}),
            }} />
            Refresh
          </button>
        </div>
      </div>

      {/* System metrics */}
      <div className="animate-slide-up">
        {loading ? (
          <SkeletonStatRow />
        ) : metrics ? (
          <div>
            <p className="aura-label" style={{ marginBottom: '8px' }}>System Metrics</p>
            <div className="card" style={{ padding: '12px' }}>
              <pre style={{
                fontFamily: 'JetBrains Mono', fontWeight: 300, fontSize: '11px',
                color: 'var(--aura-text-secondary)',
                whiteSpace: 'pre-wrap', margin: 0, lineHeight: 1.6,
              }}>
                {JSON.stringify(metrics, null, 2)}
              </pre>
            </div>
          </div>
        ) : (
          <div className="card" style={{ textAlign: 'center', padding: '24px' }}>
            <BarChart3 style={{ width: 22, height: 22, color: 'var(--aura-text-secondary)', opacity: 0.25, margin: '0 auto 8px' }} />
            <p style={{
              fontFamily: 'Inter', fontWeight: 300, fontSize: '12px',
              color: 'var(--aura-text-secondary)', opacity: 0.4,
            }}>
              No system metrics available — backend may be offline
            </p>
          </div>
        )}
      </div>

      {/* Charts row */}
      <div style={{ display: 'grid', gap: '10px', gridTemplateColumns: 'repeat(auto-fit, minmax(380px, 1fr))' }}>
        {/* Query Type */}
        <div className="card animate-slide-up" style={{ animationDelay: '40ms' }}>
          <p className="aura-label" style={{ marginBottom: '16px' }}>Query Type Distribution</p>
          {loading ? (
            <SkeletonCard lines={1} />
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={queryTypeDistribution} barSize={24}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" vertical={false} />
                <XAxis
                  dataKey="name" stroke="var(--aura-text-secondary)" fontSize={10}
                  fontFamily="Inter" tickLine={false} axisLine={{ stroke: 'rgba(255,255,255,0.06)' }}
                />
                <YAxis
                  stroke="var(--aura-text-secondary)" fontSize={10}
                  fontFamily="Inter" tickLine={false} axisLine={false}
                />
                <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {queryTypeDistribution.map((_, i) => (
                    <Cell key={i} fill={QUERY_COLORS[i % QUERY_COLORS.length]} fillOpacity={0.85} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Mode Distribution */}
        <div className="card animate-slide-up" style={{ animationDelay: '60ms' }}>
          <p className="aura-label" style={{ marginBottom: '16px' }}>Mode Distribution</p>
          {loading ? (
            <SkeletonCard lines={1} />
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={modeDistribution} barSize={32}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" vertical={false} />
                <XAxis
                  dataKey="name" stroke="var(--aura-text-secondary)" fontSize={10}
                  fontFamily="Inter" tickLine={false} axisLine={{ stroke: 'rgba(255,255,255,0.06)' }}
                />
                <YAxis
                  stroke="var(--aura-text-secondary)" fontSize={10}
                  fontFamily="Inter" tickLine={false} axisLine={false}
                />
                <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {modeDistribution.map((_, i) => (
                    <Cell key={i} fill={MODE_COLORS[i % MODE_COLORS.length]} fillOpacity={0.85} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Model comparison */}
      <div className="animate-slide-up" style={{ animationDelay: '80ms' }}>
        <ModelComparisonPanel />
      </div>
    </div>
  );
}

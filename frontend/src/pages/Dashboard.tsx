import QueryInput from "@/components/QueryInput";
import ResponseDisplay from "@/components/ResponseDisplay";
import MetricsChart from "@/components/MetricsChart";
import { useQueryStore } from "@/stores/queryStore";
import type { Query } from "@/types";
import { Cpu, Database, GitBranch, Layers } from "lucide-react";

const FEATURES = [
  { icon: Cpu,       label: "Swarm Intelligence",  desc: "Hundreds of agents debate to reach consensus" },
  { icon: Database,  label: "RAG Memory",           desc: "Ground responses in your knowledge base" },
  { icon: GitBranch, label: "Self-Improving",       desc: "Learns from every high-quality response" },
  { icon: Layers,    label: "Multi-Modal",          desc: "Analytical, creative, procedural reasoning" },
];

export default function Dashboard() {
  const { currentResponse, recentQueries } = useQueryStore();

  return (
    <div style={{ maxWidth: '900px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '16px' }}>

      {/* ── Hero banner ──────────────────────────────────────────────────── */}
      <div className="glass-surface hero-grid animate-fade-in" style={{ padding: '28px 32px' }}>
        <div style={{ position: 'relative', zIndex: 1 }}>
          {/* Eyebrow */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
            <span className="badge-accent" style={{ fontSize: '9px' }}>AGI-Inspired</span>
            <span className="badge" style={{ fontSize: '9px' }}>v0.1.0</span>
          </div>

          {/* Title */}
          <h1 style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '32px',
            letterSpacing: '-0.035em', color: 'var(--aura-text-primary)',
            margin: 0, lineHeight: 1.1,
          }}>
            <span className="text-gradient">SwarmMind</span>
          </h1>
          <p style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '13px',
            color: 'var(--aura-text-secondary)', marginTop: '8px', opacity: 0.7,
            maxWidth: '480px', lineHeight: 1.6,
          }}>
            AGI-inspired intelligence system combining swarm reasoning, RAG retrieval,
            and self-improving feedback loops.
          </p>

          {/* Feature pills */}
          <div style={{ display: 'flex', gap: '8px', marginTop: '16px', flexWrap: 'wrap' }}>
            {FEATURES.map(({ icon: Icon, label, desc }) => (
              <div key={label} title={desc} style={{
                display: 'flex', alignItems: 'center', gap: '5px',
                padding: '4px 10px',
                borderRadius: 'var(--radius-pill)',
                background: 'rgba(255,255,255,0.03)',
                border: '1px solid var(--glass-border)',
                cursor: 'default',
              }}>
                <Icon style={{ width: 11, height: 11, color: 'var(--accent-text)', opacity: 0.8 }} />
                <span style={{
                  fontFamily: 'Inter', fontWeight: 400, fontSize: '10px',
                  color: 'var(--aura-text-secondary)',
                }}>
                  {label}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ── Query Input ───────────────────────────────────────────────────── */}
      <div className="card animate-slide-up" style={{ animationDelay: '50ms' }}>
        <p className="aura-label" style={{ marginBottom: '12px' }}>New Query</p>
        <QueryInput />
      </div>

      {/* ── Response ──────────────────────────────────────────────────────── */}
      <ResponseDisplay />

      {/* ── Radar chart (when response exists) ───────────────────────────── */}
      {currentResponse && (
        <div className="card animate-slide-up" style={{ animationDelay: '80ms' }}>
          <p className="aura-label" style={{ marginBottom: '12px' }}>Performance Radar</p>
          <MetricsChart
            scores={{
              accuracy:     currentResponse.score.metrics.accuracy,
              coherence:    currentResponse.score.metrics.coherence,
              completeness: currentResponse.score.metrics.completeness,
              novelty:      currentResponse.score.metrics.novelty,
              source_use:   currentResponse.score.metrics.source_use,
            }}
            type="radar"
          />
        </div>
      )}

      {/* ── Recent queries ────────────────────────────────────────────────── */}
      {recentQueries.length > 0 && (
        <div className="card animate-slide-up" style={{ animationDelay: '100ms' }}>
          <div style={{
            display: 'flex', justifyContent: 'space-between', alignItems: 'center',
            marginBottom: '12px',
          }}>
            <p className="aura-label">Recent Queries</p>
            <span className="badge">{recentQueries.length}</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', maxHeight: '280px', overflowY: 'auto' }}>
            {recentQueries.slice(0, 12).map((r: Query, i: number) => (
              <div
                key={`${r.query}-${r.timestamp ?? i}`}
                style={{
                  padding: '8px 12px',
                  borderRadius: 'var(--radius-sm)',
                  background: 'rgba(255,255,255,0.02)',
                  border: '1px solid var(--glass-border)',
                  display: 'flex', alignItems: 'center', gap: '10px',
                  transition: 'all 300ms var(--ease)',
                }}
                onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(255,255,255,0.04)')}
                onMouseLeave={(e) => (e.currentTarget.style.background = 'rgba(255,255,255,0.02)')}
              >
                {/* rank */}
                <span style={{
                  fontFamily: 'JetBrains Mono', fontSize: '9px',
                  color: 'var(--aura-text-secondary)', opacity: 0.3, flexShrink: 0,
                  width: 16, textAlign: 'right',
                }}>
                  {i + 1}
                </span>
                <span style={{
                  fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
                  color: 'var(--aura-text-primary)', flex: 1,
                  whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
                }}>
                  {r.query}
                </span>
                <span className="badge" style={{ flexShrink: 0 }}>{r.mode || 'auto'}</span>
                {r.score && (
                  <span className={
                    r.score.overall >= 0.7 ? 'score-badge-high' :
                    r.score.overall >= 0.4 ? 'score-badge-mid' : 'score-badge-low'
                  } style={{ flexShrink: 0 }}>
                    {(r.score.overall * 100).toFixed(0)}%
                  </span>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

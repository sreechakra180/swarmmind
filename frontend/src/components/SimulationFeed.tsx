import { useSimulationStore } from "@/stores/simulationStore";
import { useRef, useEffect, useState } from "react";
import { Copy, CheckCheck } from "lucide-react";

const ROLE_COLORS: Record<string, string> = {
  analyst:    "#6B7280",
  critic:     "#EF4444",
  creative:   "#A855F7",
  expert:     "#F59E0B",
  moderator:  "#10B981",
  contrarian: "#F97316",
  comedian:   "#EC4899",
  empath:     "#14B8A6",
  strategist: "#6366F1",
  historian:  "#8B5CF6",
  optimist:   "#22C55E",
  realist:    "#64748B",
};

const ACTION_COLORS: Record<string, string> = {
  challenge:   "#ef4444",
  counter:     "#f87171",
  support:     "#10b981",
  empathize:   "#14b8a6",
  refine:      "#a855f7",
  joke:        "#ec4899",
  historicize: "#8b5cf6",
  strategize:  "#6366f1",
  fact_check:  "#06b6d4",
  research:    "#eab308",
  alliance:    "#34d399",
  debate:      "#fb923c",
};

const FILTER_OPTIONS = [
  { key: 'all',       label: 'All' },
  { key: 'challenge', label: 'Challenge' },
  { key: 'support',   label: 'Support' },
  { key: 'research',  label: 'Research' },
  { key: 'refine',    label: 'Refine' },
];

export default function SimulationFeed() {
  const { currentSimulation, isRunning } = useSimulationStore();
  const scrollRef = useRef<HTMLDivElement>(null);
  const [filter, setFilter] = useState<string>('all');
  const [copied, setCopied] = useState(false);

  const allInteractions = currentSimulation?.interactions ?? [];
  const snapshots = currentSimulation?.consensus_snapshots ?? [];
  const latestConsensus = snapshots.length > 0 ? snapshots[snapshots.length - 1] : null;

  const interactions = filter === 'all'
    ? allInteractions
    : allInteractions.filter(ix => ix.interaction_type?.toLowerCase() === filter);

  const getRole = (agentId: string) => {
    const agent = currentSimulation?.agents.find(a => a.agent_id === agentId);
    return agent?.expertise_domains?.[0] ?? 'agent';
  };

  // Auto-scroll to bottom
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [interactions.length]);

  const handleCopy = () => {
    const text = allInteractions.map(ix =>
      `[${ix.interaction_type?.toUpperCase()}] ${ix.source_agent_id} → ${ix.target_agent_id ?? 'broadcast'}: ${ix.content}`
    ).join('\n\n');
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="glass-surface" style={{
      height: '100%', minHeight: '620px', display: 'flex', flexDirection: 'column',
      padding: 0, overflow: 'hidden',
    }}>
      {/* Header */}
      <div style={{
        padding: '10px 12px',
        borderBottom: '1px solid var(--glass-border)',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        flexShrink: 0,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <span className="aura-label">Live Feed</span>
          {isRunning && (
            <span style={{
              width: 5, height: 5, borderRadius: '50%',
              background: 'var(--accent)',
              boxShadow: '0 0 5px var(--accent)',
              display: 'inline-block',
              animation: 'live-pulse 1.4s ease-in-out infinite',
            }} />
          )}
          {latestConsensus && (
            <span className="badge" style={{ fontSize: '9px', marginLeft: '2px' }}>
              {(latestConsensus.consensus_strength * 100).toFixed(0)}% consensus
            </span>
          )}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
          <span style={{
            fontFamily: 'JetBrains Mono', fontSize: '9px',
            color: 'var(--aura-text-secondary)', opacity: 0.4,
          }}>
            {interactions.length}/{allInteractions.length}
          </span>
          <button
            onClick={handleCopy}
            className="btn-icon"
            title="Copy all interactions"
            style={{ width: 24, height: 24 }}
          >
            {copied
              ? <CheckCheck style={{ width: 11, height: 11, color: '#10B981' }} />
              : <Copy style={{ width: 11, height: 11 }} />
            }
          </button>
        </div>
      </div>

      {/* Filter tabs */}
      <div style={{
        display: 'flex', gap: '3px', padding: '6px 8px',
        borderBottom: '1px solid var(--glass-border)',
        overflowX: 'auto', flexShrink: 0,
      }}>
        {FILTER_OPTIONS.map(({ key, label }) => (
          <button
            key={key}
            onClick={() => setFilter(key)}
            style={{
              fontFamily: 'Inter', fontWeight: 400, fontSize: '9px',
              padding: '3px 8px',
              borderRadius: 'var(--radius-pill)',
              border: `1px solid ${filter === key ? 'var(--accent-border)' : 'var(--glass-border)'}`,
              background: filter === key ? 'var(--accent-glow-sm)' : 'transparent',
              color: filter === key ? 'var(--accent-text)' : 'var(--aura-text-secondary)',
              cursor: 'pointer',
              transition: 'all 200ms var(--ease)',
              whiteSpace: 'nowrap',
              letterSpacing: '0.04em',
            }}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Feed body */}
      <div ref={scrollRef} style={{ flex: 1, overflowY: 'auto', padding: '5px' }}>
        {interactions.length === 0 && (
          <p style={{
            textAlign: 'center', padding: '40px 20px',
            fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
            color: 'var(--aura-text-secondary)', opacity: 0.4,
          }}>
            {allInteractions.length === 0
              ? 'Start a simulation to see real-time updates'
              : 'No interactions match this filter'}
          </p>
        )}

        {interactions.map((ix, i) => {
          const srcRole = getRole(ix.source_agent_id);
          const tgtRole = ix.target_agent_id ? getRole(ix.target_agent_id) : '';
          const actionColor = ACTION_COLORS[ix.interaction_type?.toLowerCase() ?? ''] || 'var(--aura-text-secondary)';
          const srcColor = ROLE_COLORS[srcRole] || 'var(--aura-text-secondary)';
          const tgtColor = ROLE_COLORS[tgtRole] || 'var(--aura-text-secondary)';

          return (
            <div
              key={i}
              className="animate-fade-in"
              style={{
                marginBottom: '4px',
                padding: '8px 10px',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(255,255,255,0.012)',
                border: '1px solid var(--glass-border)',
                borderLeft: `2px solid ${actionColor}40`,
                transition: 'background 250ms var(--ease)',
              }}
              onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(255,255,255,0.028)')}
              onMouseLeave={(e) => (e.currentTarget.style.background = 'rgba(255,255,255,0.012)')}
            >
              {/* Agent line */}
              <div style={{
                display: 'flex', alignItems: 'center', gap: '4px',
                flexWrap: 'wrap',
                fontFamily: 'JetBrains Mono', fontSize: '9px',
                marginBottom: '4px',
              }}>
                {/* Source avatar dot */}
                <span style={{
                  width: 6, height: 6, borderRadius: '50%',
                  background: srcColor, flexShrink: 0,
                  boxShadow: `0 0 4px ${srcColor}80`,
                }} />
                <span style={{ color: srcColor }}>
                  {ix.source_agent_id.slice(0, 8)}
                  {srcRole !== 'agent' && (
                    <span style={{ opacity: 0.5 }}> ·{srcRole}</span>
                  )}
                </span>

                {ix.target_agent_id && (
                  <>
                    <span style={{ color: 'var(--aura-text-secondary)', opacity: 0.3 }}>→</span>
                    <span style={{
                      width: 6, height: 6, borderRadius: '50%',
                      background: tgtColor, flexShrink: 0,
                    }} />
                    <span style={{ color: tgtColor }}>
                      {ix.target_agent_id.slice(0, 8)}
                      {tgtRole !== 'agent' && (
                        <span style={{ opacity: 0.5 }}> ·{tgtRole}</span>
                      )}
                    </span>
                  </>
                )}

                {/* Action badge */}
                <span style={{
                  marginLeft: 'auto',
                  fontSize: '8px', fontWeight: 500,
                  padding: '1px 5px', borderRadius: '9999px',
                  background: `${actionColor}14`,
                  border: `1px solid ${actionColor}28`,
                  color: actionColor,
                  textTransform: 'uppercase',
                  letterSpacing: '0.05em',
                  fontFamily: 'Inter',
                }}>
                  {ix.interaction_type}
                </span>

                {ix.round != null && ix.round > 0 && (
                  <span style={{
                    fontSize: '8px', color: 'var(--aura-text-secondary)',
                    opacity: 0.35, fontFamily: 'Inter',
                  }}>
                    R{ix.round}
                  </span>
                )}

                {ix.sentiment != null && (
                  <span style={{
                    fontSize: '9px',
                    color: ix.sentiment > 0 ? '#6ee7b7' : ix.sentiment < 0 ? '#fca5a5' : 'var(--aura-text-secondary)',
                  }}>
                    {ix.sentiment > 0 ? '▲' : ix.sentiment < 0 ? '▼' : '—'}
                  </span>
                )}
              </div>

              {/* Content */}
              <p style={{
                fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
                lineHeight: '16px', color: 'var(--aura-text-primary)',
                opacity: 0.82, margin: 0,
              }}>
                {ix.content}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}

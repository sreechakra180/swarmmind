import { useState, useEffect } from 'react';
import { useSimulation } from '../hooks/useSimulation';
import AgentNetworkGraph from '../components/AgentNetworkGraph';
import ConsensusVisualization from '../components/ConsensusVisualization';
import SimulationFeed from '../components/SimulationFeed';
import KnowledgeBasePanel from '../components/KnowledgeBasePanel';
import AgentStatsBar from '../components/AgentStatsBar';
import { useToast } from '@/stores/toastStore';
import { Play, Loader2, X } from 'lucide-react';

export default function SimulationView() {
  const [query, setQuery] = useState('');
  const [agentCount, setAgentCount] = useState(100);
  const { startSimulation, simulation, isRunning } = useSimulation();
  const toast = useToast();

  // Backend health check on mount
  useEffect(() => {
    fetch('/api/health').catch(() => {
      toast.error('Backend offline', 'Start the backend with: python -m uvicorn backend.main:app --port 8000');
    });
  }, []);

  const handleStart = async () => {
    if (!query.trim()) return;
    try {
      await startSimulation(query, agentCount);
      toast.info('Simulation started', `${agentCount} agents · "${query.slice(0, 50)}…"`);
    } catch {
      toast.error('Simulation failed', 'Check that the backend is running on port 8000.');
    }
  };

  const statusLabel = simulation?.status === 'researching'
    ? 'Researching'
    : simulation?.status === 'debating'
      ? 'Debating'
      : simulation?.status === 'completed'
        ? 'Completed'
        : 'Idle';

  const statusColor = simulation?.status === 'completed'
    ? '#6ee7b7'
    : simulation?.status === 'researching'
      ? 'var(--accent-amber)'
      : simulation?.status === 'debating'
        ? 'var(--accent-text)'
        : 'var(--aura-text-secondary)';

  const roundProgress = simulation
    ? ((simulation.round ?? 0) / (simulation.maxRounds ?? 6)) * 100
    : 0;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>

      {/* ── Hero / Query Panel ──────────────────────────────────────────── */}
      <div className="glass-surface hero-grid" style={{ padding: '24px 28px', position: 'relative' }}>
        <div style={{ position: 'relative', zIndex: 1 }}>
          <div style={{ marginBottom: '4px' }}>
            <span className="badge-accent" style={{ marginBottom: '10px', display: 'inline-flex' }}>
              Multi-Agent Swarm
            </span>
          </div>
          <h1 style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '28px',
            letterSpacing: '-0.03em', color: 'var(--aura-text-primary)',
            margin: '6px 0 4px',
          }}>
            Simulation
          </h1>
          <p style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '12px',
            color: 'var(--aura-text-secondary)', marginBottom: '18px', opacity: 0.6,
          }}>
            Reality-grounded multi-agent swarm intelligence — up to 500 agents debate your topic
          </p>

          {/* Query row */}
          <div style={{ display: 'flex', gap: '8px', alignItems: 'flex-end' }}>
            <div style={{ flex: 1 }}>
              <label className="aura-label" style={{ display: 'block', marginBottom: '6px' }}>Topic</label>
              <div style={{ position: 'relative' }}>
                <input
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Enter a topic for agents to debate…"
                  className="input-terminal"
                  onKeyDown={(e) => e.key === 'Enter' && handleStart()}
                  style={{ paddingRight: query ? '34px' : '14px' }}
                />
                {query && (
                  <button
                    type="button"
                    onClick={() => setQuery('')}
                    style={{
                      position: 'absolute', right: '10px', top: '50%', transform: 'translateY(-50%)',
                      background: 'none', border: 'none', cursor: 'pointer', padding: '2px',
                      color: 'var(--aura-text-secondary)', opacity: 0.5, display: 'flex',
                      alignItems: 'center', lineHeight: 1,
                    }}
                  >
                    <X style={{ width: 12, height: 12 }} />
                  </button>
                )}
              </div>
            </div>

            <div style={{ flexShrink: 0 }}>
              <label className="aura-label" style={{ display: 'block', marginBottom: '6px' }}>Agents</label>
              <select
                value={agentCount}
                onChange={(e) => setAgentCount(Number(e.target.value))}
                className="input"
                style={{ width: '90px', height: '42px', cursor: 'pointer' }}
              >
                <option value={50}>50</option>
                <option value={100}>100</option>
                <option value={200}>200</option>
                <option value={500}>500</option>
              </select>
            </div>

            <button
              onClick={handleStart}
              disabled={isRunning || !query.trim()}
              className="btn-accent"
              style={{ height: '42px', padding: '0 20px', display: 'flex', alignItems: 'center', gap: '7px', flexShrink: 0 }}
            >
              {isRunning ? (
                <Loader2 style={{ width: 13, height: 13, animation: 'spin-slow 1s linear infinite' }} />
              ) : (
                <Play style={{ width: 13, height: 13 }} />
              )}
              {isRunning ? 'Running…' : 'Start Simulation'}
            </button>
          </div>
        </div>
      </div>

      {/* ── Agent Stats Bar ─────────────────────────────────────────────── */}
      {simulation && <AgentStatsBar />}

      {/* ── Status Bar ──────────────────────────────────────────────────── */}
      {simulation && (
        <div className="glass-surface animate-fade-in" style={{
          padding: '8px 16px',
          display: 'flex', alignItems: 'center', gap: '12px',
        }}>
          {/* Status dot + label */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{
              width: 6, height: 6, borderRadius: '50%',
              background: statusColor,
              boxShadow: `0 0 6px ${statusColor}`,
              flexShrink: 0,
              ...(isRunning ? { animation: 'live-pulse 1.4s ease-in-out infinite' } : {}),
            }} />
            <span style={{
              fontFamily: 'Inter', fontWeight: 400, fontSize: '11px',
              color: statusColor,
            }}>
              {statusLabel}
            </span>
          </div>

          {/* Progress bar */}
          <div className="progress-track">
            <div className="progress-fill" style={{ width: `${roundProgress}%` }} />
          </div>

          {/* Round counter */}
          <span style={{
            fontFamily: 'JetBrains Mono', fontWeight: 400, fontSize: '10px',
            color: 'var(--aura-text-secondary)', whiteSpace: 'nowrap', flexShrink: 0,
          }}>
            Round {simulation.round ?? 0} / {simulation.maxRounds ?? 6}
          </span>
        </div>
      )}

      {/* ── Knowledge Base Panel ─────────────────────────────────────────── */}
      {simulation && (
        <KnowledgeBasePanel simulation={simulation} />
      )}

      {/* ── Main Grid: Network + Feed ────────────────────────────────────── */}
      {simulation && (
        <div style={{ display: 'flex', gap: '8px' }}>
          {/* Left: Graph + Consensus stacked */}
          <div style={{ flex: 2, display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div className="glass-surface animate-slide-up" style={{ padding: '12px' }}>
              <h2 className="aura-label" style={{ marginBottom: '10px' }}>Agent Network</h2>
              <AgentNetworkGraph simulation={simulation} width={700} height={420} />
            </div>
            <div className="animate-slide-up" style={{ animationDelay: '80ms' }}>
              <ConsensusVisualization simulation={simulation} />
            </div>
          </div>

          {/* Right: Live Feed */}
          <div style={{ flex: 1, minWidth: '300px' }} className="animate-slide-up">
            <SimulationFeed />
          </div>
        </div>
      )}

      {/* ── Final Consensus ──────────────────────────────────────────────── */}
      {simulation?.final_consensus && (
        <div className="card-accent animate-slide-up border-glow-active" style={{ padding: '24px' }}>
          <div style={{
            display: 'flex', justifyContent: 'space-between', alignItems: 'center',
            marginBottom: '14px',
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '14px' }}>⬡</span>
              <h2 className="aura-label" style={{ color: 'var(--accent-text)', letterSpacing: '0.12em' }}>
                Final AGI Consensus
              </h2>
            </div>
            <span className="badge-accent" style={{ fontSize: '11px', fontWeight: 500 }}>
              {simulation.final_consensus.confidence}% Confidence
            </span>
          </div>

          <p style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '16px',
            lineHeight: '26px', color: 'var(--aura-text-primary)',
            marginBottom: '18px',
          }}>
            {simulation.final_consensus.decision}
          </p>

          {simulation.final_consensus.top_reasons?.length > 0 && (
            <div>
              <h3 className="aura-label" style={{ marginBottom: '8px', color: 'var(--accent-text)', opacity: 0.6 }}>
                Top Reasons
              </h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
                {simulation.final_consensus.top_reasons.map((reason, idx) => (
                  <div key={idx} style={{
                    display: 'flex', alignItems: 'flex-start', gap: '8px',
                    fontFamily: 'Inter', fontWeight: 300, fontSize: '12px',
                    lineHeight: '18px', color: 'var(--aura-text-secondary)',
                  }}>
                    <span style={{ color: 'var(--accent)', flexShrink: 0, marginTop: '2px', fontSize: '10px' }}>
                      ◈
                    </span>
                    <span>{reason}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

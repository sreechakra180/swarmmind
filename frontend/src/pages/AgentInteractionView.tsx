import { useParams } from 'react-router-dom';
import { useSimulationStore } from '../stores/simulationStore';
import type { SimulationAgent } from '../types';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer,
} from 'recharts';
import { Users } from 'lucide-react';

const TRAIT_COLORS: Record<string, string> = {
  openness:          '#7C3AED',
  conscientiousness: '#06B6D4',
  extraversion:      '#10B981',
  agreeableness:     '#F59E0B',
  neuroticism:       '#F43F5E',
};

function emotionEmoji(emotion?: string): string {
  const map: Record<string, string> = {
    confident: '😎', curious: '🤔', skeptical: '🤨', excited: '🤩',
    calm: '😌', frustrated: '😤', neutral: '😐',
  };
  return map[emotion || 'neutral'] || '😐';
}

export default function AgentInteractionView() {
  const { agentId } = useParams<{ agentId: string }>();
  const { currentSimulation } = useSimulationStore();

  const agent = currentSimulation?.agents.find((a) => a.agent_id === agentId);

  if (!agent) {
    return (
      <div style={{ maxWidth: '900px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        <div>
          <span className="badge-accent" style={{ marginBottom: '10px', display: 'inline-flex' }}>Agents</span>
          <h1 className="page-title" style={{ marginTop: '8px' }}>Agent Explorer</h1>
          <p style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '12px',
            color: 'var(--aura-text-secondary)', marginTop: '6px', opacity: 0.6,
          }}>
            Deep-dive into an individual agent's personality, memory, and interactions
          </p>
        </div>

        <div className="glass-surface" style={{
          padding: '48px 32px', textAlign: 'center',
          display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px',
        }}>
          <Users style={{ width: 28, height: 28, color: 'var(--aura-text-secondary)', opacity: 0.3 }} />
          <p style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '13px',
            color: 'var(--aura-text-secondary)', opacity: 0.5,
          }}>
            Select an agent from the Simulation graph to inspect it here
          </p>
        </div>
      </div>
    );
  }

  const interactions = currentSimulation?.interactions.filter(
    (ix) => ix.source_agent_id === agentId || ix.target_agent_id === agentId
  ) || [];

  const emotionHistory = agent.emotion_history || [];
  const emotionChartData = emotionHistory.map((e: { valence?: number; arousal?: number }, i: number) => ({
    step: i + 1,
    valence: Math.round(((e.valence ?? 0.5) * 100)),
    arousal:  Math.round(((e.arousal  ?? 0.5) * 100)),
  }));

  const biasEntries = Object.entries(agent.personality?.biases || {} as Record<string, number | string>);
  const memoryItems = agent.memory?.slice(-10) || [];

  const agentName = agent.personality?.name || `Agent ${agent.agent_id.slice(0, 8)}`;

  return (
    <div style={{ maxWidth: '900px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {/* Page header */}
      <div className="animate-fade-in">
        <span className="badge-accent" style={{ marginBottom: '10px', display: 'inline-flex' }}>Agent Profile</span>
        <h1 className="page-title" style={{ marginTop: '8px' }}>{agentName}</h1>
        <p style={{
          fontFamily: 'Inter', fontWeight: 300, fontSize: '12px',
          color: 'var(--aura-text-secondary)', marginTop: '6px', opacity: 0.6,
        }}>
          Personality, memory, and interaction deep-dive
        </p>
      </div>

      {/* Summary strip */}
      <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }} className="animate-slide-up">
        <div className="stat-card" style={{ flex: '1 1 120px' }}>
          <span className="stat-value">{interactions.length}</span>
          <span className="stat-label">Interactions</span>
        </div>
        <div className="stat-card" style={{ flex: '1 1 120px' }}>
          <span className="stat-value">{Math.round((agent.influence_score ?? 0) * 100)}%</span>
          <span className="stat-label">Influence</span>
        </div>
        <div className="stat-card" style={{ flex: '1 1 120px' }}>
          <span className="stat-value">{emotionEmoji(agent.emotional_state)}</span>
          <span className="stat-label">{agent.emotional_state ?? 'Neutral'}</span>
        </div>
        <div className="stat-card" style={{ flex: '1 1 120px' }}>
          <span className="stat-value">{memoryItems.length}</span>
          <span className="stat-label">Memories</span>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(380px, 1fr))', gap: '10px' }}>
        {/* Personality */}
        <div className="card animate-slide-up" style={{ animationDelay: '40ms' }}>
          <p className="aura-label" style={{ marginBottom: '14px' }}>Personality (Big 5)</p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {(['openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism'] as const).map((trait) => {
              const val = (agent.personality?.[trait] as number) ?? 0.5;
              const pct = Math.round(val * 100);
              const color = TRAIT_COLORS[trait];
              return (
                <div key={trait}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                    <span style={{
                      fontFamily: 'Inter', fontWeight: 400, fontSize: '11px',
                      color: 'var(--aura-text-secondary)', textTransform: 'capitalize',
                    }}>
                      {trait}
                    </span>
                    <span style={{
                      fontFamily: 'JetBrains Mono', fontWeight: 500, fontSize: '11px',
                      color,
                    }}>
                      {pct}%
                    </span>
                  </div>
                  <div className="trait-bar-track">
                    <div style={{
                      width: `${pct}%`, height: '100%',
                      borderRadius: 'var(--radius-pill)',
                      background: `linear-gradient(90deg, ${color}60, ${color})`,
                      transition: 'width 800ms var(--ease)',
                    }} />
                  </div>
                </div>
              );
            })}
          </div>

          {/* Domains */}
          {agent.expertise_domains?.length > 0 && (
            <div style={{ marginTop: '14px' }}>
              <p className="aura-label" style={{ marginBottom: '6px' }}>Expertise</p>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                {agent.expertise_domains.map((d) => (
                  <span key={d} className="badge-accent" style={{ fontSize: '9px' }}>{d}</span>
                ))}
              </div>
            </div>
          )}

          {/* Biases */}
          {biasEntries.length > 0 && (
            <div style={{ marginTop: '14px' }}>
              <p className="aura-label" style={{ marginBottom: '6px' }}>Biases</p>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
                {biasEntries.map(([key, val]) => (
                  <div key={key} style={{
                    display: 'flex', justifyContent: 'space-between',
                    fontFamily: 'Inter', fontSize: '11px',
                    color: 'var(--aura-text-secondary)',
                  }}>
                    <span style={{ textTransform: 'capitalize' }}>{key}</span>
                    <span style={{ fontFamily: 'JetBrains Mono', color: 'var(--aura-text-primary)', fontSize: '10px' }}>
                      {typeof val === 'number' ? val.toFixed(2) : String(val)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Emotional state */}
        <div className="card animate-slide-up" style={{ animationDelay: '60ms' }}>
          <p className="aura-label" style={{ marginBottom: '14px' }}>Emotional State</p>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '16px' }}>
            <span style={{ fontSize: '32px' }}>{emotionEmoji(agent.emotional_state)}</span>
            <div>
              <p style={{
                fontFamily: 'Inter', fontWeight: 300, fontSize: '18px',
                color: 'var(--aura-text-primary)', textTransform: 'capitalize',
                margin: '0 0 4px',
              }}>
                {agent.emotional_state ?? 'Neutral'}
              </p>
              <span className="badge">
                {Math.round((agent.influence_score ?? 0) * 100)}% influence
              </span>
            </div>
          </div>

          {emotionChartData.length > 1 ? (
            <ResponsiveContainer width="100%" height={150}>
              <LineChart data={emotionChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                <XAxis dataKey="step" stroke="var(--aura-text-secondary)" fontSize={9}
                  fontFamily="Inter" tickLine={false} axisLine={{ stroke: 'rgba(255,255,255,0.06)' }} />
                <YAxis stroke="var(--aura-text-secondary)" fontSize={9}
                  fontFamily="Inter" domain={[0, 100]} tickLine={false} axisLine={{ stroke: 'rgba(255,255,255,0.06)' }} />
                <Tooltip
                  contentStyle={{
                    background: 'rgba(0,0,0,0.85)', backdropFilter: 'blur(12px)',
                    border: '1px solid rgba(255,255,255,0.08)', borderRadius: '12px',
                    fontFamily: 'Inter', fontSize: '11px', color: 'var(--aura-text-primary)',
                  }}
                />
                <Line type="monotone" dataKey="valence" stroke="#7C3AED" strokeWidth={1.5} dot={false} name="Valence" />
                <Line type="monotone" dataKey="arousal"  stroke="#06B6D4" strokeWidth={1.5} dot={false} name="Arousal" />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <p style={{
              fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
              color: 'var(--aura-text-secondary)', opacity: 0.4, marginTop: '16px',
            }}>
              No emotion history yet
            </p>
          )}
        </div>

        {/* Interactions */}
        <div className="card animate-slide-up" style={{ animationDelay: '80ms' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
            <p className="aura-label">Interactions</p>
            <span className="badge">{interactions.length}</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', maxHeight: '300px', overflowY: 'auto' }}>
            {interactions.length === 0 ? (
              <p style={{
                fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
                color: 'var(--aura-text-secondary)', opacity: 0.4,
              }}>
                No interactions yet
              </p>
            ) : (
              interactions.slice(-20).map((ix, i) => {
                const typeColor = ix.interaction_type === 'challenge' ? '#ef4444'
                  : ix.interaction_type === 'support' ? '#10b981'
                  : '#7C3AED';
                return (
                  <div key={i} style={{
                    padding: '6px 8px',
                    borderRadius: 'var(--radius-sm)',
                    background: 'rgba(255,255,255,0.02)',
                    border: '1px solid var(--glass-border)',
                    borderLeft: `2px solid ${typeColor}50`,
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '3px' }}>
                      <span style={{
                        fontSize: '8px', fontWeight: 500, padding: '1px 5px',
                        borderRadius: '9999px', fontFamily: 'Inter',
                        background: `${typeColor}14`, border: `1px solid ${typeColor}28`,
                        color: typeColor, textTransform: 'uppercase', letterSpacing: '0.04em',
                      }}>
                        {ix.interaction_type}
                      </span>
                      <span style={{
                        fontFamily: 'JetBrains Mono', fontSize: '9px',
                        color: 'var(--aura-text-secondary)', opacity: 0.4,
                      }}>
                        {ix.source_agent_id === agentId ? '→' : '←'} {ix.target_agent_id?.slice(0, 8) ?? '?'}
                      </span>
                    </div>
                    <p style={{
                      fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
                      color: 'var(--aura-text-primary)', margin: 0, opacity: 0.85,
                    }}>
                      {ix.content}
                    </p>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Memory */}
        <div className="card animate-slide-up" style={{ animationDelay: '100ms' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
            <p className="aura-label">Memory</p>
            <span className="badge">{memoryItems.length}</span>
          </div>
          {memoryItems.length === 0 ? (
            <p style={{
              fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
              color: 'var(--aura-text-secondary)', opacity: 0.4,
            }}>
              No memories formed yet
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', maxHeight: '300px', overflowY: 'auto' }}>
              {memoryItems.map((mem, i) => (
                <div key={i} style={{
                  padding: '6px 8px',
                  borderRadius: 'var(--radius-sm)',
                  background: 'rgba(255,255,255,0.02)',
                  border: '1px solid var(--glass-border)',
                }}>
                  <p style={{
                    fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
                    color: 'var(--aura-text-primary)', margin: 0, opacity: 0.85,
                  }}>
                    {mem.content}
                  </p>
                  {mem.strength !== undefined && (
                    <div style={{ marginTop: '5px' }}>
                      <div className="trait-bar-track">
                        <div style={{
                          width: `${Math.round(mem.strength * 100)}%`, height: '100%',
                          borderRadius: 'var(--radius-pill)',
                          background: 'linear-gradient(90deg, var(--accent-2), var(--accent))',
                        }} />
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

import type { Simulation } from "../types";

const SECTIONS = [
  { key: "key_facts",              icon: "◆", label: "Key Facts",              color: "#6B7280" },
  { key: "relevant_case_studies",  icon: "◇", label: "Case Studies",           color: "#76688D" },
  { key: "statistical_evidence",   icon: "▣", label: "Statistical Evidence",   color: "#9CA3AF" },
  { key: "conflicting_evidence",   icon: "⬡", label: "Conflicting Evidence",   color: "#F59E0B" },
  { key: "uncertainties",          icon: "○", label: "Uncertainties",           color: "#EF4444" },
  { key: "expert_opinions",        icon: "△", label: "Expert Opinions",        color: "#06B6D4" },
] as const;

interface Props {
  simulation: Simulation;
}

export default function KnowledgeBasePanel({ simulation }: Props) {
  const kb = simulation.knowledge_base;

  if (!kb) {
    if (simulation.status === "researching") {
      return (
        <div className="glass-surface animate-aura-glow" style={{
          padding: '16px 20px', display: 'flex', alignItems: 'center', gap: '12px',
          borderColor: 'rgba(234,179,8,0.12)',
        }}>
          <span style={{ fontSize: '16px', opacity: 0.6 }}>◎</span>
          <div>
            <span className="aura-label" style={{ color: '#eab308' }}>
              Reality Grounding In Progress
            </span>
            <p style={{
              fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
              color: 'var(--aura-text-secondary)', marginTop: '2px', opacity: 0.6,
            }}>
              Decomposing query → Retrieving knowledge → Building truth base
            </p>
          </div>
        </div>
      );
    }
    return null;
  }

  return (
    <div className="glass-surface animate-slide-up" style={{ padding: '12px' }}>
      {/* Header */}
      <div style={{
        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        marginBottom: '8px',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <span style={{ fontSize: '12px', opacity: 0.4 }}>◉</span>
          <span className="aura-label">Shared Knowledge Base</span>
        </div>
        {kb.domains && kb.domains.length > 0 && (
          <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
            {kb.domains.map((d, i) => (
              <span key={i} className="badge" style={{ fontSize: '9px' }}>
                {d}
              </span>
            ))}
          </div>
        )}
      </div>

      {kb.core_topic && (
        <p style={{
          fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
          color: 'var(--aura-text-secondary)', marginBottom: '8px',
          fontStyle: 'italic', opacity: 0.6,
        }}>
          {kb.core_topic}
        </p>
      )}

      {/* Grid of sections */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
        gap: '6px',
      }}>
        {SECTIONS.map(({ key, icon, label, color }) => {
          const items = kb[key as keyof typeof kb] as string[] | undefined;
          if (!items || items.length === 0) return null;
          return (
            <div key={key} style={{
              borderRadius: 'var(--radius)',
              background: `${color}06`,
              border: `1px solid ${color}18`,
              padding: '8px',
            }}>
              <div style={{
                display: 'flex', alignItems: 'center', gap: '4px',
                marginBottom: '6px',
              }}>
                <span style={{ fontSize: '10px', color, opacity: 0.7 }}>{icon}</span>
                <span className="aura-label" style={{ color, opacity: 0.9 }}>{label}</span>
                <span style={{
                  marginLeft: 'auto', fontSize: '9px',
                  color: 'var(--aura-text-secondary)', opacity: 0.4,
                }}>
                  {items.length}
                </span>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
                {items.map((item, idx) => (
                  <div key={idx} style={{
                    fontFamily: 'Inter', fontWeight: 300, fontSize: '10px',
                    lineHeight: '14px', color: 'var(--aura-text-primary)',
                    opacity: 0.7, display: 'flex', gap: '6px',
                  }}>
                    <span style={{ color, opacity: 0.4, flexShrink: 0 }}>·</span>
                    <span>{item}</span>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

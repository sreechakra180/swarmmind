import { useQueryStore } from "@/stores/queryStore";
import ScoreBadge from "./ScoreBadge";
import type { QueryResponse, ScoreResult, Source } from "../types";
import { AlertCircle, MessageSquare } from "lucide-react";

export default function ResponseDisplay() {
  const { currentResponse, error } = useQueryStore();

  if (error) {
    return (
      <div className="card animate-fade-in" style={{
        borderColor: 'rgba(244,63,94,0.25)',
        background: 'rgba(244,63,94,0.06)',
        display: 'flex', alignItems: 'flex-start', gap: '10px',
      }}>
        <AlertCircle style={{ width: 15, height: 15, color: '#F43F5E', flexShrink: 0, marginTop: 1 }} />
        <div>
          <p style={{ fontFamily: 'Inter', fontWeight: 400, fontSize: '12px', color: '#fca5a5', margin: '0 0 2px' }}>
            Query Error
          </p>
          <p style={{ fontFamily: 'Inter', fontWeight: 300, fontSize: '11px', color: 'var(--aura-text-secondary)', margin: 0 }}>
            {error}
          </p>
        </div>
      </div>
    );
  }

  if (!currentResponse) {
    return (
      <div className="card" style={{
        display: 'flex', flexDirection: 'column', alignItems: 'center',
        justifyContent: 'center', padding: '40px 20px', gap: '10px',
      }}>
        <MessageSquare style={{ width: 24, height: 24, color: 'var(--aura-text-secondary)', opacity: 0.2 }} />
        <p style={{
          fontFamily: 'Inter', fontWeight: 300, fontSize: '12px',
          color: 'var(--aura-text-secondary)', opacity: 0.4, margin: 0,
        }}>
          Submit a query to see results
        </p>
      </div>
    );
  }

  const { response, mode, score, sources }: QueryResponse = currentResponse;
  const { overall, confidence, metrics, training_decision }: ScoreResult = score;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }} className="animate-fade-in">
      {/* Mode & scores strip */}
      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '6px' }}>
        <span className="badge-accent" style={{ fontSize: '9px' }}>{mode}</span>
        <span className="badge">confidence: {(confidence * 100).toFixed(0)}%</span>
        <ScoreBadge score={overall} label="Overall" />
        {training_decision && (
          <span className="badge" style={{ fontSize: '9px' }}>{training_decision}</span>
        )}
      </div>

      {/* Response body */}
      <div className="card">
        <div style={{
          fontFamily: 'Inter', fontWeight: 300, fontSize: '13px',
          color: 'var(--aura-text-primary)', lineHeight: '22px',
          display: 'flex', flexDirection: 'column', gap: '8px',
        }}>
          {response.split("\n").filter(Boolean).map((line: string, i: number) => (
            <p key={i} style={{ margin: 0 }}>{line}</p>
          ))}
        </div>
      </div>

      {/* Score breakdown */}
      <div className="card">
        <p className="aura-label" style={{ marginBottom: '12px' }}>Score Breakdown</p>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(100px, 1fr))', gap: '10px' }}>
          {Object.entries(metrics).map(([key, val]: [string, number]) => {
            const pct = val * 100;
            const color = pct >= 75 ? '#10B981' : pct >= 50 ? '#F59E0B' : '#F43F5E';
            return (
              <div key={key} style={{ textAlign: 'center' }}>
                <div style={{
                  fontFamily: 'JetBrains Mono', fontWeight: 500, fontSize: '18px',
                  color, marginBottom: '3px',
                }}>
                  {pct.toFixed(0)}
                </div>
                <div style={{
                  fontFamily: 'Inter', fontWeight: 400, fontSize: '9px',
                  color: 'var(--aura-text-secondary)', textTransform: 'capitalize',
                  letterSpacing: '0.06em', marginBottom: '5px',
                }}>
                  {key.replace("_", " ")}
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
      </div>

      {/* Sources */}
      {sources.length > 0 && (
        <div className="card">
          <div style={{
            display: 'flex', justifyContent: 'space-between', alignItems: 'center',
            marginBottom: '10px',
          }}>
            <p className="aura-label">Sources</p>
            <span className="badge">{sources.length}</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
            {sources.slice(0, 5).map((s: Source, i: number) => (
              <div key={i} style={{
                padding: '7px 10px',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(255,255,255,0.02)',
                border: '1px solid var(--glass-border)',
                display: 'flex', alignItems: 'flex-start', gap: '8px',
              }}>
                <span style={{
                  fontFamily: 'JetBrains Mono', fontSize: '9px',
                  color: 'var(--accent-text)', opacity: 0.5, flexShrink: 0, marginTop: '2px',
                }}>
                  [{i + 1}]
                </span>
                <div style={{ flex: 1 }}>
                  <p style={{
                    fontFamily: 'Inter', fontWeight: 400, fontSize: '11px',
                    color: 'var(--aura-text-primary)', margin: '0 0 3px',
                  }}>
                    {s.title ?? s.source ?? "Untitled"}
                  </p>
                  {s.text && (
                    <p style={{
                      fontFamily: 'Inter', fontWeight: 300, fontSize: '10px',
                      color: 'var(--aura-text-secondary)', margin: 0, opacity: 0.6,
                    }}>
                      {s.text.slice(0, 120)}{s.text.length > 120 ? '…' : ''}
                    </p>
                  )}
                  {s.relevance_score !== undefined && (
                    <span className="badge" style={{ marginTop: '4px', fontSize: '9px' }}>
                      {(s.relevance_score * 100).toFixed(0)}% relevant
                    </span>
                  )}
                </div>
                {s.url && (
                  <a
                    href={s.url} target="_blank" rel="noopener noreferrer"
                    style={{
                      fontFamily: 'Inter', fontSize: '10px',
                      color: 'var(--accent-text)', textDecoration: 'none',
                      opacity: 0.65, flexShrink: 0,
                    }}
                  >
                    ↗
                  </a>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

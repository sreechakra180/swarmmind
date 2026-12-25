import { useQueryStore } from '../stores/queryStore';
import ResponseDisplay from '../components/ResponseDisplay';
import ScoreBadge from '../components/ScoreBadge';
import { FileText } from 'lucide-react';

export default function ReportView() {
  const { currentResponse } = useQueryStore();

  if (!currentResponse) {
    return (
      <div style={{ maxWidth: '800px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {/* Page header */}
        <div>
          <span className="badge-accent" style={{ marginBottom: '10px', display: 'inline-flex' }}>Report</span>
          <h1 className="page-title" style={{ marginTop: '8px' }}>Query Report</h1>
          <p style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '12px',
            color: 'var(--aura-text-secondary)', marginTop: '6px', opacity: 0.6,
          }}>
            Detailed breakdown of response quality and sources
          </p>
        </div>

        <div className="glass-surface" style={{
          padding: '48px 32px', textAlign: 'center',
          display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px',
        }}>
          <FileText style={{ width: 28, height: 28, color: 'var(--aura-text-secondary)', opacity: 0.3 }} />
          <p style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '13px',
            color: 'var(--aura-text-secondary)', opacity: 0.5,
          }}>
            Submit a query from the Dashboard to see its full report here
          </p>
        </div>
      </div>
    );
  }

  const { query, mode, score, sources } = currentResponse;
  const { overall, confidence, metrics, training_decision } = score;

  const trainingConfig = {
    store:  { label: 'Store as Training Data', color: '#10B981', bg: 'rgba(16,185,129,0.08)', border: 'rgba(16,185,129,0.2)' },
    review: { label: 'Store for Review',        color: '#F59E0B', bg: 'rgba(245,158,11,0.08)', border: 'rgba(245,158,11,0.2)' },
    discard:{ label: 'Discard',                 color: '#F43F5E', bg: 'rgba(244,63,94,0.08)',   border: 'rgba(244,63,94,0.2)'  },
  };
  const td = trainingConfig[training_decision as keyof typeof trainingConfig];

  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {/* Page header */}
      <div className="animate-fade-in">
        <span className="badge-accent" style={{ marginBottom: '10px', display: 'inline-flex' }}>Report</span>
        <h1 className="page-title" style={{ marginTop: '8px' }}>Query Report</h1>
        <p style={{
          fontFamily: 'Inter', fontWeight: 300, fontSize: '12px',
          color: 'var(--aura-text-secondary)', marginTop: '6px', opacity: 0.6,
        }}>
          Detailed breakdown of response quality and sources
        </p>
      </div>

      {/* Query summary card */}
      <div className="card animate-slide-up">
        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '16px' }}>
          <div style={{ flex: 1 }}>
            <p className="aura-label" style={{ marginBottom: '6px' }}>Query</p>
            <p style={{
              fontFamily: 'Inter', fontWeight: 300, fontSize: '14px',
              color: 'var(--aura-text-primary)', lineHeight: 1.5,
            }}>
              {query}
            </p>
            <div style={{ display: 'flex', gap: '6px', marginTop: '10px', flexWrap: 'wrap' }}>
              <span className="badge">mode: {mode}</span>
              <span className="badge">confidence: {(confidence * 100).toFixed(0)}%</span>
            </div>
          </div>
          <div style={{ flexShrink: 0 }}>
            <ScoreBadge score={overall} label="Overall" />
          </div>
        </div>
      </div>

      {/* Response */}
      <div className="card animate-slide-up" style={{ animationDelay: '40ms' }}>
        <p className="aura-label" style={{ marginBottom: '12px' }}>Response</p>
        <ResponseDisplay />
      </div>

      {/* Score breakdown */}
      {metrics && (
        <div className="card animate-slide-up" style={{ animationDelay: '60ms' }}>
          <p className="aura-label" style={{ marginBottom: '14px' }}>Score Breakdown</p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {Object.entries(metrics).map(([key, val]) => {
              const pct = (val as number) * 100;
              const barColor = pct >= 75 ? '#10B981' : pct >= 50 ? '#F59E0B' : '#F43F5E';
              return (
                <div key={key} style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <span style={{
                    fontFamily: 'Inter', fontWeight: 400, fontSize: '11px',
                    color: 'var(--aura-text-secondary)', width: '110px',
                    textTransform: 'capitalize', flexShrink: 0,
                  }}>
                    {key.replace('_', ' ')}
                  </span>
                  <div className="trait-bar-track" style={{ flex: 1 }}>
                    <div style={{
                      width: `${pct}%`, height: '100%',
                      borderRadius: 'var(--radius-pill)',
                      background: `linear-gradient(90deg, ${barColor}88, ${barColor})`,
                      transition: 'width 800ms var(--ease)',
                      boxShadow: `0 0 6px ${barColor}40`,
                    }} />
                  </div>
                  <span style={{
                    fontFamily: 'JetBrains Mono', fontWeight: 500, fontSize: '11px',
                    color: barColor, width: '36px', textAlign: 'right', flexShrink: 0,
                  }}>
                    {pct.toFixed(0)}%
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Sources */}
      {sources?.length > 0 && (
        <div className="card animate-slide-up" style={{ animationDelay: '80ms' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
            <p className="aura-label">Sources</p>
            <span className="badge">{sources.length}</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {sources.map((src, i) => (
              <div key={i} style={{
                display: 'flex', alignItems: 'flex-start', gap: '10px',
                padding: '8px 10px',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(255,255,255,0.02)',
                border: '1px solid var(--glass-border)',
              }}>
                <span style={{
                  fontFamily: 'JetBrains Mono', fontWeight: 400, fontSize: '10px',
                  color: 'var(--accent-text)', opacity: 0.6, flexShrink: 0, marginTop: '1px',
                }}>
                  [{i + 1}]
                </span>
                <div style={{ flex: 1 }}>
                  <p style={{
                    fontFamily: 'Inter', fontWeight: 400, fontSize: '12px',
                    color: 'var(--aura-text-primary)', margin: '0 0 3px',
                  }}>
                    {src.title || src.url || src.text || 'Document chunk'}
                  </p>
                  {src.relevance_score !== undefined && (
                    <span className="badge" style={{ fontSize: '9px' }}>
                      {(src.relevance_score * 100).toFixed(0)}% relevant
                    </span>
                  )}
                </div>
                {src.url && (
                  <a
                    href={src.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{
                      fontFamily: 'Inter', fontSize: '10px', color: 'var(--accent-text)',
                      textDecoration: 'none', flexShrink: 0,
                      opacity: 0.7,
                    }}
                  >
                    ↗ Link
                  </a>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Training decision */}
      {training_decision && td && (
        <div className="card animate-slide-up" style={{ animationDelay: '100ms' }}>
          <p className="aura-label" style={{ marginBottom: '10px' }}>Training Decision</p>
          <div style={{
            display: 'inline-flex', alignItems: 'center', gap: '8px',
            padding: '8px 16px', borderRadius: 'var(--radius)',
            background: td.bg, border: `1px solid ${td.border}`,
          }}>
            <span style={{ color: td.color, fontSize: '12px', fontFamily: 'Inter', fontWeight: 400 }}>
              {td.label}
            </span>
          </div>
        </div>
      )}
    </div>
  );
}

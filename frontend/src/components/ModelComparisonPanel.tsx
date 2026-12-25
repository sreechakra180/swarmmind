import { useState, useEffect } from "react";
import { api } from "@/services/api";
import type { ModelComparisonResult } from "@/types";
import { SkeletonCard } from "@/components/LoadingSkeleton";
import { Cpu, RefreshCw } from "lucide-react";

export default function ModelComparisonPanel() {
  const [models, setModels] = useState<ModelComparisonResult[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => { loadModels(); }, []);

  const loadModels = async () => {
    setLoading(true);
    try {
      const data = await api.getModelComparison();
      setModels(data);
    } catch {
      // silently fail
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <div style={{
        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        marginBottom: '14px',
      }}>
        <p className="aura-label">Model Registry</p>
        <button
          onClick={loadModels}
          className="btn-icon"
          title="Refresh models"
        >
          <RefreshCw style={{
            width: 11, height: 11,
            ...(loading ? { animation: 'spin-slow 1s linear infinite' } : {}),
          }} />
        </button>
      </div>

      {loading && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <SkeletonCard lines={2} />
          <SkeletonCard lines={2} />
        </div>
      )}

      {models.length === 0 && !loading && (
        <div style={{ padding: '24px 0', textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px' }}>
          <Cpu style={{ width: 20, height: 20, color: 'var(--aura-text-secondary)', opacity: 0.25 }} />
          <p style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
            color: 'var(--aura-text-secondary)', opacity: 0.4,
          }}>
            No models registered yet
          </p>
        </div>
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
        {models.map((model) => (
          <div
            key={model.model_name}
            style={{
              padding: '10px 12px',
              borderRadius: 'var(--radius-sm)',
              background: model.is_promoted ? 'rgba(16,185,129,0.06)' : 'rgba(255,255,255,0.02)',
              border: `1px solid ${model.is_promoted ? 'rgba(16,185,129,0.2)' : 'var(--glass-border)'}`,
            }}
          >
            <div style={{
              display: 'flex', alignItems: 'center', justifyContent: 'space-between',
              marginBottom: '6px',
            }}>
              <span style={{
                fontFamily: 'Inter', fontWeight: 400, fontSize: '12px',
                color: 'var(--aura-text-primary)',
              }}>
                {model.model_name}
              </span>
              {model.is_promoted && (
                <span className="score-badge-high" style={{ fontSize: '9px' }}>Active</span>
              )}
            </div>

            <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
              <span className="badge">
                Score: <span style={{ fontFamily: 'JetBrains Mono', color: 'var(--accent-text)', marginLeft: '3px' }}>
                  {model.overall_score.toFixed(2)}
                </span>
              </span>
              <span className="badge">
                Latency: <span style={{ fontFamily: 'JetBrains Mono', color: 'var(--accent-cyan)', marginLeft: '3px' }}>
                  {model.latency_ms}ms
                </span>
              </span>
              <span className="badge">Acc: {model.metrics.accuracy.toFixed(2)}</span>
              <span className="badge">Coh: {model.metrics.coherence.toFixed(2)}</span>
              <span className="badge">Com: {model.metrics.completeness.toFixed(2)}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

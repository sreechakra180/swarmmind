import {
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Area,
  AreaChart,
  Line,
} from "recharts";
import type { Simulation, ConsensusSnapshot } from "../types";

interface Props {
  simulation: Simulation | null;
}

export default function ConsensusVisualization({ simulation }: Props) {
  if (!simulation || simulation.consensus_snapshots.length === 0) {
    return (
      <div className="glass-surface" style={{
        padding: '40px', textAlign: 'center',
      }}>
        <p style={{
          fontFamily: 'Inter', fontWeight: 300, fontSize: '12px',
          color: 'var(--aura-text-secondary)', opacity: 0.4,
        }}>
          No simulation data yet
        </p>
      </div>
    );
  }

  const snapshots: ConsensusSnapshot[] = simulation.consensus_snapshots;

  const data = snapshots.map((snap: ConsensusSnapshot, idx: number) => ({
    round: `R${snap.round ?? idx + 1}`,
    consensus: +(snap.consensus_strength * 100).toFixed(1),
    agreement: +(snap.agreement_ratio * 100).toFixed(1),
    diversity: +(snap.opinion_diversity * 100).toFixed(1),
    debates: snap.active_debates,
  }));

  const latestConsensus = snapshots[snapshots.length - 1]?.consensus_strength ?? 0;

  return (
    <div className="glass-surface" style={{ padding: '12px' }}>
      <div style={{
        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        marginBottom: '8px',
      }}>
        <span className="aura-label">Consensus Progress</span>
        <span style={{
          fontFamily: 'Inter', fontWeight: 500, fontSize: '14px',
          color: 'var(--aura-tertiary)',
        }}>
          {(latestConsensus * 100).toFixed(0)}%
        </span>
      </div>

      <ResponsiveContainer width="100%" height={180}>
        <AreaChart data={data}>
          <defs>
            <linearGradient id="auraConsensusGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#76688D" stopOpacity={0.2} />
              <stop offset="95%" stopColor="#76688D" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
          <XAxis
            dataKey="round"
            stroke="var(--aura-text-secondary)"
            fontSize={10}
            fontFamily="Inter"
            fontWeight={300}
            tickLine={false}
            axisLine={{ stroke: 'rgba(255,255,255,0.06)' }}
          />
          <YAxis
            stroke="var(--aura-text-secondary)"
            fontSize={10}
            fontFamily="Inter"
            fontWeight={300}
            domain={[0, 100]}
            tickLine={false}
            axisLine={{ stroke: 'rgba(255,255,255,0.06)' }}
          />
          <Tooltip
            contentStyle={{
              background: 'rgba(0,0,0,0.85)',
              backdropFilter: 'blur(12px)',
              border: '1px solid rgba(255,255,255,0.08)',
              borderRadius: '16px',
              fontFamily: 'Inter',
              fontWeight: 300,
              fontSize: '11px',
              padding: '6px 10px',
              color: 'var(--aura-text-primary)',
            }}
          />
          <Area
            type="monotone"
            dataKey="consensus"
            stroke="#76688D"
            fill="url(#auraConsensusGrad)"
            strokeWidth={1.5}
          />
          <Line type="monotone" dataKey="agreement" stroke="#6B7280" strokeWidth={1} dot={false} />
          <Line type="monotone" dataKey="diversity" stroke="#9CA3AF" strokeWidth={1} dot={false} strokeDasharray="4 4" />
        </AreaChart>
      </ResponsiveContainer>

      {/* Legend */}
      <div style={{
        display: 'flex', justifyContent: 'center', gap: '16px',
        marginTop: '6px',
      }}>
        {[
          { color: "#76688D", label: "Consensus" },
          { color: "#6B7280", label: "Agreement" },
          { color: "#9CA3AF", label: "Diversity", dashed: true },
        ].map(({ color, label, dashed }) => (
          <span key={label} style={{
            display: 'flex', alignItems: 'center', gap: '4px',
            fontFamily: 'Inter', fontWeight: 300, fontSize: '10px',
            color: 'var(--aura-text-secondary)',
          }}>
            <span style={{
              width: '16px', height: '2px', borderRadius: '9999px',
              background: color,
              ...(dashed ? { backgroundImage: `repeating-linear-gradient(90deg, ${color} 0, ${color} 3px, transparent 3px, transparent 6px)`, background: 'transparent' } : {}),
            }} />
            {label}
          </span>
        ))}
      </div>
    </div>
  );
}

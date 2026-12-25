import { useSimulationStore } from "@/stores/simulationStore";
import { Users, MessageSquare, TrendingUp, Heart, Activity } from "lucide-react";

const EMOTION_ICON: Record<string, string> = {
  confident: "😎", curious: "🤔", excited: "🤩", calm: "😌",
  skeptical: "🤨", frustrated: "😤", neutral: "😐",
};

export default function AgentStatsBar() {
  const { currentSimulation } = useSimulationStore();
  if (!currentSimulation) return null;

  const agents = currentSimulation.agents;
  const interactions = currentSimulation.interactions;
  const snapshots = currentSimulation.consensus_snapshots;
  const latestConsensus = snapshots.length > 0
    ? snapshots[snapshots.length - 1]?.consensus_strength ?? 0
    : 0;

  // Count emotions
  const emotionCounts: Record<string, number> = {};
  agents.forEach(a => {
    const e = a.emotional_state ?? 'neutral';
    emotionCounts[e] = (emotionCounts[e] ?? 0) + 1;
  });
  const dominantEmotion = Object.entries(emotionCounts).sort((a, b) => b[1] - a[1])[0]?.[0] ?? 'neutral';

  // Active debates = challenge type interactions in last round
  const maxRound = Math.max(...interactions.map(i => i.round ?? 0), 0);
  const lastRoundDebates = interactions.filter(
    i => (i.round ?? 0) === maxRound && ['challenge', 'counter', 'debate'].includes(i.interaction_type?.toLowerCase() ?? '')
  ).length;

  const stats = [
    {
      icon: Users,
      label: "Agents",
      value: agents.length.toString(),
      color: 'var(--accent-text)',
      glow: 'var(--accent-glow-sm)',
    },
    {
      icon: MessageSquare,
      label: "Interactions",
      value: interactions.length.toString(),
      color: 'var(--accent-cyan)',
      glow: 'var(--cyan-glow)',
    },
    {
      icon: TrendingUp,
      label: "Consensus",
      value: `${(latestConsensus * 100).toFixed(0)}%`,
      color: '#6ee7b7',
      glow: 'rgba(110,231,183,0.08)',
    },
    {
      icon: Activity,
      label: "Active Debates",
      value: lastRoundDebates.toString(),
      color: '#fca5a5',
      glow: 'rgba(252,165,165,0.08)',
    },
    {
      icon: Heart,
      label: "Mood",
      value: `${EMOTION_ICON[dominantEmotion] ?? '😐'} ${dominantEmotion}`,
      color: 'var(--aura-text-secondary)',
      glow: undefined,
    },
  ];

  return (
    <div className="animate-fade-in" style={{
      display: 'flex', gap: '6px', flexWrap: 'wrap',
    }}>
      {stats.map(({ icon: Icon, label, value, color, glow }) => (
        <div key={label} style={{
          display: 'flex', alignItems: 'center', gap: '8px',
          padding: '6px 12px',
          borderRadius: 'var(--radius-pill)',
          background: glow ?? 'rgba(255,255,255,0.02)',
          border: `1px solid ${color}22`,
          transition: 'all 300ms var(--ease)',
          flexShrink: 0,
        }}>
          <Icon style={{ width: 11, height: 11, color, opacity: 0.8, flexShrink: 0 }} />
          <div style={{ display: 'flex', gap: '5px', alignItems: 'baseline' }}>
            <span style={{
              fontFamily: 'JetBrains Mono', fontWeight: 500, fontSize: '12px',
              color, lineHeight: 1,
            }}>
              {value}
            </span>
            <span style={{
              fontFamily: 'Inter', fontWeight: 300, fontSize: '9px',
              color: 'var(--aura-text-secondary)', opacity: 0.55,
              textTransform: 'uppercase', letterSpacing: '0.06em',
            }}>
              {label}
            </span>
          </div>
        </div>
      ))}
    </div>
  );
}

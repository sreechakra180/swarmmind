import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { useSimulationStore } from "@/stores/simulationStore";
import { useQueryStore } from "@/stores/queryStore";

const PAGE_META: Record<string, { title: string; desc: string }> = {
  "/":           { title: "Dashboard",  desc: "Query & intelligent response" },
  "/simulation": { title: "Simulation", desc: "Multi-agent swarm intelligence" },
  "/agents":     { title: "Agents",     desc: "Individual agent deep-dive" },
  "/report":     { title: "Reports",    desc: "Full response breakdown" },
  "/analytics":  { title: "Analytics",  desc: "System performance metrics" },
};

function useRealTimeClock() {
  const [time, setTime] = useState(() => new Date());
  useEffect(() => {
    const id = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  return time;
}

export default function Header() {
  const location = useLocation();
  const time = useRealTimeClock();
  const { isRunning, currentSimulation } = useSimulationStore();
  const { isLoading } = useQueryStore();

  const page = PAGE_META[location.pathname] ?? PAGE_META["/"];
  const agentCount = currentSimulation?.agents.length ?? 0;
  const interactionCount = currentSimulation?.interactions.length ?? 0;

  const hh = time.getHours().toString().padStart(2, '0');
  const mm = time.getMinutes().toString().padStart(2, '0');
  const ss = time.getSeconds().toString().padStart(2, '0');

  return (
    <header style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      padding: '0 16px',
      height: '44px',
      borderBottom: '1px solid var(--glass-border)',
      background: 'rgba(3,3,7,0.92)',
      backdropFilter: 'blur(20px)',
      flexShrink: 0,
    }}>
      {/* Left: breadcrumb */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        <span style={{
          fontFamily: 'Inter', fontWeight: 300, fontSize: '11px',
          color: 'var(--aura-text-secondary)', opacity: 0.4,
        }}>
          SwarmMind
        </span>
        <span style={{ color: 'var(--glass-border)', fontSize: '11px' }}>/</span>
        <span style={{
          fontFamily: 'Inter', fontWeight: 400, fontSize: '11px',
          color: 'var(--aura-text-primary)',
        }}>
          {page.title}
        </span>
        <span style={{
          fontFamily: 'Inter', fontWeight: 300, fontSize: '10px',
          color: 'var(--aura-text-secondary)', opacity: 0.4,
          marginLeft: '2px',
        }}>
          — {page.desc}
        </span>
      </div>

      {/* Center: live indicators */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        {/* Query processing indicator */}
        {isLoading && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
            <span className="animate-spin-slow" style={{
              width: 10, height: 10, borderRadius: '50%',
              border: '1.5px solid var(--accent-border)',
              borderTopColor: 'var(--accent)',
              display: 'inline-block',
            }} />
            <span style={{
              fontFamily: 'Inter', fontWeight: 300, fontSize: '10px',
              color: 'var(--accent-text)', opacity: 0.7,
            }}>
              Processing
            </span>
          </div>
        )}

        {/* Simulation live stats strip */}
        {isRunning && agentCount > 0 && (
          <div style={{
            display: 'flex', alignItems: 'center', gap: '10px',
            padding: '3px 10px',
            borderRadius: 'var(--radius-pill)',
            background: 'var(--accent-glow-sm)',
            border: '1px solid var(--accent-border)',
          }}>
            <span className="animate-live-pulse" style={{
              width: 5, height: 5, borderRadius: '50%',
              background: 'var(--accent)',
              boxShadow: '0 0 5px var(--accent)',
            }} />
            <span style={{
              fontFamily: 'JetBrains Mono', fontSize: '10px',
              color: 'var(--accent-text)',
            }}>
              {agentCount} agents · {interactionCount} interactions
            </span>
          </div>
        )}
      </div>

      {/* Right: clock + status */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
        {/* Real-time clock */}
        <span style={{
          fontFamily: 'JetBrains Mono', fontWeight: 300, fontSize: '11px',
          color: 'var(--aura-text-secondary)', opacity: 0.4,
          letterSpacing: '0.04em',
        }}>
          {hh}:{mm}:{ss}
        </span>

        {/* Online dot */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
          <span style={{
            width: 5, height: 5, borderRadius: '50%',
            background: '#10B981',
            boxShadow: '0 0 6px rgba(16,185,129,0.5)',
          }} />
          <span style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '10px',
            color: 'var(--aura-text-secondary)', opacity: 0.45,
          }}>
            Online
          </span>
        </div>
      </div>
    </header>
  );
}

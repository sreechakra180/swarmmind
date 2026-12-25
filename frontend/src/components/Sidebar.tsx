import { NavLink, useLocation } from "react-router-dom";
import {
  LayoutDashboard, Brain, Users, FileText, BarChart3,
  Activity, Zap,
} from "lucide-react";
import { useSimulationStore } from "@/stores/simulationStore";

const links = [
  { to: "/",           icon: LayoutDashboard, label: "Dashboard",  desc: "Query & Response" },
  { to: "/simulation", icon: Brain,           label: "Simulation", desc: "Multi-agent swarm" },
  { to: "/agents",     icon: Users,           label: "Agents",     desc: "Agent explorer" },
  { to: "/report",     icon: FileText,        label: "Reports",    desc: "Full breakdown" },
  { to: "/analytics",  icon: BarChart3,       label: "Analytics",  desc: "System metrics" },
];

export default function Sidebar() {
  const { isRunning, currentSimulation } = useSimulationStore();
  const location = useLocation();

  const agentCount = currentSimulation?.agents.length ?? 0;
  const consensusSnap = currentSimulation?.consensus_snapshots ?? [];
  const latestConsensus = consensusSnap.length > 0
    ? consensusSnap[consensusSnap.length - 1]?.consensus_strength ?? 0
    : 0;

  return (
    <aside style={{
      width: '200px',
      minWidth: '200px',
      display: 'flex',
      flexDirection: 'column',
      background: 'rgba(3,3,7,0.98)',
      borderRight: '1px solid var(--glass-border)',
      backdropFilter: 'blur(20px)',
      position: 'relative',
      overflow: 'hidden',
    }}>
      {/* Subtle side glow */}
      <div style={{
        position: 'absolute', right: 0, top: '20%', bottom: '20%',
        width: '1px',
        background: 'linear-gradient(to bottom, transparent, var(--accent-border), transparent)',
        pointerEvents: 'none',
      }} />

      {/* Logo */}
      <div style={{
        padding: '18px 16px 14px',
        borderBottom: '1px solid var(--glass-border)',
        display: 'flex',
        alignItems: 'center',
        gap: '10px',
      }}>
        {/* Animated swarm hex icon */}
        <div style={{ position: 'relative', width: 26, height: 26, flexShrink: 0 }}>
          <svg viewBox="0 0 26 26" width="26" height="26" style={{ overflow: 'visible' }}>
            {/* Center hex */}
            <polygon
              points="13,4 20,8.5 20,17.5 13,22 6,17.5 6,8.5"
              fill="none"
              stroke="var(--accent)"
              strokeWidth="1.2"
              style={{ filter: 'drop-shadow(0 0 4px var(--accent))' }}
            />
            {/* Inner dot cluster */}
            {[
              [13, 13], [13, 9], [13, 17],
              [10, 11], [16, 11], [10, 15], [16, 15],
            ].map(([cx, cy], i) => (
              <circle
                key={i}
                cx={cx} cy={cy} r={i === 0 ? 2 : 1}
                fill={i === 0 ? 'var(--accent)' : 'var(--accent-2)'}
                style={{
                  filter: 'drop-shadow(0 0 2px var(--accent))',
                  opacity: i === 0 ? 1 : 0.7,
                }}
              />
            ))}
          </svg>
        </div>
        <div>
          <div style={{
            fontFamily: 'Inter', fontWeight: 500, fontSize: '13px',
            letterSpacing: '-0.02em', color: 'var(--aura-text-primary)',
          }}>
            SwarmMind
          </div>
          <div style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '9px',
            letterSpacing: '0.07em', color: 'var(--aura-text-secondary)',
            textTransform: 'uppercase', opacity: 0.5,
          }}>
            AGI Platform
          </div>
        </div>
      </div>

      {/* Live simulation badge */}
      {isRunning && (
        <div style={{
          margin: '8px 10px',
          padding: '6px 10px',
          borderRadius: 'var(--radius)',
          background: 'var(--accent-glow-sm)',
          border: '1px solid var(--accent-border)',
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
        }}>
          <span className="animate-live-pulse" style={{
            width: 6, height: 6, borderRadius: '50%',
            background: 'var(--accent)', flexShrink: 0,
            boxShadow: '0 0 6px var(--accent)',
          }} />
          <span style={{
            fontFamily: 'Inter', fontWeight: 500, fontSize: '10px',
            color: 'var(--accent-text)', flex: 1,
          }}>
            Simulation Live
          </span>
          <Zap style={{ width: 10, height: 10, color: 'var(--accent-text)' }} />
        </div>
      )}

      {/* Nav links */}
      <nav style={{
        flex: 1, padding: '8px 8px', display: 'flex',
        flexDirection: 'column', gap: '1px',
        marginTop: isRunning ? 0 : '4px',
      }}>
        {links.map(({ to, icon: Icon, label }) => {
          const isActive = to === '/'
            ? location.pathname === '/'
            : location.pathname.startsWith(to);
          return (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              style={({ isActive: navActive }) => ({
                display: 'flex', alignItems: 'center', gap: '8px',
                padding: '8px 10px', borderRadius: 'var(--radius-sm)',
                fontFamily: 'Inter', fontWeight: navActive ? 400 : 300,
                fontSize: '12px', textDecoration: 'none',
                color: navActive ? 'var(--accent-text)' : 'var(--aura-text-secondary)',
                background: navActive ? 'var(--accent-glow-sm)' : 'transparent',
                border: `1px solid ${navActive ? 'var(--accent-border)' : 'transparent'}`,
                transition: 'all 300ms var(--ease)',
                boxShadow: navActive ? '0 0 12px var(--accent-glow-sm)' : 'none',
              })}
              onMouseEnter={(e) => {
                const el = e.currentTarget as HTMLElement;
                if (!isActive) {
                  el.style.background = 'rgba(255,255,255,0.03)';
                  el.style.borderColor = 'var(--glass-border)';
                  el.style.color = 'var(--aura-text-primary)';
                }
              }}
              onMouseLeave={(e) => {
                const el = e.currentTarget as HTMLElement;
                if (!isActive) {
                  el.style.background = 'transparent';
                  el.style.borderColor = 'transparent';
                  el.style.color = 'var(--aura-text-secondary)';
                }
              }}
            >
              <Icon style={{ width: 13, height: 13, strokeWidth: 1.5, flexShrink: 0 }} />
              {label}
            </NavLink>
          );
        })}
      </nav>

      {/* Live stats (visible when simulation running) */}
      {isRunning && agentCount > 0 && (
        <div style={{
          margin: '0 10px 8px',
          padding: '8px 10px',
          borderRadius: 'var(--radius-sm)',
          background: 'rgba(255,255,255,0.02)',
          border: '1px solid var(--glass-border)',
          display: 'flex',
          flexDirection: 'column',
          gap: '5px',
        }}>
          <span className="aura-label" style={{ fontSize: '9px' }}>Live Stats</span>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span style={{ fontFamily: 'Inter', fontSize: '10px', color: 'var(--aura-text-secondary)' }}>
              Agents
            </span>
            <span style={{ fontFamily: 'JetBrains Mono', fontSize: '10px', color: 'var(--accent-text)', fontWeight: 500 }}>
              {agentCount}
            </span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span style={{ fontFamily: 'Inter', fontSize: '10px', color: 'var(--aura-text-secondary)' }}>
              Consensus
            </span>
            <span style={{ fontFamily: 'JetBrains Mono', fontSize: '10px', color: 'var(--accent-emerald)', fontWeight: 500 }}>
              {(latestConsensus * 100).toFixed(0)}%
            </span>
          </div>
        </div>
      )}

      {/* Footer */}
      <div style={{
        padding: '10px 14px',
        borderTop: '1px solid var(--glass-border)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
          <span style={{
            width: 5, height: 5, borderRadius: '50%',
            background: '#10B981',
            boxShadow: '0 0 6px rgba(16,185,129,0.5)',
          }} />
          <span style={{
            fontFamily: 'Inter', fontWeight: 300, fontSize: '9px',
            color: 'var(--aura-text-secondary)', opacity: 0.5,
          }}>
            API Online
          </span>
        </div>
        <span style={{
          fontFamily: 'JetBrains Mono', fontWeight: 300, fontSize: '9px',
          color: 'var(--aura-text-secondary)', opacity: 0.3,
        }}>
          v0.1.0
        </span>
      </div>
    </aside>
  );
}

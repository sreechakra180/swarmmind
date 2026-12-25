import { useCallback, useEffect, useMemo, useRef } from "react";
import ForceGraph2D from "react-force-graph-2d";
import type { Simulation, SimulationAgent, AgentInteraction, GraphNode, GraphLink, GraphData } from "../types";

const ROLE_COLORS: Record<string, string> = {
  analyst: "#3B82F6",
  critic: "#EF4444",
  creative: "#A855F7",
  expert: "#F59E0B",
  moderator: "#10B981",
  contrarian: "#F97316",
  comedian: "#EC4899",
  empath: "#14B8A6",
  strategist: "#6366F1",
  historian: "#8B5CF6",
  optimist: "#22C55E",
  realist: "#64748B",
};

interface Props {
  simulation: Simulation | null;
  width?: number;
  height?: number;
}

function buildGraphData(simulation: Simulation): GraphData {
  const nodes: GraphNode[] = simulation.agents.map((agent: SimulationAgent) => {
    const role = agent.expertise_domains?.[0] ?? "agent";
    return {
      id: agent.agent_id,
      name: agent.agent_id,
      val: 1 + (agent.influence_score ?? 0.5) * 3,
      color: ROLE_COLORS[role] ?? "#6B7280",
      agent,
      expertise: agent.expertise_domains?.join(", "),
      influence: agent.influence_score,
      emotionalState: agent.emotional_state,
    };
  });

  const links: GraphLink[] = simulation.interactions.map((interaction: AgentInteraction) => ({
    source: interaction.source_agent_id,
    target: interaction.target_agent_id ?? interaction.source_agent_id,
    value: Math.abs(interaction.sentiment ?? 0.5),
    strength: Math.abs(interaction.sentiment ?? 0.5),
    color: (() => {
      const t = interaction.interaction_type?.toLowerCase() || "";
      if (["support", "alliance", "empathize"].includes(t)) return "rgba(16,185,129,0.6)";  // Green
      if (["challenge", "debate", "counter"].includes(t)) return "rgba(239,68,68,0.6)";     // Red
      if (["refine", "shift"].includes(t)) return "rgba(168,85,247,0.5)";                    // Purple
      if (["joke"].includes(t)) return "rgba(236,72,153,0.5)";                               // Pink
      if (["historicize"].includes(t)) return "rgba(139,92,246,0.5)";                         // Violet
      if (["strategize"].includes(t)) return "rgba(99,102,241,0.5)";                          // Indigo
      if (["fact_check"].includes(t)) return "rgba(6,182,212,0.6)";                           // Cyan
      if (["research"].includes(t)) return "rgba(234,179,8,0.5)";                             // Yellow
      return "rgba(107,114,128,0.3)";                                                         // Gray
    })(),
  }));

  return { nodes, links };
}

export default function AgentNetworkGraph({ simulation, width = 600, height = 400 }: Props) {
  const fgRef = useRef<any>(null);

  const graphData: GraphData = useMemo(
    () => (simulation ? buildGraphData(simulation) : { nodes: [], links: [] }),
    [simulation],
  );

  useEffect(() => {
    if (fgRef.current) {
      fgRef.current.d3Force("charge").strength(-120);
      fgRef.current.d3Force("link").distance(100);
    }
  }, [graphData]);

  const nodeCanvasObject = useCallback((node: any, ctx: CanvasRenderingContext2D) => {
    const radius = (node.val ?? 1) * 0.8 + 1.5;
    const color = node.color ?? "#6B7280";

    const time = Date.now();
    // Offset phase by node.id so they don't all blast synchronously
    const idHash = String(node.id).split('').reduce((acc: number, char: string) => acc + char.charCodeAt(0), 0);
    const offset = idHash % 2000;
    const blastPhase = ((time + offset) % 2000) / 2000;

    // Boom Blast effect (expanding ring)
    ctx.beginPath();
    ctx.arc(node.x, node.y, radius + 2 + (blastPhase * 8), 0, Math.PI * 2);
    ctx.strokeStyle = color;
    ctx.globalAlpha = 0.4 * (1 - blastPhase);
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.globalAlpha = 1;

    // Glow
    ctx.beginPath();
    ctx.arc(node.x, node.y, radius + 1.5, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.globalAlpha = 0.2;
    ctx.fill();
    ctx.globalAlpha = 1;

    // Node circle (solid inner)
    ctx.beginPath();
    ctx.arc(node.x, node.y, radius, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();

    // Node border (crisp edge)
    ctx.beginPath();
    ctx.arc(node.x, node.y, radius, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.2)';
    ctx.lineWidth = 0.5;
    ctx.stroke();

    // Label
    const roleName = node.agent?.expertise_domains?.[0] || 'Agent';
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.fillStyle = "rgba(229, 231, 235, 0.7)";
    ctx.font = "300 8px Inter";
    ctx.fillText(roleName, node.x, node.y + radius + 4);
  }, []);

  const linkColor = useCallback((link: any) => link.color ?? "rgba(107,114,128,0.2)", []);
  const linkWidth = useCallback((link: any) => (link.strength ?? 0.5) * 2, []);

  return (
    <div className="glass-surface" style={{ padding: '12px' }}>
      <div style={{ marginBottom: '12px' }}>
        <span className="aura-label">Agent Network</span>
      </div>
      {!simulation || graphData.nodes.length === 0 ? (
        <div className="flex items-center justify-center text-gray-500" style={{ height }}>
          <p className="text-sm" style={{ fontFamily: 'Inter', fontWeight: 300, color: 'var(--aura-text-secondary)' }}>
            Run a simulation to see the agent network
          </p>
        </div>
      ) : (
        <div style={{ borderRadius: '16px', overflow: 'hidden' }}>
          <ForceGraph2D
            ref={fgRef as any}
            graphData={graphData as any}
            width={width}
            height={height}
            nodeCanvasObject={nodeCanvasObject as any}
            linkColor={linkColor as any}
            linkWidth={linkWidth as any}
            linkDirectionalArrowLength={4}
            linkDirectionalArrowRelPos={0.5}
            nodeLabel={(n: any) => `${n.name}\nInfluence: ${((n.influence ?? 0) * 100).toFixed(0)}%\nState: ${n.emotionalState ?? "neutral"}`}
            backgroundColor="transparent"
            cooldownTicks={100}
          />
        </div>
      )}
      {/* Legend */}
      <div className="flex flex-wrap gap-3" style={{ marginTop: '12px' }}>
        {Object.entries(ROLE_COLORS).map(([role, color]) => (
          <div key={role} className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5" style={{ backgroundColor: color, borderRadius: '9999px' }} />
            <span style={{ fontFamily: 'Inter', fontSize: '10px', color: 'var(--aura-text-secondary)', textTransform: 'capitalize' }}>
              {role}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

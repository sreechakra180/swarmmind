import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, Cell,
} from "recharts";

interface Props {
  scores: Record<string, number>;
  type?: "bar" | "radar";
}

const CHART_COLORS = ['#7C3AED', '#6366F1', '#06B6D4', '#10B981', '#F59E0B'];

const TOOLTIP_STYLE = {
  background: 'rgba(0,0,0,0.88)',
  backdropFilter: 'blur(12px)',
  border: '1px solid rgba(255,255,255,0.08)',
  borderRadius: '12px',
  fontFamily: 'Inter',
  fontWeight: 300,
  fontSize: '11px',
  color: 'var(--aura-text-primary)',
  padding: '6px 10px',
};

export default function MetricsChart({ scores, type = "bar" }: Props) {
  const data = Object.entries(scores).map(([key, val]) => ({
    name: key.replace("_", " "),
    value: +(val * 100).toFixed(1),
    fullMark: 100,
  }));

  if (type === "radar") {
    return (
      <ResponsiveContainer width="100%" height={240}>
        <RadarChart data={data}>
          <PolarGrid stroke="rgba(255,255,255,0.06)" />
          <PolarAngleAxis
            dataKey="name"
            stroke="var(--aura-text-secondary)"
            fontSize={10}
            fontFamily="Inter"
            fontWeight={300}
            tickLine={false}
            style={{ textTransform: 'capitalize' }}
          />
          <PolarRadiusAxis
            angle={90}
            domain={[0, 100]}
            stroke="rgba(255,255,255,0.04)"
            fontSize={9}
            fontFamily="Inter"
          />
          <Radar
            name="Score"
            dataKey="value"
            stroke="#7C3AED"
            fill="#7C3AED"
            fillOpacity={0.15}
            strokeWidth={1.5}
          />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
        </RadarChart>
      </ResponsiveContainer>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={200}>
      <BarChart data={data} barSize={28}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" vertical={false} />
        <XAxis
          dataKey="name" stroke="var(--aura-text-secondary)" fontSize={10}
          fontFamily="Inter" tickLine={false} axisLine={{ stroke: 'rgba(255,255,255,0.06)' }}
          style={{ textTransform: 'capitalize' }}
        />
        <YAxis
          stroke="var(--aura-text-secondary)" fontSize={10}
          fontFamily="Inter" domain={[0, 100]} tickLine={false} axisLine={false}
        />
        <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
        <Bar dataKey="value" radius={[4, 4, 0, 0]}>
          {data.map((_, i) => (
            <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} fillOpacity={0.85} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

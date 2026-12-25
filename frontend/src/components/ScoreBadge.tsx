export default function ScoreBadge({ score, label }: { score: number; label?: string }) {
  const cls =
    score >= 0.7 ? "score-badge-high" : score >= 0.4 ? "score-badge-mid" : "score-badge-low";

  return (
    <span className={cls}>
      {label ? `${label}: ` : ""}{(score * 100).toFixed(0)}%
    </span>
  );
}

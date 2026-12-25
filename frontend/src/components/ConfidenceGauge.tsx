export default function ConfidenceGauge({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const color =
    value >= 0.7 ? "text-green-400" : value >= 0.4 ? "text-yellow-400" : "text-red-400";

  // SVG arc
  const radius = 40;
  const circumference = Math.PI * radius; // half circle
  const offset = circumference - (value * circumference);

  return (
    <div className="flex flex-col items-center">
      <svg width="100" height="60" viewBox="0 0 100 60">
        <path
          d="M 10 55 A 40 40 0 0 1 90 55"
          fill="none"
          stroke="rgb(31 41 55)"
          strokeWidth="8"
          strokeLinecap="round"
        />
        <path
          d="M 10 55 A 40 40 0 0 1 90 55"
          fill="none"
          stroke="currentColor"
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={`${circumference}`}
          strokeDashoffset={offset}
          className={`${color} transition-all duration-700`}
        />
      </svg>
      <span className={`-mt-1 text-lg font-bold ${color}`}>{pct}%</span>
      <span className="text-xs text-gray-500">Confidence</span>
    </div>
  );
}

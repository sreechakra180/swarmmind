interface SkeletonProps {
  width?: string | number;
  height?: string | number;
  borderRadius?: string | number;
  style?: React.CSSProperties;
}

export function Skeleton({ width = '100%', height = 14, borderRadius = 6, style }: SkeletonProps) {
  return (
    <div
      className="skeleton"
      style={{ width, height, borderRadius, ...style }}
    />
  );
}

export function SkeletonCard({ lines = 3 }: { lines?: number }) {
  return (
    <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <Skeleton height={12} width="45%" />
      {Array.from({ length: lines }).map((_, i) => (
        <Skeleton key={i} height={10} width={i === lines - 1 ? '65%' : '100%'} />
      ))}
    </div>
  );
}

export function SkeletonStatRow() {
  return (
    <div style={{ display: 'flex', gap: 8 }}>
      {Array.from({ length: 4 }).map((_, i) => (
        <div key={i} className="stat-card" style={{ flex: 1, gap: 6 }}>
          <Skeleton height={22} width="55%" />
          <Skeleton height={8} width="70%" />
        </div>
      ))}
    </div>
  );
}

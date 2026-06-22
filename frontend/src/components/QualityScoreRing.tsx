interface QualityScoreRingProps {
  score: number;
  size?: number;
}

function colorForScore(score: number): string {
  if (score >= 80) return "var(--color-healthy)";
  if (score >= 60) return "var(--color-warning)";
  return "var(--color-critical)";
}

export function QualityScoreRing({ score, size = 120 }: QualityScoreRingProps) {
  const strokeWidth = 8;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;
  const color = colorForScore(score);

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke="var(--color-border-bright)"
          strokeWidth={strokeWidth}
          fill="none"
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={color}
          strokeWidth={strokeWidth}
          fill="none"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: "stroke-dashoffset 0.6s ease" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display text-2xl font-semibold" style={{ color }}>
          {Math.round(score)}
        </span>
        <span className="text-[10px] font-mono text-[var(--color-text-muted)] uppercase tracking-wide">
          / 100
        </span>
      </div>
    </div>
  );
}

const TONES = {
  white: "bg-sa-white border border-sa-line",
  mint: "bg-sa-mint border border-transparent",
  sky: "bg-sa-sky border border-transparent",
  peach: "bg-sa-peach border border-transparent",
  lavender: "bg-sa-lavender border border-transparent",
};

const Sparkline = ({ points, summary }) => {
  const max = Math.max(...points);
  const min = Math.min(...points);
  const span = max - min || 1;
  const d = points.map((p, i) => `${(i / (points.length - 1)) * 100},${28 - ((p - min) / span) * 24}`).join(" ");
  return (
    <svg viewBox="0 0 100 30" preserveAspectRatio="none" role="img" aria-label={summary} className="mt-3 h-8 w-full">
      <polyline points={d} fill="none" stroke="var(--color-ink)" strokeWidth="1.5" vectorEffect="non-scaling-stroke" />
    </svg>
  );
};

export const MetricCard = ({ icon: Icon, label, value, unit, tone = "white", sparkline, sparklineSummary, id }) => (
  <div className={`rounded-sa-card p-5 ${TONES[tone]}`} data-testid={id ? `metric-card-${id}` : undefined}>
    <div className="flex items-center gap-3">
      {Icon && (
        <span className="flex h-9 w-9 items-center justify-center rounded-full bg-sa-white/70 ring-1 ring-sa-ink/10">
          <Icon size={18} strokeWidth={1.75} aria-hidden="true" />
        </span>
      )}
      <span className="text-sa-label font-medium">{label}</span>
    </div>
    <p className="mt-4 text-sa-metric font-semibold" data-testid={id ? `metric-value-${id}` : undefined}>
      {value}
      {unit && <span className="ml-1 text-sa-body font-normal">{unit}</span>}
    </p>
    {sparkline && <Sparkline points={sparkline} summary={sparklineSummary} />}
    {sparkline && <p className="mt-2 text-sa-caption text-sa-ink">{sparklineSummary}</p>}
  </div>
);

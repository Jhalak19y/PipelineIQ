import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Database, CheckCircle2, AlertTriangle, TrendingUp } from "lucide-react";
import { api } from "../lib/api";
import type { MonitoringOverview, PipelineRun } from "../types/api";
import { Card, StatCard } from "../components/Card";
import { StatusBadge } from "../components/StatusBadge";

function formatRelativeTime(iso: string): string {
  const diffMs = Date.now() - new Date(iso).getTime();
  const diffMin = Math.round(diffMs / 60000);
  if (diffMin < 1) return "just now";
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.round(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  return `${Math.round(diffHr / 24)}d ago`;
}

export function OverviewPage() {
  const [overview, setOverview] = useState<MonitoringOverview | null>(null);
  const [runs, setRuns] = useState<PipelineRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const [overviewData, runsData] = await Promise.all([
          api.getOverview(),
          api.listPipelineRuns(),
        ]);
        if (!cancelled) {
          setOverview(overviewData);
          setRuns(runsData);
        }
      } catch {
        if (!cancelled) setError("Could not reach the PipelineIQ backend. Is it running on port 8000?");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="px-8 py-7 max-w-6xl">
      <header className="mb-7">
        <h1 className="font-display text-2xl font-semibold">Overview</h1>
        <p className="mt-1 text-sm text-[var(--color-text-secondary)]">
          Pipeline health across all monitored datasets.
        </p>
      </header>

      {error && (
        <Card className="p-4 mb-6 border-[var(--color-critical)]">
          <p className="text-sm text-[var(--color-critical)]">{error}</p>
        </Card>
      )}

      {loading && !error && (
        <p className="text-sm text-[var(--color-text-muted)]">Loading…</p>
      )}

      {overview && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatCard
            label="Datasets"
            value={overview.total_datasets}
            sublabel={`${overview.total_pipeline_runs} pipeline runs`}
            icon={<Database size={16} />}
          />
          <StatCard
            label="Success Rate"
            value={`${overview.success_rate_pct}%`}
            sublabel={`${overview.failed_runs} failed runs`}
            accent={overview.success_rate_pct >= 90 ? "healthy" : overview.success_rate_pct >= 70 ? "warning" : "critical"}
            icon={<CheckCircle2 size={16} />}
          />
          <StatCard
            label="Avg Quality Score"
            value={overview.average_quality_score !== null ? overview.average_quality_score.toFixed(1) : "—"}
            sublabel="across all runs"
            accent={
              overview.average_quality_score === null
                ? "default"
                : overview.average_quality_score >= 80
                ? "healthy"
                : overview.average_quality_score >= 60
                ? "warning"
                : "critical"
            }
            icon={<TrendingUp size={16} />}
          />
          <StatCard
            label="Open Alerts"
            value={overview.unacknowledged_alerts}
            sublabel="needs review"
            accent={overview.unacknowledged_alerts > 0 ? "warning" : "default"}
            icon={<AlertTriangle size={16} />}
          />
        </div>
      )}

      <Card className="overflow-hidden">
        <div className="px-5 py-4 border-b border-[var(--color-border)]">
          <h2 className="font-display text-sm font-semibold">Recent Pipeline Runs</h2>
        </div>

        {runs.length === 0 && !loading ? (
          <div className="px-5 py-10 text-center">
            <p className="text-sm text-[var(--color-text-secondary)]">
              No pipeline runs yet.
            </p>
            <Link
              to="/upload"
              className="mt-3 inline-block text-sm text-[var(--color-accent)] hover:underline"
            >
              Upload a dataset to get started →
            </Link>
          </div>
        ) : (
          <div className="divide-y divide-[var(--color-border)]">
            {runs.slice(0, 8).map((run) => (
              <Link
                key={run.id}
                to={`/runs/${run.id}`}
                className="flex items-center justify-between px-5 py-3.5 hover:bg-[var(--color-surface-raised)] transition-colors"
              >
                <div className="flex items-center gap-3">
                  <StatusBadge status={run.status} pulse />
                  <span className="text-sm font-mono text-[var(--color-text-secondary)]">
                    {run.id.slice(0, 8)}
                  </span>
                </div>
                <div className="flex items-center gap-5 text-xs text-[var(--color-text-muted)]">
                  {run.duration_ms !== null && (
                    <span className="font-mono">{Math.round(run.duration_ms)}ms</span>
                  )}
                  <span>{formatRelativeTime(run.started_at)}</span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import type { PipelineRun } from "../types/api";
import { Card } from "../components/Card";
import { StatusBadge } from "../components/StatusBadge";

export function MonitoringPage() {
  const [runs, setRuns] = useState<PipelineRun[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    api
      .listPipelineRuns()
      .then((data) => {
        if (!cancelled) setRuns(data);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="px-8 py-7 max-w-6xl">
      <header className="mb-7">
        <h1 className="font-display text-2xl font-semibold">Monitoring</h1>
        <p className="mt-1 text-sm text-[var(--color-text-secondary)]">
          Runtime, status, and duration across every pipeline run.
        </p>
      </header>

      <Card className="overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-[var(--color-border)] text-left text-xs font-mono uppercase tracking-wide text-[var(--color-text-muted)]">
              <th className="px-5 py-3 font-medium">Run ID</th>
              <th className="px-5 py-3 font-medium">Status</th>
              <th className="px-5 py-3 font-medium">Started</th>
              <th className="px-5 py-3 font-medium">Duration</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--color-border)]">
            {runs.map((run) => (
              <tr key={run.id} className="hover:bg-[var(--color-surface-raised)] transition-colors">
                <td className="px-5 py-3">
                  <Link to={`/runs/${run.id}`} className="font-mono text-[var(--color-accent)] hover:underline">
                    {run.id.slice(0, 8)}
                  </Link>
                </td>
                <td className="px-5 py-3">
                  <StatusBadge status={run.status} />
                </td>
                <td className="px-5 py-3 text-[var(--color-text-secondary)]">
                  {new Date(run.started_at).toLocaleString()}
                </td>
                <td className="px-5 py-3 font-mono text-[var(--color-text-secondary)]">
                  {run.duration_ms !== null ? `${Math.round(run.duration_ms)}ms` : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {runs.length === 0 && !loading && (
          <p className="text-sm text-[var(--color-text-muted)] text-center py-10">No runs yet.</p>
        )}
      </Card>
    </div>
  );
}

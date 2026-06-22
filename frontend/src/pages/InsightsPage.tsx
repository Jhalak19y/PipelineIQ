import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Sparkles } from "lucide-react";
import { api } from "../lib/api";
import type { PipelineRun, PipelineRunDetail } from "../types/api";
import { Card } from "../components/Card";

export function InsightsPage() {
  const [details, setDetails] = useState<PipelineRunDetail[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const runs: PipelineRun[] = await api.listPipelineRuns();
        const completed = runs.filter((r) => r.status !== "failed" && r.status !== "running").slice(0, 5);
        const detailed = await Promise.all(completed.map((r) => api.getPipelineRun(r.id)));
        if (!cancelled) setDetails(detailed.filter((d) => d.ai_insights !== null));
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
    <div className="px-8 py-7 max-w-5xl">
      <header className="mb-7">
        <h1 className="font-display text-2xl font-semibold">AI Insights</h1>
        <p className="mt-1 text-sm text-[var(--color-text-secondary)]">
          Root-cause analysis and suggested fixes across recent runs.
        </p>
      </header>

      {loading && <p className="text-sm text-[var(--color-text-muted)]">Loading…</p>}

      {!loading && details.length === 0 && (
        <Card className="p-10 text-center">
          <Sparkles size={28} className="mx-auto text-[var(--color-text-muted)] mb-3" />
          <p className="text-sm text-[var(--color-text-secondary)]">
            No insights yet — run a pipeline to generate AI analysis.
          </p>
        </Card>
      )}

      <div className="space-y-4">
        {details.map((detail) => (
          <Card key={detail.run.id} className="p-5">
            <div className="flex items-center justify-between mb-3">
              <Link to={`/runs/${detail.run.id}`} className="font-mono text-sm text-[var(--color-accent)] hover:underline">
                {detail.dataset.filename}
              </Link>
              <span className="text-xs text-[var(--color-text-muted)] font-mono">
                {detail.quality_score?.overall_score.toFixed(1)}/100
              </span>
            </div>
            <p className="text-sm text-[var(--color-text-secondary)]">{detail.ai_insights?.executive_summary}</p>
          </Card>
        ))}
      </div>
    </div>
  );
}

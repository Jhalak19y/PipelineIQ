import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { ArrowLeft, Sparkles, Wrench, TriangleAlert, ListChecks } from "lucide-react";
import { api } from "../lib/api";
import type { PipelineRunDetail } from "../types/api";
import { Card } from "../components/Card";
import { StatusBadge } from "../components/StatusBadge";
import { PipelineTrail } from "../components/PipelineTrail";
import { QualityScoreRing } from "../components/QualityScoreRing";

const SCORE_DIMENSIONS = [
  "completeness",
  "consistency",
  "accuracy",
  "uniqueness",
  "validity",
  "timeliness",
] as const;

export function RunDetailPage() {
  const { runId } = useParams<{ runId: string }>();
  const [detail, setDetail] = useState<PipelineRunDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!runId) return;
    let cancelled = false;

    async function load() {
      try {
        const data = await api.getPipelineRun(runId!);
        if (!cancelled) setDetail(data);
      } catch {
        if (!cancelled) setError("Could not load this pipeline run.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [runId]);

  if (loading) {
    return (
      <div className="px-8 py-7">
        <p className="text-sm text-[var(--color-text-muted)]">Loading run details…</p>
      </div>
    );
  }

  if (error || !detail) {
    return (
      <div className="px-8 py-7">
        <p className="text-sm text-[var(--color-critical)]">{error ?? "Run not found."}</p>
        <Link to="/" className="mt-3 inline-block text-sm text-[var(--color-accent)] hover:underline">
          ← Back to overview
        </Link>
      </div>
    );
  }

  const { run, dataset, validation, cleaning_report, quality_score, anomaly_report, alerts, ai_insights } = detail;
  const completedStages = run.status === "failed" ? 9 : run.completed_at ? 9 : 4;
  const failedAtStage = run.status === "failed" ? completedStages : null;

  return (
    <div className="px-8 py-7 max-w-5xl">
      <Link
        to="/"
        className="inline-flex items-center gap-1.5 text-xs text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] mb-5"
      >
        <ArrowLeft size={14} /> Overview
      </Link>

      <header className="flex items-start justify-between mb-6">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="font-display text-2xl font-semibold">{dataset.filename}</h1>
            <StatusBadge status={run.status} />
          </div>
          <p className="mt-1 text-sm text-[var(--color-text-secondary)] font-mono">
            {dataset.row_count} rows · {dataset.column_count} columns · run {run.id.slice(0, 8)}
          </p>
        </div>
        {quality_score && <QualityScoreRing score={quality_score.overall_score} />}
      </header>

      <Card className="p-5 mb-6">
        <PipelineTrail completedStages={completedStages} failedAtStage={failedAtStage} />
      </Card>

      {run.status === "failed" && run.error_message && (
        <Card className="p-4 mb-6 border-[var(--color-critical)]">
          <p className="text-sm font-medium text-[var(--color-critical)] mb-1">Pipeline failed</p>
          <p className="text-sm text-[var(--color-text-secondary)] font-mono">{run.error_message}</p>
        </Card>
      )}

      {quality_score && (
        <Card className="p-5 mb-6">
          <h2 className="font-display text-sm font-semibold mb-4">Quality Breakdown</h2>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
            {SCORE_DIMENSIONS.map((dim) => {
              const value = quality_score[dim];
              const color =
                value >= 80 ? "var(--color-healthy)" : value >= 60 ? "var(--color-warning)" : "var(--color-critical)";
              return (
                <div key={dim}>
                  <div className="flex items-baseline justify-between mb-1">
                    <span className="text-xs text-[var(--color-text-secondary)] capitalize">{dim}</span>
                    <span className="text-xs font-mono" style={{ color }}>
                      {value}
                    </span>
                  </div>
                  <div className="h-1.5 rounded-full bg-[var(--color-border-bright)] overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all duration-500"
                      style={{ width: `${value}%`, backgroundColor: color }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      )}

      {alerts.length > 0 && (
        <Card className="p-5 mb-6">
          <div className="flex items-center gap-2 mb-3">
            <TriangleAlert size={16} className="text-[var(--color-warning)]" />
            <h2 className="font-display text-sm font-semibold">Alerts ({alerts.length})</h2>
          </div>
          <div className="space-y-2">
            {alerts.map((alert) => (
              <div key={alert.id} className="flex items-start gap-3 py-2 border-t border-[var(--color-border)] first:border-t-0 first:pt-0">
                <StatusBadge status={alert.severity} />
                <div>
                  <p className="text-sm font-medium">{alert.title}</p>
                  <p className="text-xs text-[var(--color-text-secondary)] mt-0.5">{alert.message}</p>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {ai_insights && (
        <Card className="p-5 mb-6">
          <div className="flex items-center gap-2 mb-3">
            <Sparkles size={16} className="text-[var(--color-accent)]" />
            <h2 className="font-display text-sm font-semibold">AI Insights</h2>
            {ai_insights.mock_mode && (
              <span className="text-[10px] font-mono uppercase tracking-wide text-[var(--color-text-muted)] bg-[var(--color-surface-raised)] px-2 py-0.5 rounded">
                mock mode
              </span>
            )}
          </div>
          <p className="text-sm text-[var(--color-text-secondary)] mb-4">{ai_insights.executive_summary}</p>

          {ai_insights.root_causes.length > 0 && (
            <div className="mb-4">
              <p className="text-xs font-mono uppercase tracking-wide text-[var(--color-text-muted)] mb-2">
                Root Causes
              </p>
              <ul className="space-y-1.5">
                {ai_insights.root_causes.map((cause, i) => (
                  <li key={i} className="text-sm text-[var(--color-text-secondary)] flex gap-2">
                    <span className="text-[var(--color-critical)]">•</span>
                    {cause}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {ai_insights.suggested_fixes.length > 0 && (
            <div>
              <p className="text-xs font-mono uppercase tracking-wide text-[var(--color-text-muted)] mb-2">
                Suggested Fixes
              </p>
              <ul className="space-y-1.5">
                {ai_insights.suggested_fixes.map((fix, i) => (
                  <li key={i} className="text-sm text-[var(--color-text-secondary)] flex gap-2">
                    <span className="text-[var(--color-healthy)]">•</span>
                    {fix}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Card>
      )}

      {cleaning_report && cleaning_report.changes.length > 0 && (
        <Card className="p-5 mb-6">
          <div className="flex items-center gap-2 mb-3">
            <Wrench size={16} className="text-[var(--color-healthy)]" />
            <h2 className="font-display text-sm font-semibold">
              Cleaning Report — {cleaning_report.total_cells_changed} cells changed
            </h2>
          </div>
          <div className="space-y-2">
            {cleaning_report.changes.map((change, i) => (
              <div key={i} className="text-sm text-[var(--color-text-secondary)] py-2 border-t border-[var(--color-border)] first:border-t-0 first:pt-0">
                <span className="font-mono text-[var(--color-text-primary)]">{change.column}</span>
                {" — "}
                {change.detail}
              </div>
            ))}
          </div>
        </Card>
      )}

      {validation && (
        <Card className="p-5 mb-6">
          <div className="flex items-center gap-2 mb-3">
            <ListChecks size={16} className="text-[var(--color-text-secondary)]" />
            <h2 className="font-display text-sm font-semibold">
              Validation — {validation.total_issues} issues found
            </h2>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
            <div>
              <p className="text-xs text-[var(--color-text-muted)] mb-1">Missing Values</p>
              <p className="font-mono">{Object.values(validation.missing_values).reduce((a, b) => a + b, 0)}</p>
            </div>
            <div>
              <p className="text-xs text-[var(--color-text-muted)] mb-1">Range Violations</p>
              <p className="font-mono">{Object.values(validation.range_violations).reduce((a, b) => a + b, 0)}</p>
            </div>
            <div>
              <p className="text-xs text-[var(--color-text-muted)] mb-1">Pattern Violations</p>
              <p className="font-mono">{Object.values(validation.pattern_violations).reduce((a, b) => a + b, 0)}</p>
            </div>
            <div>
              <p className="text-xs text-[var(--color-text-muted)] mb-1">Duplicates</p>
              <p className="font-mono">{validation.duplicate_rows.exact.length + validation.duplicate_rows.fuzzy_count}</p>
            </div>
          </div>
        </Card>
      )}

      {anomaly_report && anomaly_report.has_anomalies && (
        <Card className="p-5 mb-6">
          <h2 className="font-display text-sm font-semibold mb-3">Anomalies Detected</h2>
          {anomaly_report.historical_anomalies.map((a, i) => (
            <div key={i} className="text-sm text-[var(--color-text-secondary)] py-2 border-t border-[var(--color-border)] first:border-t-0 first:pt-0">
              {a.message}
            </div>
          ))}
          {anomaly_report.row_outliers.length > 0 && (
            <p className="text-sm text-[var(--color-text-secondary)] py-2 border-t border-[var(--color-border)]">
              {anomaly_report.row_outliers.length} row(s) flagged as multivariate outliers.
            </p>
          )}
        </Card>
      )}
    </div>
  );
}

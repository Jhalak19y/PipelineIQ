import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { api } from "../lib/api";
import type { Dataset, QualityTrendPoint } from "../types/api";
import { Card } from "../components/Card";

export function QualityPage() {
  const [trends, setTrends] = useState<QualityTrendPoint[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [t, d] = await Promise.all([api.getTrends(), api.listDatasets()]);
        if (!cancelled) {
          setTrends(t);
          setDatasets(d);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  const chartData = trends.map((t) => ({
    time: new Date(t.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    score: t.quality_score,
  }));

  return (
    <div className="px-8 py-7 max-w-6xl">
      <header className="mb-7">
        <h1 className="font-display text-2xl font-semibold">Quality Dashboard</h1>
        <p className="mt-1 text-sm text-[var(--color-text-secondary)]">
          Quality score trends and dataset inventory.
        </p>
      </header>

      <Card className="p-5 mb-6">
        <h2 className="font-display text-sm font-semibold mb-4">Quality Score Over Time</h2>
        {chartData.length === 0 ? (
          <p className="text-sm text-[var(--color-text-muted)] py-10 text-center">
            No data yet — run a pipeline to see trends.
          </p>
        ) : (
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
              <XAxis dataKey="time" stroke="var(--color-text-muted)" fontSize={11} />
              <YAxis domain={[0, 100]} stroke="var(--color-text-muted)" fontSize={11} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "var(--color-surface-raised)",
                  border: "1px solid var(--color-border-bright)",
                  borderRadius: 8,
                  fontSize: 12,
                }}
              />
              <Line type="monotone" dataKey="score" stroke="var(--color-accent)" strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        )}
      </Card>

      <Card className="overflow-hidden">
        <div className="px-5 py-4 border-b border-[var(--color-border)]">
          <h2 className="font-display text-sm font-semibold">Datasets</h2>
        </div>
        {datasets.length === 0 && !loading ? (
          <div className="px-5 py-10 text-center">
            <p className="text-sm text-[var(--color-text-secondary)]">No datasets uploaded yet.</p>
            <Link to="/upload" className="mt-3 inline-block text-sm text-[var(--color-accent)] hover:underline">
              Upload your first dataset →
            </Link>
          </div>
        ) : (
          <div className="divide-y divide-[var(--color-border)]">
            {datasets.map((ds) => (
              <div key={ds.id} className="flex items-center justify-between px-5 py-3.5">
                <div>
                  <p className="text-sm font-medium">{ds.filename}</p>
                  <p className="text-xs text-[var(--color-text-muted)] font-mono mt-0.5">
                    {ds.row_count} rows · {ds.column_count} cols · {ds.file_type}
                  </p>
                </div>
                <span className="text-xs text-[var(--color-text-muted)]">
                  {new Date(ds.uploaded_at).toLocaleDateString()}
                </span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

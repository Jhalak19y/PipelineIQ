import clsx from "clsx";
import type { PipelineStatus, AlertSeverity } from "../types/api";

const STATUS_STYLES: Record<string, { bg: string; text: string; dot: string }> = {
  healthy: { bg: "bg-[var(--color-healthy-dim)]", text: "text-[var(--color-healthy)]", dot: "bg-[var(--color-healthy)]" },
  warning: { bg: "bg-[var(--color-warning-dim)]", text: "text-[var(--color-warning)]", dot: "bg-[var(--color-warning)]" },
  critical: { bg: "bg-[var(--color-critical-dim)]", text: "text-[var(--color-critical)]", dot: "bg-[var(--color-critical)]" },
  failed: { bg: "bg-[var(--color-critical-dim)]", text: "text-[var(--color-critical)]", dot: "bg-[var(--color-critical)]" },
  running: { bg: "bg-[var(--color-accent-dim)]", text: "text-[var(--color-accent)]", dot: "bg-[var(--color-accent)]" },
  pending: { bg: "bg-[var(--color-surface-raised)]", text: "text-[var(--color-text-secondary)]", dot: "bg-[var(--color-text-secondary)]" },
  info: { bg: "bg-[var(--color-accent-dim)]", text: "text-[var(--color-accent)]", dot: "bg-[var(--color-accent)]" },
};

interface StatusBadgeProps {
  status: PipelineStatus | AlertSeverity;
  pulse?: boolean;
}

export function StatusBadge({ status, pulse = false }: StatusBadgeProps) {
  const style = STATUS_STYLES[status] ?? STATUS_STYLES.pending;

  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium font-mono uppercase tracking-wide",
        style.bg,
        style.text
      )}
    >
      <span className={clsx("h-1.5 w-1.5 rounded-full", style.dot, pulse && status === "running" && "animate-pulse")} />
      {status}
    </span>
  );
}

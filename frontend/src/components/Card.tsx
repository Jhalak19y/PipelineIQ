import clsx from "clsx";
import type { ReactNode, HTMLAttributes } from "react";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
  className?: string;
}

export function Card({ children, className, ...rest }: CardProps) {
  return (
    <div
      className={clsx(
        "rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)]",
        className
      )}
      {...rest}
    >
      {children}
    </div>
  );
}

interface StatCardProps {
  label: string;
  value: string | number;
  sublabel?: string;
  accent?: "default" | "healthy" | "warning" | "critical";
  icon?: ReactNode;
}

const ACCENT_TEXT: Record<string, string> = {
  default: "text-[var(--color-text-primary)]",
  healthy: "text-[var(--color-healthy)]",
  warning: "text-[var(--color-warning)]",
  critical: "text-[var(--color-critical)]",
};

export function StatCard({ label, value, sublabel, accent = "default", icon }: StatCardProps) {
  return (
    <Card className="p-5">
      <div className="flex items-start justify-between">
        <span className="text-xs font-mono uppercase tracking-wide text-[var(--color-text-secondary)]">
          {label}
        </span>
        {icon && <span className="text-[var(--color-text-muted)]">{icon}</span>}
      </div>
      <div className={clsx("mt-2 text-3xl font-display font-semibold", ACCENT_TEXT[accent])}>
        {value}
      </div>
      {sublabel && (
        <div className="mt-1 text-xs text-[var(--color-text-muted)]">{sublabel}</div>
      )}
    </Card>
  );
}

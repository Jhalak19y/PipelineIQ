import clsx from "clsx";

const STAGES = [
  "Upload",
  "Validate",
  "Clean",
  "Duplicates",
  "Schema",
  "Score",
  "Anomaly",
  "AI Insights",
  "Alerts",
] as const;

interface PipelineTrailProps {
  /** Number of stages completed (0-9). 9 = fully done. */
  completedStages: number;
  /** If true, current stage pulses to indicate active processing. */
  isRunning?: boolean;
  /** If set, this stage index (0-based) failed and trail stops there in red. */
  failedAtStage?: number | null;
}

export function PipelineTrail({ completedStages, isRunning = false, failedAtStage = null }: PipelineTrailProps) {
  return (
    <div className="flex items-center w-full overflow-x-auto scrollbar-thin pb-1">
      {STAGES.map((stage, i) => {
        const isFailed = failedAtStage === i;
        const isDone = !isFailed && i < completedStages;
        const isActive = !isFailed && i === completedStages && isRunning;
        const isPending = !isFailed && i >= completedStages && !isActive;

        return (
          <div key={stage} className="flex items-center flex-shrink-0">
            <div className="flex flex-col items-center gap-1.5 min-w-[64px]">
              <div
                className={clsx(
                  "h-3 w-3 rounded-full border-2 transition-colors duration-300",
                  isFailed && "bg-[var(--color-critical)] border-[var(--color-critical)]",
                  isDone && "bg-[var(--color-healthy)] border-[var(--color-healthy)]",
                  isActive && "bg-[var(--color-accent)] border-[var(--color-accent)] animate-pulse",
                  isPending && "bg-transparent border-[var(--color-border-bright)]"
                )}
              />
              <span
                className={clsx(
                  "text-[10px] font-mono uppercase tracking-wide whitespace-nowrap",
                  isFailed && "text-[var(--color-critical)]",
                  isDone && "text-[var(--color-text-secondary)]",
                  isActive && "text-[var(--color-accent)]",
                  isPending && "text-[var(--color-text-muted)]"
                )}
              >
                {stage}
              </span>
            </div>
            {i < STAGES.length - 1 && (
              <div
                className={clsx(
                  "h-[1.5px] w-6 sm:w-10 flex-shrink-0 -mt-4 transition-colors duration-300",
                  isFailed || i >= completedStages
                    ? "bg-[var(--color-border-bright)]"
                    : "bg-[var(--color-healthy)]"
                )}
              />
            )}
          </div>
        );
      })}
    </div>
  );
}

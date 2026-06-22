export type PipelineStatus = "pending" | "running" | "healthy" | "warning" | "critical" | "failed";
export type AlertSeverity = "info" | "warning" | "critical";

export interface Dataset {
  id: string;
  filename: string;
  file_type: string;
  row_count: number;
  column_count: number;
  uploaded_at: string;
}

export interface ValidationReport {
  missing_values: Record<string, number>;
  type_violations: Record<string, number>;
  range_violations: Record<string, number>;
  pattern_violations: Record<string, number>;
  duplicate_rows: { exact: number[]; fuzzy_count: number };
  schema_drift: {
    columns_added: string[];
    columns_removed: string[];
    type_changes: Record<string, { previous: string; current: string }>;
  };
  total_issues: number;
}

export interface CleaningChange {
  column: string;
  change_type: "imputation" | "string_cleanup" | "standardization" | "outlier_cap";
  rows_affected: number;
  detail: string;
}

export interface CleaningReport {
  changes: CleaningChange[];
  total_cells_changed: number;
  rows_before: number;
  rows_after: number;
}

export interface QualityScore {
  completeness: number;
  consistency: number;
  accuracy: number;
  uniqueness: number;
  validity: number;
  timeliness: number;
  overall_score: number;
}

export interface HistoricalAnomaly {
  metric: string;
  current_value: number;
  historical_average: number;
  deviation_pct: number;
  severity: "warning" | "critical";
  message: string;
}

export interface RowOutlier {
  row_index: number;
  anomaly_score: number;
  columns_considered: string[];
}

export interface AnomalyReport {
  historical_anomalies: HistoricalAnomaly[];
  row_outliers: RowOutlier[];
  has_anomalies: boolean;
}

export interface Alert {
  id: string;
  severity: AlertSeverity;
  title: string;
  message: string;
  triggered_at: string;
  acknowledged: boolean;
}

export interface AIInsights {
  executive_summary: string;
  root_causes: string[];
  suggested_fixes: string[];
  mock_mode: boolean;
}

export interface PipelineRun {
  id: string;
  dataset_id: string;
  status: PipelineStatus;
  started_at: string;
  completed_at: string | null;
  duration_ms: number | null;
  error_message: string | null;
}

export interface PipelineRunDetail {
  run: PipelineRun;
  dataset: Dataset;
  validation: ValidationReport | null;
  cleaning_report: CleaningReport | null;
  quality_score: QualityScore | null;
  anomaly_report: AnomalyReport | null;
  alerts: Alert[];
  ai_insights: AIInsights | null;
}

export interface MonitoringOverview {
  total_datasets: number;
  total_pipeline_runs: number;
  healthy_runs: number;
  failed_runs: number;
  success_rate_pct: number;
  average_quality_score: number | null;
  unacknowledged_alerts: number;
}

export interface QualityTrendPoint {
  timestamp: string;
  quality_score: number;
}

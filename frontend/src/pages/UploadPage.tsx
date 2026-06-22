import { useCallback, useState } from "react";
import type React from "react";
import { useNavigate } from "react-router-dom";
import { UploadCloud, FileText, Loader2 } from "lucide-react";
import clsx from "clsx";
import { api } from "../lib/api";
import { Card } from "../components/Card";

const ACCEPTED_EXTENSIONS = [".csv", ".xlsx", ".xls", ".json", ".parquet"];

export function UploadPage() {
  const navigate = useNavigate();
  const [isDragging, setIsDragging] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<"idle" | "uploading" | "running" | "error">("idle");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleFiles = useCallback((files: FileList | null) => {
    if (!files || files.length === 0) return;
    const candidate = files[0];
    const ext = "." + candidate.name.split(".").pop()?.toLowerCase();
    if (!ACCEPTED_EXTENSIONS.includes(ext)) {
      setErrorMessage(`'${ext}' isn't supported. Use CSV, Excel, JSON, or Parquet.`);
      setStatus("error");
      return;
    }
    setErrorMessage(null);
    setStatus("idle");
    setFile(candidate);
  }, []);

  const handleSubmit = useCallback(async () => {
    if (!file) return;
    setStatus("uploading");
    setErrorMessage(null);
    try {
      const dataset = await api.uploadDataset(file);
      setStatus("running");
      const run = await api.runPipeline(dataset.id);
      navigate(`/runs/${run.id}`);
    } catch (err) {
      const message =
        err && typeof err === "object" && "response" in err
          ? // @ts-expect-error - axios error shape
            err.response?.data?.detail ?? "Upload failed."
          : "Could not reach the backend.";
      setErrorMessage(typeof message === "string" ? message : "Upload failed.");
      setStatus("error");
    }
  }, [file, navigate]);

  return (
    <div className="px-8 py-7 max-w-3xl">
      <header className="mb-7">
        <h1 className="font-display text-2xl font-semibold">Upload Dataset</h1>
        <p className="mt-1 text-sm text-[var(--color-text-secondary)]">
          Drop a file to run it through validation, cleaning, duplicate detection, and quality scoring.
        </p>
      </header>

      <Card
        className={clsx(
          "border-2 border-dashed p-12 text-center transition-colors cursor-pointer",
          isDragging ? "border-[var(--color-accent)] bg-[var(--color-accent-dim)]" : "border-[var(--color-border-bright)]"
        )}
        onDragOver={(e: React.DragEvent) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e: React.DragEvent) => {
          e.preventDefault();
          setIsDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        onClick={() => document.getElementById("file-input")?.click()}
      >
        <input
          id="file-input"
          type="file"
          className="hidden"
          accept={ACCEPTED_EXTENSIONS.join(",")}
          onChange={(e) => handleFiles(e.target.files)}
        />

        {file ? (
          <div className="flex flex-col items-center gap-2">
            <FileText size={32} className="text-[var(--color-accent)]" />
            <p className="font-mono text-sm">{file.name}</p>
            <p className="text-xs text-[var(--color-text-muted)]">
              {(file.size / 1024).toFixed(1)} KB
            </p>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-2">
            <UploadCloud size={32} className="text-[var(--color-text-muted)]" />
            <p className="text-sm text-[var(--color-text-secondary)]">
              Drag a file here, or click to browse
            </p>
            <p className="text-xs text-[var(--color-text-muted)] font-mono">
              CSV · XLSX · JSON · Parquet
            </p>
          </div>
        )}
      </Card>

      {errorMessage && (
        <p className="mt-3 text-sm text-[var(--color-critical)]">{errorMessage}</p>
      )}

      <button
        onClick={handleSubmit}
        disabled={!file || status === "uploading" || status === "running"}
        className={clsx(
          "mt-5 inline-flex items-center gap-2 rounded-md px-5 py-2.5 text-sm font-medium transition-colors",
          !file || status === "uploading" || status === "running"
            ? "bg-[var(--color-surface-raised)] text-[var(--color-text-muted)] cursor-not-allowed"
            : "bg-[var(--color-accent)] text-[var(--color-base)] hover:opacity-90"
        )}
      >
        {(status === "uploading" || status === "running") && (
          <Loader2 size={16} className="animate-spin" />
        )}
        {status === "uploading" && "Uploading…"}
        {status === "running" && "Running pipeline…"}
        {status !== "uploading" && status !== "running" && "Run Pipeline"}
      </button>
    </div>
  );
}

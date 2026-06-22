import axios from "axios";
import type {
  Dataset,
  MonitoringOverview,
  PipelineRun,
  PipelineRunDetail,
  QualityTrendPoint,
} from "../types/api";

const client = axios.create({
  baseURL: "/api",
});

export const api = {
  uploadDataset: async (file: File): Promise<Dataset> => {
    const formData = new FormData();
    formData.append("file", file);
    const { data } = await client.post<Dataset>("/datasets/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },

  listDatasets: async (): Promise<Dataset[]> => {
    const { data } = await client.get<Dataset[]>("/datasets");
    return data;
  },

  getDataset: async (id: string): Promise<Dataset> => {
    const { data } = await client.get<Dataset>(`/datasets/${id}`);
    return data;
  },

  runPipeline: async (datasetId: string): Promise<PipelineRun> => {
    const { data } = await client.post<PipelineRun>(`/pipelines/run/${datasetId}`);
    return data;
  },

  listPipelineRuns: async (): Promise<PipelineRun[]> => {
    const { data } = await client.get<PipelineRun[]>("/pipelines");
    return data;
  },

  getPipelineRun: async (runId: string): Promise<PipelineRunDetail> => {
    const { data } = await client.get<PipelineRunDetail>(`/pipelines/${runId}`);
    return data;
  },

  getOverview: async (): Promise<MonitoringOverview> => {
    const { data } = await client.get<MonitoringOverview>("/monitoring/overview");
    return data;
  },

  getTrends: async (): Promise<QualityTrendPoint[]> => {
    const { data } = await client.get<QualityTrendPoint[]>("/monitoring/trends");
    return data;
  },
};

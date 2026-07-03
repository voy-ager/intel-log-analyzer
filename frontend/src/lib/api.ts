import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8001";

export const api = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
  timeout: 60000,
});

export interface SimilarCase {
  log_id: string;
  similarity_score: number;
  failure_type: string;
  component: string;
  root_cause: string;
  resolution: string;
  platform: string;
  snippet: string;
}

export interface AnalysisResult {
  analysis_id: string;
  failure_type: string;
  component: string;
  severity: string;
  root_cause: string;
  confidence: number;
  confidence_label: string;
  affected_components: string[];
  explanation: string;
  recommended_actions: string[];
  similar_cases: SimilarCase[];
  bug_report_title: string;
  bug_report_description: string;
  mock_mode: boolean;
  platform: string;
  build_id: string;
  created_at: string;
}

// Sanitize inputs before sending
api.interceptors.request.use((config) => {
  if (config.data && typeof config.data === "object") {
    // Enforce log content size limit on frontend
    if (
      config.data.log_content &&
      config.data.log_content.length > 50_000
    ) {
      config.data.log_content = config.data.log_content.slice(0, 50_000);
    }
    // Sanitize platform and build_id
    if (config.data.platform) {
      config.data.platform = String(config.data.platform).slice(0, 50);
    }
    if (config.data.build_id) {
      config.data.build_id = String(config.data.build_id).slice(0, 50);
    }
  }
  return config;
});

// Handle auth errors and server errors globally
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 429) {
      return Promise.reject(
        new Error("Too many requests — please wait before analyzing again.")
      );
    }
    if (error.response?.status === 413) {
      return Promise.reject(new Error("Log content too large — max 50,000 characters."));
    }
    if (error.response?.status >= 500) {
      return Promise.reject(
        new Error("Server error — ensure the backend is running on port 8001.")
      );
    }
    return Promise.reject(error);
  }
);

export const analyzeLog = (data: {
  log_content: string;
  platform: string;
  build_id: string;
}) => api.post<AnalysisResult>("/api/analyze", data);

export const approveAnalysis = (
  analysis_id: string,
  data: {
    edited_root_cause?: string;
    edited_actions?: string[];
    engineer_notes?: string;
  }
) => api.post(`/api/analyze/${analysis_id}/approve`, data);

export const getHistory = () => api.get("/api/history");
export const getAnalysis = (id: string) =>
  api.get<AnalysisResult>(`/api/history/${id}`);
export const getKbStats = () => api.get("/api/knowledge-base/stats");
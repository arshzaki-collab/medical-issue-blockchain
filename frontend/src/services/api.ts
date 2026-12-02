import axios from "axios";
import type {
  AIAnalysis,
  AIModelInfo,
  AuditLog,
  BlockchainStatus,
  BlockchainTransaction,
  BlockchainVerification,
  DashboardOverview,
  MedicalImage,
  MedicalRecord,
  Patient,
  TokenResponse,
  User,
} from "../types";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("medchain_access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original?._retry) {
      original._retry = true;
      const refreshToken = localStorage.getItem("medchain_refresh_token");
      if (refreshToken) {
        try {
          const res = await axios.post<TokenResponse>(`${API_BASE_URL}/auth/refresh`, {
            refresh_token: refreshToken,
          });
          localStorage.setItem("medchain_access_token", res.data.access_token);
          localStorage.setItem("medchain_refresh_token", res.data.refresh_token);
          original.headers.Authorization = `Bearer ${res.data.access_token}`;
          return apiClient(original);
        } catch {
          localStorage.removeItem("medchain_access_token");
          localStorage.removeItem("medchain_refresh_token");
        }
      }
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  login: (email: string, password: string) =>
    apiClient.post<TokenResponse>("/auth/login", { email, password }).then((r) => r.data),
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    role: "DOCTOR" | "PATIENT";
    specialty?: string;
  }) => apiClient.post<TokenResponse>("/auth/register", payload).then((r) => r.data),
  me: () => apiClient.get<User>("/auth/me").then((r) => r.data),
  updateMe: (payload: { full_name?: string; specialty?: string; wallet_address?: string }) =>
    apiClient.put<User>("/auth/me", payload).then((r) => r.data),
  logout: (refresh_token: string) =>
    apiClient.post("/auth/logout", { refresh_token }).then((r) => r.data),
};

export const patientsApi = {
  list: (search?: string) =>
    apiClient
      .get<Patient[]>("/patients", { params: search ? { search } : {} })
      .then((r) => r.data),
  get: (id: string) => apiClient.get<Patient>(`/patients/${id}`).then((r) => r.data),
  create: (payload: {
    full_name: string;
    sex: string;
    blood_group?: string;
    date_of_birth?: string;
    contact_phone?: string;
    clinical_notes?: string;
    pseudo_id?: string;
  }) => apiClient.post<Patient>("/patients", payload).then((r) => r.data),
  update: (id: string, payload: Partial<Patient>) =>
    apiClient.put<Patient>(`/patients/${id}`, payload).then((r) => r.data),
  history: (id: string) =>
    apiClient
      .get<{
        patient: Patient;
        images: MedicalImage[];
        analyses: AIAnalysis[];
        records: MedicalRecord[];
      }>(`/patients/${id}/history`)
      .then((r) => r.data),
};

export const imagesApi = {
  upload: (formData: FormData) =>
    apiClient
      .post<MedicalImage>("/images/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data),
  list: (patientId?: string) =>
    apiClient
      .get<MedicalImage[]>("/images", { params: patientId ? { patient_id: patientId } : {} })
      .then((r) => r.data),
  get: (id: string) => apiClient.get<MedicalImage>(`/images/${id}`).then((r) => r.data),
  fetchProtectedBlobUrl: async (path: string): Promise<string> => {
    const res = await apiClient.get(path, { responseType: "blob" });
    return URL.createObjectURL(res.data);
  },
};

export const aiApi = {
  models: () => apiClient.get<{ models: AIModelInfo[] }>("/ai/models").then((r) => r.data.models),
  evaluations: () => apiClient.get("/ai/evaluations").then((r) => r.data),
  analyze: (payload: { image_id: string; architecture: string; modality?: string }) =>
    apiClient.post<AIAnalysis>("/ai/analyze", payload).then((r) => r.data),
  listAnalyses: () => apiClient.get<AIAnalysis[]>("/ai/analyses").then((r) => r.data),
  getAnalysis: (id: string) => apiClient.get<AIAnalysis>(`/ai/analyses/${id}`).then((r) => r.data),
};

export const recordsApi = {
  list: (patientId?: string) =>
    apiClient
      .get<MedicalRecord[]>("/records", { params: patientId ? { patient_id: patientId } : {} })
      .then((r) => r.data),
  get: (id: string) => apiClient.get<MedicalRecord>(`/records/${id}`).then((r) => r.data),
  create: (payload: {
    analysis_id: string;
    doctor_review_status: string;
    doctor_diagnosis: string;
    doctor_notes: string;
    anchor_to_blockchain: boolean;
  }) => apiClient.post<MedicalRecord>("/records", payload).then((r) => r.data),
  reportJson: (id: string) => apiClient.get(`/records/${id}/report`).then((r) => r.data),
  downloadReportPdf: async (id: string, recordCode: string) => {
    const res = await apiClient.get(`/records/${id}/report?format=pdf`, {
      responseType: "blob",
    });
    const url = URL.createObjectURL(res.data);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${recordCode}_diagnostic_report.pdf`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },
};

export const blockchainApi = {
  status: () => apiClient.get<BlockchainStatus>("/blockchain/status").then((r) => r.data),
  anchor: (record_id: string) =>
    apiClient.post<BlockchainTransaction>("/blockchain/records", { record_id }).then((r) => r.data),
  verify: (recordId: string) =>
    apiClient.get<BlockchainVerification>(`/blockchain/verify/${recordId}`).then((r) => r.data),
  transactions: () =>
    apiClient.get<BlockchainTransaction[]>("/blockchain/transactions").then((r) => r.data),
};

export const dashboardApi = {
  overview: () => apiClient.get<DashboardOverview>("/dashboard/overview").then((r) => r.data),
  analytics: () => apiClient.get("/dashboard/analytics").then((r) => r.data),
};

export const adminApi = {
  users: () => apiClient.get<User[]>("/users").then((r) => r.data),
  createUser: (payload: {
    email: string;
    password: string;
    full_name: string;
    role: string;
    specialty?: string;
  }) => apiClient.post<User>("/users", payload).then((r) => r.data),
  updateUser: (id: string, payload: { role?: string; is_active?: boolean; specialty?: string }) =>
    apiClient.put<User>(`/users/${id}`, payload).then((r) => r.data),
  auditLogs: (action?: string) =>
    apiClient
      .get<AuditLog[]>("/audit/logs", { params: action ? { action } : {} })
      .then((r) => r.data),
  organizations: () => apiClient.get("/organizations").then((r) => r.data),
};

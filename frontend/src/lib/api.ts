// PlantDoc AI — API Client

import axios from 'axios';
import type {
  TokenResponse, LoginRequest, RegisterRequest,
  DiagnosisResponse, DiagnosisSummary, PaginatedResponse,
  Crop, Disease, DashboardStats, FeedbackRequest,
  PlantProfile, TimelineData, HealthObservation, ObservationComparisonResponse,
  AdminStats, ModelPerformance,
  AssistantResponse, SystemCapabilities, ModelObservatoryResponse,
  SolutionDiscoveryResponse, SolutionResource, AskResourceResponse,
  SolutionsAnalyticsResponse,
} from '../types';

const rawApiUrl = (import.meta as any).env?.VITE_API_BASE_URL || (import.meta as any).env?.VITE_API_URL || '';
const baseApiUrl = rawApiUrl.replace(/\/+$/, '');

const api = axios.create({
  baseURL: baseApiUrl ? `${baseApiUrl}/api/v1` : '/api/v1',
  headers: { 'Content-Type': 'application/json' },
});

// Inject auth token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('plantdoc_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle auth errors globally
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('plantdoc_token');
      localStorage.removeItem('plantdoc_user');
      if (window.location.pathname !== '/login' && window.location.pathname !== '/') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(err);
  }
);

// ============================================
// Auth
// ============================================

export const authApi = {
  register: (data: RegisterRequest) =>
    api.post<TokenResponse>('/auth/register', data).then(r => r.data),

  login: (data: LoginRequest) =>
    api.post<TokenResponse>('/auth/login', data).then(r => r.data),

  me: () =>
    api.get('/auth/me').then(r => r.data),
};

// ============================================
// Diagnosis
// ============================================

export const diagnosisApi = {
  analyze: (file: File, cropHint?: string, plantProfileId?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    if (cropHint) formData.append('crop_hint', cropHint);
    if (plantProfileId) formData.append('plant_profile_id', plantProfileId);
    return api.post<DiagnosisResponse>('/diagnosis/analyze', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then(r => r.data);
  },

  get: (id: string) =>
    api.get<DiagnosisResponse>(`/diagnosis/${id}`).then(r => r.data),

  history: (params: {
    page?: number;
    per_page?: number;
    crop?: string;
    disease?: string;
    severity?: string;
  } = {}) =>
    api.get<PaginatedResponse<DiagnosisSummary>>('/diagnosis/history/list', { params }).then(r => r.data),

  dashboardStats: () =>
    api.get<DashboardStats>('/diagnosis/dashboard/stats').then(r => r.data),

  delete: (id: string) =>
    api.delete(`/diagnosis/${id}`).then(r => r.data),
};

// ============================================
// Crops & Diseases
// ============================================

export const cropsApi = {
  list: () => api.get<Crop[]>('/crops').then(r => r.data),
  get: (id: string) => api.get<Crop>(`/crops/${id}`).then(r => r.data),
};

export const diseasesApi = {
  list: (cropId?: string) =>
    api.get<Disease[]>('/diseases', { params: cropId ? { crop_id: cropId } : {} }).then(r => r.data),
  search: (q: string) =>
    api.get<Disease[]>('/diseases/search', { params: { q } }).then(r => r.data),
  get: (id: string) => api.get<Disease>(`/diseases/${id}`).then(r => r.data),
};

// ============================================
// Feedback
// ============================================

export const feedbackApi = {
  submit: (data: FeedbackRequest) =>
    api.post('/feedback', data).then(r => r.data),
};

// ============================================
// Timeline
// ============================================

export const timelineApi = {
  listProfiles: () =>
    api.get<PlantProfile[]>('/timeline/profiles').then(r => r.data),
  createProfile: (data: { name: string; crop_id?: string; location?: string; notes?: string }) =>
    api.post<PlantProfile>('/timeline/profiles', data).then(r => r.data),
  deleteProfile: (profileId: string) =>
    api.delete(`/timeline/profiles/${profileId}`).then(r => r.data),
  getTimeline: (profileId: string) =>
    api.get<TimelineData>(`/timeline/profiles/${profileId}`).then(r => r.data),
  addObservation: (profileId: string, data: {
    observed_at?: string;
    severity_category?: string;
    severity_score?: number;
    affected_area_percentage?: number;
    disease_name?: string;
    notes?: string;
    diagnosis_id?: string;
  }) =>
    api.post<HealthObservation>(`/timeline/profiles/${profileId}/observations`, data).then(r => r.data),
  deleteObservation: (observationId: string) =>
    api.delete(`/timeline/observations/${observationId}`).then(r => r.data),
  compare: (obs1Id: string, obs2Id: string) =>
    api.get<ObservationComparisonResponse>('/timeline/compare', {
      params: { obs1_id: obs1Id, obs2_id: obs2Id }
    }).then(r => r.data),
};

// ============================================
// Reports
// ============================================

export const reportsApi = {
  download: (diagnosisId: string) =>
    api.get(`/reports/${diagnosisId}`, { responseType: 'blob' }).then(r => {
      const url = window.URL.createObjectURL(new Blob([r.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `PlantDoc_Report.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
    }),
};

// ============================================
// Admin
// ============================================

export const adminApi = {
  stats: () => api.get<AdminStats>('/admin/statistics').then(r => r.data),
  users: () => api.get('/admin/users').then(r => r.data),
  deactivateUser: (id: string) => api.patch(`/admin/users/${id}/deactivate`).then(r => r.data),
  activateUser: (id: string) => api.patch(`/admin/users/${id}/activate`).then(r => r.data),
  feedback: () => api.get('/admin/feedback').then(r => r.data),
  diagnoses: () => api.get('/admin/diagnoses').then(r => r.data),
  modelPerformance: () => api.get<ModelPerformance>('/admin/model-performance').then(r => r.data),
  modelObservatory: () => api.get<ModelObservatoryResponse>('/admin/model-observatory').then(r => r.data),
};

// ============================================
// Assistant
// ============================================

export const assistantApi = {
  ask: (question: string, diagnosisId?: string) =>
    api.post<AssistantResponse>('/assistant/ask', {
      question,
      diagnosis_id: diagnosisId,
    }).then(r => r.data),

  suggestions: (diagnosisId: string) =>
    api.get<string[]>(`/assistant/suggestions/${diagnosisId}`).then(r => r.data),
};

// ============================================
// Capabilities
// ============================================

export const capabilitiesApi = {
  get: () => api.get<SystemCapabilities>('/capabilities').then(r => r.data),
};

// ============================================
// Solutions
// ============================================

export const solutionsApi = {
  discover: (diagnosisId: string, intent: string = 'manage', forceRefresh: boolean = false) =>
    api.post<SolutionDiscoveryResponse>('/solutions/discover', {
      diagnosis_id: diagnosisId,
      intent,
      force_refresh: forceRefresh,
    }).then(r => r.data),

  getByDiagnosis: (diagnosisId: string) =>
    api.get<SolutionResource[]>(`/solutions/${diagnosisId}`).then(r => r.data),

  getSaved: () =>
    api.get<SolutionResource[]>('/solutions/saved').then(r => r.data),

  toggleSave: (resourceId: string) =>
    api.post<{ is_saved: boolean; message: string }>(`/solutions/resource/${resourceId}/save`).then(r => r.data),

  submitFeedback: (resourceId: string, rating: 'useful' | 'not_useful', tag?: string, comments?: string) =>
    api.post(`/solutions/resource/${resourceId}/feedback`, { rating, tag, comments }).then(r => r.data),

  askResource: (resourceId: string, question: string) =>
    api.post<AskResourceResponse>(`/solutions/resource/${resourceId}/ask`, { question }).then(r => r.data),

  getAnalytics: () =>
    api.get<SolutionsAnalyticsResponse>('/solutions/admin/analytics').then(r => r.data),
};

export default api;

"use client";

const API_BASE = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

// ─── Token management ─────────────────────────────────────────────────────────
function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("jp_access_token");
}

export function setTokens(access: string, refresh: string) {
  localStorage.setItem("jp_access_token", access);
  localStorage.setItem("jp_refresh_token", refresh);
}

export function clearTokens() {
  localStorage.removeItem("jp_access_token");
  localStorage.removeItem("jp_refresh_token");
}

export function isLoggedIn(): boolean {
  return !!getToken();
}

// ─── Fetch wrapper ────────────────────────────────────────────────────────────
async function apiFetch<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (res.status === 401) {
    const isAuthAttempt = endpoint === "/auth/login" || endpoint === "/auth/register";
    if (!isAuthAttempt) {
      clearTokens();
      if (typeof window !== "undefined") {
        window.location.replace("/login");
      }
      throw new Error("Unauthorized");
    }
  }

  if (!res.ok) {
    const errBody = await res.json().catch(() => ({}));
    let errMsg = `API error ${res.status}`;
    if (Array.isArray(errBody.detail)) {
      errMsg = errBody.detail.map((e: any) => e.msg).join(", ");
    } else if (errBody.detail) {
      errMsg = errBody.detail;
    } else if (errBody.message) {
      errMsg = errBody.message;
    }
    throw new Error(errMsg);
  }

  return res.json();
}

async function apiUpload<T>(endpoint: string, formData: FormData): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${endpoint}`, {
    method: "POST",
    headers,
    body: formData,
  });

  if (res.status === 401) {
    clearTokens();
    if (typeof window !== "undefined") window.location.replace("/login");
    throw new Error("Unauthorized");
  }

  if (!res.ok) {
    const errBody = await res.json().catch(() => ({}));
    throw new Error(errBody.detail || `Upload error ${res.status}`);
  }

  return res.json();
}

// ─── Auth ─────────────────────────────────────────────────────────────────────
export const auth = {
  register: (data: { email: string; password: string; full_name: string }) =>
    apiFetch<any>("/auth/register", { method: "POST", body: JSON.stringify(data) }),

  login: async (data: { email: string; password: string }) => {
    const res = await apiFetch<{
      access_token: string;
      refresh_token: string;
      token_type: string;
      expires_in: number;
    }>("/auth/login", { method: "POST", body: JSON.stringify(data) });
    setTokens(res.access_token, res.refresh_token);
    return res;
  },

  me: () => apiFetch<any>("/auth/me"),

  updateMe: (data: { full_name: string }) =>
    apiFetch<any>("/auth/me", { method: "PUT", body: JSON.stringify(data) }),

  changePassword: (data: { current_password: string; new_password: string }) =>
    apiFetch<any>("/auth/change-password", { method: "POST", body: JSON.stringify(data) }),
};

// ─── Profile ──────────────────────────────────────────────────────────────────
export const profile = {
  get: () => apiFetch<any>("/profile/"),

  update: (data: any) =>
    apiFetch<any>("/profile/", { method: "PUT", body: JSON.stringify(data) }),

  importGithub: (githubUrl?: string, includeForks: boolean = false) =>
    apiFetch<any>("/profile/import-github", {
      method: "POST",
      body: JSON.stringify({
        github_url: githubUrl || undefined,
        include_forks: includeForks,
        sync_skills: true,
      }),
    }),
};

// ─── Jobs ─────────────────────────────────────────────────────────────────────
export const jobs = {
  search: (params: Record<string, any> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") qs.set(k, String(v));
    });
    return apiFetch<any>(`/jobs/?${qs.toString()}`);
  },

  list: async (search?: string) => {
    const res = await jobs.search(search ? { q: search } : {});
    return res.items || [];
  },

  get: (id: string) => apiFetch<any>(`/jobs/${id}`),

  match: (jobId: string) =>
    apiFetch<any>(`/jobs/${jobId}/match`, { method: "POST" }),

  save: (jobId: string, folder: string = "General") =>
    apiFetch<any>(`/jobs/${jobId}/save?folder=${encodeURIComponent(folder)}`, { method: "POST" }),

  updateSavedFolder: (jobId: string, folder: string) =>
    apiFetch<any>(`/jobs/${jobId}/save?folder=${encodeURIComponent(folder)}`, { method: "PATCH" }),

  unsave: (jobId: string) =>
    apiFetch<any>(`/jobs/${jobId}/save`, { method: "DELETE" }),

  savedList: () => apiFetch<any[]>("/jobs/saved/list"),

  coverLetter: (jobId: string, tone: string = "professional") =>
    apiFetch<any>(`/jobs/${jobId}/cover-letter`, {
      method: "POST",
      body: JSON.stringify({ job_id: jobId, tone }),
    }),
};

// ─── Applications ─────────────────────────────────────────────────────────────
export const applications = {
  list: (statusFilter?: string) => {
    const qs = statusFilter ? `?status_filter=${statusFilter}` : "";
    return apiFetch<any[]>(`/applications/${qs}`);
  },

  create: (data: {
    job_id: string;
    status?: string;
    application_url?: string;
    notes?: string;
  }) =>
    apiFetch<any>("/applications/", { method: "POST", body: JSON.stringify(data) }),

  get: (id: string) => apiFetch<any>(`/applications/${id}`),

  update: (id: string, data: any) =>
    apiFetch<any>(`/applications/${id}`, { method: "PATCH", body: JSON.stringify(data) }),

  delete: (id: string) =>
    apiFetch<any>(`/applications/${id}`, { method: "DELETE" }),

  stats: () => apiFetch<any>("/applications/stats"),

  activity: () => apiFetch<any[]>("/applications/activity"),
};

// ─── Recommendations ──────────────────────────────────────────────────────────
export const recommendations = {
  list: (limit: number = 10) => apiFetch<any[]>(`/recommendations/?limit=${limit}`),

  generate: () =>
    apiFetch<any>("/recommendations/generate", { method: "POST" }),

  dismiss: (id: string) =>
    apiFetch<any>(`/recommendations/${id}/dismiss`, { method: "POST" }),
};

// ─── Resumes ──────────────────────────────────────────────────────────────────
export const resumes = {
  list: () => apiFetch<any[]>("/resumes/"),

  upload: (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiUpload<any>("/resumes/upload", formData);
  },

  get: (id: string) => apiFetch<any>(`/resumes/${id}`),

  setPrimary: (id: string) =>
    apiFetch<any>(`/resumes/${id}/set-primary`, { method: "POST" }),

  download: async (id: string, filename: string) => {
    const token = getToken();
    const res = await fetch(`${API_BASE}/resumes/${id}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error("Download failed");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  delete: (id: string) =>
    apiFetch<any>(`/resumes/${id}`, { method: "DELETE" }),
};

// ─── Notifications ────────────────────────────────────────────────────────────
export const notifications = {
  list: () => apiFetch<any[]>("/notifications/"),
  unreadCount: () => apiFetch<{ count: number }>("/notifications/unread-count"),
  markRead: (id: string) =>
    apiFetch<any>(`/notifications/${id}/read`, { method: "POST" }),
  markAllRead: () =>
    apiFetch<any>("/notifications/read-all", { method: "POST" }),
};

// ─── Analytics ────────────────────────────────────────────────────────────────
export const analytics = {
  dashboard: () => apiFetch<any>("/analytics/dashboard"),
};

// ─── Multi-Source Job Discovery Demo (Public Academic Prototype) ──────────────
async function publicFetch<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE}${endpoint}`, options);
  if (!res.ok) {
    const errBody = await res.json().catch(() => ({}));
    let errMsg = `API error ${res.status}`;
    if (Array.isArray(errBody.detail)) {
      errMsg = errBody.detail.map((e: any) => e.msg).join(", ");
    } else if (errBody.detail) {
      errMsg = errBody.detail;
    }
    throw new Error(errMsg);
  }
  return res.json();
}

export interface DemoJobListing {
  id: string;
  main_job_id?: string | null;
  job_title: string;
  company_name: string;
  location: string;
  employment_type: string;
  experience_level: string;
  work_mode: string;
  job_role: string;
  required_skills: string[];
  job_description: string;
  source_name: string;
  original_application_url: string;
  posted_date: string;
}

export interface DemoFilterOptions {
  skills: string[];
  locations: string[];
  job_roles: string[];
  experience_levels: string[];
  employment_types: string[];
  work_modes: string[];
  source_names: string[];
}

export interface SkillGapRecommendation {
  skill: string;
  recommendation: string;
}

export interface DemoJobRecommendation {
  job: DemoJobListing;
  qualitative_match: string;
  match_percentage: number;
  matched_count: number;
  total_required: number;
  matched_skills: string[];
  missing_skills: string[];
  skill_gap_recommendations: SkillGapRecommendation[];
  match_summary: string;
}

export interface DemoJobsListResponse {
  disclaimer: string;
  future_scope: string;
  total: number;
  last_synced_at?: string | null;
  sources_summary?: Record<string, number>;
  filters: DemoFilterOptions;
  items: DemoJobListing[];
}

export interface LiveSyncResponse {
  fetched: number;
  inserted: number;
  updated: number;
  sources: Record<string, number>;
  synced_at: string;
}

export interface ResumeDiscoveryAnalysisResponse {
  disclaimer: string;
  future_scope: string;
  source_label: string;
  extracted_skills: string[];
  resume_preview: string;
  total_matched_jobs: number;
  top_priority_gaps: SkillGapRecommendation[];
  recommendations: DemoJobRecommendation[];
}

export interface DiscoveryFiltersInput {
  q?: string;
  skills?: string[];
  location?: string;
  job_role?: string;
  experience_level?: string;
  employment_type?: string;
  work_mode?: string;
  source_name?: string;
}

export const discovery = {
  listJobs: (filters: DiscoveryFiltersInput = {}) => {
    const qs = new URLSearchParams();
    if (filters.q) qs.set("q", filters.q);
    if (filters.skills && filters.skills.length > 0) {
      qs.set("skills", filters.skills.join(","));
    }
    if (filters.location) qs.set("location", filters.location);
    if (filters.job_role) qs.set("job_role", filters.job_role);
    if (filters.experience_level) qs.set("experience_level", filters.experience_level);
    if (filters.employment_type) qs.set("employment_type", filters.employment_type);
    if (filters.work_mode) qs.set("work_mode", filters.work_mode);
    if (filters.source_name) qs.set("source_name", filters.source_name);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return publicFetch<DemoJobsListResponse>(`/discovery/jobs${suffix}`);
  },

  analyzeText: (resumeText: string, filters: DiscoveryFiltersInput = {}) =>
    publicFetch<ResumeDiscoveryAnalysisResponse>("/discovery/analyze-text", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        resume_text: resumeText,
        q: filters.q || undefined,
        skills: filters.skills && filters.skills.length > 0 ? filters.skills : undefined,
        location: filters.location || undefined,
        job_role: filters.job_role || undefined,
        experience_level: filters.experience_level || undefined,
        employment_type: filters.employment_type || undefined,
        work_mode: filters.work_mode || undefined,
        source_name: filters.source_name || undefined,
      }),
    }),

  analyzeFile: (file: File, filters: DiscoveryFiltersInput = {}) => {
    const formData = new FormData();
    formData.append("file", file);
    if (filters.q) formData.append("q", filters.q);
    if (filters.skills && filters.skills.length > 0) {
      formData.append("skills", filters.skills.join(","));
    }
    if (filters.location) formData.append("location", filters.location);
    if (filters.job_role) formData.append("job_role", filters.job_role);
    if (filters.experience_level) formData.append("experience_level", filters.experience_level);
    if (filters.employment_type) formData.append("employment_type", filters.employment_type);
    if (filters.work_mode) formData.append("work_mode", filters.work_mode);
    if (filters.source_name) formData.append("source_name", filters.source_name);
    return publicFetch<ResumeDiscoveryAnalysisResponse>("/discovery/analyze-file", {
      method: "POST",
      body: formData,
    });
  },

  datasetDownloadUrl: (format: "json" | "csv") =>
    `${API_BASE}/discovery/dataset/${format}`,

  syncLive: () =>
    publicFetch<LiveSyncResponse>("/discovery/sync", { method: "POST" }),

  addJob: (data: {
    job_title: string;
    company_name: string;
    location: string;
    employment_type: string;
    experience_level: string;
    work_mode: string;
    job_role: string;
    required_skills: string[];
    job_description: string;
    source_name: string;
    original_application_url: string;
  }) =>
    publicFetch<DemoJobListing>("/discovery/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    }),
};

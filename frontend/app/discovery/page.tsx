"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import DashboardLayout from "@/app/dashboard/layout";
import {
  AlertCircle,
  Bookmark,
  Briefcase,
  Building2,
  Calendar,
  CheckCircle2,
  Database,
  Download,
  ExternalLink,
  FileText,
  Filter,
  Globe,
  Layers,
  Lightbulb,
  MapPin,
  Plus,
  RefreshCw,
  RotateCcw,
  Search,
  ShieldCheck,
  Sparkles,
  UploadCloud,
  UserCheck,
  X,
} from "lucide-react";
import {
  DemoFilterOptions,
  DemoJobListing,
  DemoJobRecommendation,
  DiscoveryFiltersInput,
  ResumeDiscoveryAnalysisResponse,
  applications as appsApi,
  discovery,
  isLoggedIn,
  jobs as jobsApi,
  profile as profileApi,
  resumes as resumesApi,
} from "@/app/lib/api";

const SOURCE_BADGE_STYLES: Record<string, string> = {
  Remotive: "bg-[var(--accent-pink)]/10 text-[var(--accent-pink)] border-[var(--accent-pink)]/25",
  Arbeitnow: "bg-[var(--accent-orange)]/10 text-[var(--accent-orange)] border-[var(--accent-orange)]/25",
  Jobicy: "bg-[var(--accent-coral)]/10 text-[var(--accent-coral)] border-[var(--accent-coral)]/25",
  "Company Career Page": "bg-emerald-500/10 text-emerald-400 border-emerald-500/25",
};

const MATCH_BADGE_STYLES: Record<string, string> = {
  "Excellent Match": "bg-emerald-500/10 text-emerald-400 border-emerald-500/25",
  "Strong Match": "bg-[var(--accent-pink)]/12 text-[var(--accent-pink)] border-[var(--accent-pink)]/25",
  "Good Match": "bg-[var(--accent-orange)]/12 text-[var(--accent-orange)] border-[var(--accent-orange)]/25",
  "Moderate Match": "bg-amber-500/10 text-amber-400 border-amber-500/25",
  "Developing Match": "bg-white/5 text-[var(--text-secondary)] border-[var(--border-light)]",
};

export default function MultiSourceJobDiscoveryPage() {
  // ── Live Dataset & Filter State ────────────────────────────────────────────
  const [jobs, setJobs] = useState<DemoJobListing[]>([]);
  const [filterOptions, setFilterOptions] = useState<DemoFilterOptions>({
    skills: [],
    locations: [],
    job_roles: [],
    experience_levels: [],
    employment_types: [],
    work_modes: [],
    source_names: [],
  });
  const [sourcesSummary, setSourcesSummary] = useState<Record<string, number>>({});
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);
  const [loadingJobs, setLoadingJobs] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [statusBanner, setStatusBanner] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState("");
  const [selectedSkills, setSelectedSkills] = useState<string[]>([]);
  const [skillFilterQuery, setSkillFilterQuery] = useState("");
  const [showAllSkillsFilter, setShowAllSkillsFilter] = useState(false);
  const [location, setLocation] = useState("");
  const [jobRole, setJobRole] = useState("");
  const [experienceLevel, setExperienceLevel] = useState("");
  const [employmentType, setEmploymentType] = useState("");
  const [workMode, setWorkMode] = useState("");
  const [sourceName, setSourceName] = useState("");

  // ── Saved / User State ─────────────────────────────────────────────────────
  const [loggedIn, setLoggedIn] = useState(false);
  const [savedMainIds, setSavedMainIds] = useState<Set<string>>(new Set());

  // ── Resume Input & Matching State ──────────────────────────────────────────
  const [inputMode, setInputMode] = useState<"paste" | "upload">("paste");
  const [resumeText, setResumeText] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysis, setAnalysis] =
    useState<ResumeDiscoveryAnalysisResponse | null>(null);
  const [analysisMode, setAnalysisMode] = useState<"none" | "text" | "file">(
    "none"
  );

  // ── Add Career Listing Modal ───────────────────────────────────────────────
  const [showAddModal, setShowAddModal] = useState(false);
  const [addingJob, setAddingJob] = useState(false);
  const [newJobForm, setNewJobForm] = useState({
    job_title: "",
    company_name: "",
    location: "",
    employment_type: "Full-time",
    experience_level: "Entry-level",
    work_mode: "Remote",
    job_role: "Software Engineering",
    required_skills: "",
    job_description: "",
    source_name: "Company Career Page",
    original_application_url: "",
  });

  const currentFilters: DiscoveryFiltersInput = useMemo(
    () => ({
      q: searchQuery.trim() || undefined,
      skills: selectedSkills.length > 0 ? selectedSkills : undefined,
      location: location || undefined,
      job_role: jobRole || undefined,
      experience_level: experienceLevel || undefined,
      employment_type: employmentType || undefined,
      work_mode: workMode || undefined,
      source_name: sourceName || undefined,
    }),
    [
      searchQuery,
      selectedSkills,
      location,
      jobRole,
      experienceLevel,
      employmentType,
      workMode,
      sourceName,
    ]
  );

  const hasActiveFilters = Boolean(
    searchQuery.trim() ||
      selectedSkills.length > 0 ||
      location ||
      jobRole ||
      experienceLevel ||
      employmentType ||
      workMode ||
      sourceName
  );

  useEffect(() => {
    const authed = isLoggedIn();
    setLoggedIn(authed);
    if (authed) {
      jobsApi
        .savedList()
        .then((saved) => {
          setSavedMainIds(new Set((saved || []).map((s: any) => s.id)));
        })
        .catch(() => {});
    }
  }, []);

  const refreshResults = useCallback(
    async (filtersToApply: DiscoveryFiltersInput) => {
      setErrorMsg(null);
      if (analysisMode === "text" && resumeText.trim().length >= 10) {
        setAnalyzing(true);
        try {
          const res = await discovery.analyzeText(resumeText, filtersToApply);
          setAnalysis(res);
        } catch (err: any) {
          setErrorMsg(err.message || "Failed to update recommendations.");
        } finally {
          setAnalyzing(false);
        }
        return;
      }

      if (analysisMode === "file" && selectedFile) {
        setAnalyzing(true);
        try {
          const res = await discovery.analyzeFile(selectedFile, filtersToApply);
          setAnalysis(res);
        } catch (err: any) {
          setErrorMsg(err.message || "Failed to update recommendations.");
        } finally {
          setAnalyzing(false);
        }
        return;
      }

      setLoadingJobs(true);
      try {
        const res = await discovery.listJobs(filtersToApply);
        setJobs(res.items);
        setSourcesSummary(res.sources_summary || {});
        setLastSyncedAt(res.last_synced_at || null);
        if (res.filters) {
          setFilterOptions(res.filters);
        }
      } catch (err: any) {
        setErrorMsg(err.message || "Failed to load live job listings.");
      } finally {
        setLoadingJobs(false);
      }
    },
    [analysisMode, resumeText, selectedFile]
  );

  useEffect(() => {
    refreshResults(currentFilters);
  }, [currentFilters, refreshResults]);

  const handleSyncLiveJobs = async () => {
    setSyncing(true);
    setErrorMsg(null);
    setStatusBanner(null);
    try {
      const res = await discovery.syncLive();
      setStatusBanner(
        `Synced ${res.fetched} live jobs (${res.inserted} new, ${res.updated} updated) from ${Object.keys(res.sources).join(", ")}.`
      );
      await refreshResults(currentFilters);
    } catch (err: any) {
      setErrorMsg(err.message || "Live job sync failed.");
    } finally {
      setSyncing(false);
    }
  };

  const handleAnalyzeSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);

    if (inputMode === "paste") {
      if (resumeText.trim().length < 10) {
        setErrorMsg("Please paste your resume text or skill summary (10+ characters).");
        return;
      }
      setAnalyzing(true);
      try {
        const res = await discovery.analyzeText(resumeText, currentFilters);
        setAnalysis(res);
        setAnalysisMode("text");
      } catch (err: any) {
        setErrorMsg(err.message || "Failed to analyze pasted resume text.");
      } finally {
        setAnalyzing(false);
      }
    } else {
      if (!selectedFile) {
        setErrorMsg("Please select a .pdf, .docx, or .txt resume file to upload.");
        return;
      }
      setAnalyzing(true);
      try {
        const res = await discovery.analyzeFile(selectedFile, currentFilters);
        setAnalysis(res);
        setAnalysisMode("file");
      } catch (err: any) {
        setErrorMsg(err.message || "Failed to parse uploaded resume file.");
      } finally {
        setAnalyzing(false);
      }
    }
  };

  const handleMatchWithSavedProfile = async () => {
    setErrorMsg(null);
    setAnalyzing(true);
    try {
      const [prof, resumeList] = await Promise.all([
        profileApi.get().catch(() => null),
        resumesApi.list().catch(() => []),
      ]);
      const primaryResume =
        (resumeList || []).find((r: any) => r.is_primary) || resumeList?.[0];

      const parts: string[] = [];
      if (primaryResume?.raw_text) parts.push(primaryResume.raw_text);
      if (prof?.skills?.length) parts.push(`Skills: ${prof.skills.join(", ")}`);
      if (prof?.headline) parts.push(prof.headline);
      if (prof?.bio) parts.push(prof.bio);

      const combined = parts.join("\n\n").trim();
      if (combined.length < 10) {
        setErrorMsg(
          "Your saved profile/resume has no skills yet. Add skills in Profile or upload/paste a resume here."
        );
        setAnalyzing(false);
        return;
      }

      setInputMode("paste");
      setResumeText(combined);
      const res = await discovery.analyzeText(combined, currentFilters);
      setAnalysis(res);
      setAnalysisMode("text");
      setStatusBanner("Matched against your saved JobPilot profile & primary resume.");
    } catch (err: any) {
      setErrorMsg(err.message || "Could not load saved profile/resume.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleAddJobSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAddingJob(true);
    setErrorMsg(null);
    try {
      const skillsList = newJobForm.required_skills
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      await discovery.addJob({
        ...newJobForm,
        required_skills: skillsList,
      });
      setShowAddModal(false);
      setNewJobForm({
        job_title: "",
        company_name: "",
        location: "",
        employment_type: "Full-time",
        experience_level: "Entry-level",
        work_mode: "Remote",
        job_role: "Software Engineering",
        required_skills: "",
        job_description: "",
        source_name: "Company Career Page",
        original_application_url: "",
      });
      setStatusBanner("Added new job listing to JobPilot database.");
      await refreshResults(currentFilters);
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to add listing.");
    } finally {
      setAddingJob(false);
    }
  };

  const handleToggleSave = async (mainJobId: string) => {
    if (!loggedIn) return;
    const isSaved = savedMainIds.has(mainJobId);
    try {
      if (isSaved) {
        await jobsApi.unsave(mainJobId);
        setSavedMainIds((prev) => {
          const next = new Set(prev);
          next.delete(mainJobId);
          return next;
        });
      } else {
        await jobsApi.save(mainJobId);
        setSavedMainIds((prev) => new Set(prev).add(mainJobId));
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleTrackApply = (job: DemoJobListing) => {
    if (!loggedIn || !job.main_job_id) return;
    appsApi
      .create({
        job_id: job.main_job_id,
        status: "applied",
        application_url: job.original_application_url,
      })
      .then(() => {
        setStatusBanner(`Opened ${job.company_name} listing & tracked in Applications.`);
      })
      .catch(() => {});
  };

  const handleResetAnalysis = () => {
    setAnalysis(null);
    setAnalysisMode("none");
    setResumeText("");
    setSelectedFile(null);
    setErrorMsg(null);
  };

  const handleClearFilters = () => {
    setSearchQuery("");
    setSelectedSkills([]);
    setSkillFilterQuery("");
    setLocation("");
    setJobRole("");
    setExperienceLevel("");
    setEmploymentType("");
    setWorkMode("");
    setSourceName("");
  };

  const toggleSkillFilter = (skill: string) => {
    setSelectedSkills((prev) =>
      prev.includes(skill) ? prev.filter((s) => s !== skill) : [...prev, skill]
    );
  };

  const visibleSkillChips = useMemo(() => {
    const query = skillFilterQuery.trim().toLowerCase();
    const list = query
      ? filterOptions.skills.filter((s) => s.toLowerCase().includes(query))
      : filterOptions.skills;
    return showAllSkillsFilter || query ? list : list.slice(0, 14);
  }, [filterOptions.skills, skillFilterQuery, showAllSkillsFilter]);

  const displayedRecommendations: DemoJobRecommendation[] | null = analysis
    ? analysis.recommendations
    : null;

  return (
    <DashboardLayout>
      {/* Add Career Listing Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="jp-card max-w-lg w-full p-6 space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
              <h3 className="text-lg font-bold text-white">
                Add Authorized Career Listing
              </h3>
              <button
                onClick={() => setShowAddModal(false)}
                className="text-[var(--text-secondary)] hover:text-white cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleAddJobSubmit} className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <input
                  type="text"
                  required
                  placeholder="Job title *"
                  value={newJobForm.job_title}
                  onChange={(e) =>
                    setNewJobForm({ ...newJobForm, job_title: e.target.value })
                  }
                  className="jp-input py-2.5 text-sm"
                />
                <input
                  type="text"
                  required
                  placeholder="Company name *"
                  value={newJobForm.company_name}
                  onChange={(e) =>
                    setNewJobForm({ ...newJobForm, company_name: e.target.value })
                  }
                  className="jp-input py-2.5 text-sm"
                />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <input
                  type="text"
                  required
                  placeholder="Location *"
                  value={newJobForm.location}
                  onChange={(e) =>
                    setNewJobForm({ ...newJobForm, location: e.target.value })
                  }
                  className="jp-input py-2.5 text-sm"
                />
                <input
                  type="text"
                  placeholder="Role (e.g. Backend Developer)"
                  value={newJobForm.job_role}
                  onChange={(e) =>
                    setNewJobForm({ ...newJobForm, job_role: e.target.value })
                  }
                  className="jp-input py-2.5 text-sm"
                />
              </div>
              <div className="grid grid-cols-3 gap-2">
                <select
                  value={newJobForm.work_mode}
                  onChange={(e) =>
                    setNewJobForm({ ...newJobForm, work_mode: e.target.value })
                  }
                  className="jp-input py-2.5 px-2.5 text-sm"
                >
                  <option value="Remote">Remote</option>
                  <option value="Hybrid">Hybrid</option>
                  <option value="On-site">On-site</option>
                </select>
                <select
                  value={newJobForm.employment_type}
                  onChange={(e) =>
                    setNewJobForm({ ...newJobForm, employment_type: e.target.value })
                  }
                  className="jp-input py-2.5 px-2.5 text-sm"
                >
                  <option value="Full-time">Full-time</option>
                  <option value="Internship">Internship</option>
                  <option value="Contract">Contract</option>
                  <option value="Part-time">Part-time</option>
                </select>
                <select
                  value={newJobForm.experience_level}
                  onChange={(e) =>
                    setNewJobForm({ ...newJobForm, experience_level: e.target.value })
                  }
                  className="jp-input py-2.5 px-2.5 text-sm"
                >
                  <option value="Internship">Internship</option>
                  <option value="Entry-level">Entry-level</option>
                  <option value="Mid-level">Mid-level</option>
                  <option value="Senior">Senior</option>
                </select>
              </div>
              <input
                type="url"
                required
                placeholder="Original application URL (https://...) *"
                value={newJobForm.original_application_url}
                onChange={(e) =>
                  setNewJobForm({
                    ...newJobForm,
                    original_application_url: e.target.value,
                  })
                }
                className="jp-input py-2.5 text-sm"
              />
              <input
                type="text"
                placeholder="Required skills (comma-separated, e.g. Python, FastAPI, SQL)"
                value={newJobForm.required_skills}
                onChange={(e) =>
                  setNewJobForm({ ...newJobForm, required_skills: e.target.value })
                }
                className="jp-input py-2.5 text-sm"
              />
              <textarea
                rows={3}
                required
                placeholder="Job description *"
                value={newJobForm.job_description}
                onChange={(e) =>
                  setNewJobForm({ ...newJobForm, job_description: e.target.value })
                }
                className="jp-input py-2.5 text-sm"
              />
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="jp-btn-secondary px-4 py-2 text-sm"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={addingJob}
                  className="jp-btn-primary px-5 py-2 text-sm"
                >
                  {addingJob ? "Saving..." : "Save to Database"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <div className="space-y-8 animate-fade-in pb-10">
        {/* ── Header ──────────────────────────────────────────────────── */}
        <section className="space-y-4">
          <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 mb-2">
                <span className="jp-badge-accent">Live Feed</span>
                <span className="text-xs text-[var(--text-secondary)]">
                  Multi-Source Aggregator
                </span>
              </div>
              <h1 className="text-3xl lg:text-5xl font-extrabold text-white tracking-tight">
                Multi-Source <span className="gradient-text">Job Discovery</span>
              </h1>
              <p className="mt-2 text-sm sm:text-base text-[var(--text-secondary)] max-w-3xl">
                Live roles synced from permitted public job APIs (Remotive, Arbeitnow, Jobicy)
                and authorized employer feeds. Match your resume and uncover skill gaps.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5 shrink-0">
              <button
                type="button"
                onClick={handleSyncLiveJobs}
                disabled={syncing}
                className="jp-btn-primary px-4 py-2.5 text-sm"
              >
                <RefreshCw className={`w-4 h-4 ${syncing ? "animate-spin" : ""}`} />
                {syncing ? "Syncing..." : "Sync Live Jobs"}
              </button>
              <button
                type="button"
                onClick={() => setShowAddModal(true)}
                className="jp-btn-secondary px-4 py-2.5 text-sm"
              >
                <Plus className="w-4 h-4 text-[var(--accent-pink)]" />
                Add Listing
              </button>
              <a
                href={discovery.datasetDownloadUrl("csv")}
                className="jp-btn-secondary px-3.5 py-2.5 text-sm"
              >
                <Download className="w-4 h-4" />
                CSV
              </a>
            </div>
          </div>

          {/* Sources Breakdown & Compliance Bar */}
          <div className="jp-card p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 text-xs sm:text-sm text-[var(--text-secondary)]">
              <ShieldCheck className="w-4 h-4 text-[var(--accent-pink)] shrink-0" />
              <span>
                Aggregates permitted public APIs &amp; authorized career links — never scrapes restricted platforms.
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {Object.entries(sourcesSummary).map(([src, count]) => (
                <span
                  key={src}
                  className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-semibold border ${
                    SOURCE_BADGE_STYLES[src] ||
                    "bg-white/5 text-[var(--text-secondary)] border-[var(--border)]"
                  }`}
                >
                  <Layers className="w-3 h-3" />
                  {src}: {count}
                </span>
              ))}
              {lastSyncedAt && (
                <span className="text-[11px] text-[var(--text-muted)] ml-1">
                  Synced {new Date(lastSyncedAt).toLocaleTimeString()}
                </span>
              )}
            </div>
          </div>

          {statusBanner && (
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300 flex items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>{statusBanner}</span>
              </div>
              <button
                onClick={() => setStatusBanner(null)}
                className="text-emerald-300 hover:text-white cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          )}
        </section>

        {/* ── Resume Upload / Paste & Skill Extraction Workspace ─────────── */}
        <section className="jp-card p-6">
          <div className="flex flex-col lg:flex-row gap-6">
            <form onSubmit={handleAnalyzeSubmit} className="flex-1 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-lg font-bold text-white flex items-center gap-2">
                    <Sparkles className="w-5 h-5 text-[var(--accent-pink)]" />
                    Resume Skill Extraction &amp; Matching
                  </h2>
                  <p className="text-xs sm:text-sm text-[var(--text-secondary)] mt-0.5">
                    Upload a resume (.pdf, .docx, .txt), paste text, or use your saved JobPilot profile.
                  </p>
                </div>

                <div className="inline-flex rounded-lg border border-[var(--border)] bg-[var(--bg-body)] p-1">
                  <button
                    type="button"
                    onClick={() => setInputMode("paste")}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition-colors cursor-pointer ${
                      inputMode === "paste"
                        ? "bg-gradient-to-r from-[var(--accent-pink)] to-[var(--accent-orange)] text-white"
                        : "text-[var(--text-secondary)] hover:text-white"
                    }`}
                  >
                    <FileText className="w-3.5 h-3.5" />
                    Paste Resume Text
                  </button>
                  <button
                    type="button"
                    onClick={() => setInputMode("upload")}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition-colors cursor-pointer ${
                      inputMode === "upload"
                        ? "bg-gradient-to-r from-[var(--accent-pink)] to-[var(--accent-orange)] text-white"
                        : "text-[var(--text-secondary)] hover:text-white"
                    }`}
                  >
                    <UploadCloud className="w-3.5 h-3.5" />
                    Upload Resume
                  </button>
                </div>
              </div>

              {inputMode === "paste" ? (
                <textarea
                  rows={5}
                  value={resumeText}
                  onChange={(e) => setResumeText(e.target.value)}
                  placeholder="Paste your resume text or skills here (e.g., Python, TypeScript, React, FastAPI, PostgreSQL, Docker, AWS)..."
                  className="jp-input"
                />
              ) : (
                <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-[var(--border-light)] hover:border-[var(--accent-pink)] bg-[var(--bg-input)] px-6 py-8 text-center cursor-pointer transition-colors">
                  <UploadCloud className="w-8 h-8 text-[var(--accent-pink)] mb-2" />
                  <span className="text-sm font-semibold text-white">
                    {selectedFile ? selectedFile.name : "Choose a PDF, DOCX, or TXT resume"}
                  </span>
                  <span className="text-xs text-[var(--text-secondary)] mt-1">
                    {selectedFile
                      ? `${Math.max(1, Math.round(selectedFile.size / 1024))} KB ready for extraction`
                      : "Parsed directly on JobPilot backend (max 10 MB)"}
                  </span>
                  <input
                    type="file"
                    accept=".pdf,.docx,.txt"
                    className="hidden"
                    onChange={(e) => {
                      const f = e.target.files?.[0] || null;
                      setSelectedFile(f);
                      setErrorMsg(null);
                    }}
                  />
                </label>
              )}

              {errorMsg && (
                <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-3.5 py-2.5 text-xs sm:text-sm text-red-400 flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{errorMsg}</span>
                </div>
              )}

              <div className="flex flex-wrap items-center gap-3">
                <button
                  type="submit"
                  disabled={analyzing}
                  className="jp-btn-primary px-5 py-2.5 text-sm"
                >
                  <Sparkles className="w-4 h-4" />
                  {analyzing ? "Extracting & Matching..." : "Extract Skills & Match Jobs"}
                </button>

                {loggedIn && (
                  <button
                    type="button"
                    onClick={handleMatchWithSavedProfile}
                    disabled={analyzing}
                    className="jp-btn-secondary px-4 py-2.5 text-sm"
                  >
                    <UserCheck className="w-4 h-4 text-[var(--accent-pink)]" />
                    Use My Saved Profile / Resume
                  </button>
                )}

                {analysis && (
                  <button
                    type="button"
                    onClick={handleResetAnalysis}
                    className="jp-btn-ghost text-sm"
                  >
                    <RotateCcw className="w-4 h-4" />
                    Clear Resume
                  </button>
                )}
              </div>
            </form>

            {/* Right: Extracted Skills & Priority Gaps */}
            <div className="lg:w-[370px] shrink-0 rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] p-5 flex flex-col justify-between space-y-4">
              {analysis ? (
                <>
                  <div className="space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="text-sm font-bold text-white">
                        Extracted Resume Skills
                      </h3>
                      <span className="jp-badge-accent">
                        {analysis.extracted_skills.length} detected
                      </span>
                    </div>
                    <p className="text-xs text-[var(--text-secondary)]">
                      Source: <span className="text-white font-medium">{analysis.source_label}</span>
                    </p>

                    {analysis.extracted_skills.length > 0 ? (
                      <div className="flex flex-wrap gap-1.5">
                        {analysis.extracted_skills.map((skill) => (
                          <span key={skill} className="jp-badge-accent gap-1">
                            <CheckCircle2 className="w-3 h-3" />
                            {skill}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-amber-300 bg-amber-500/10 border border-amber-500/20 rounded-lg p-2.5">
                        No canonical technical skills detected. Include tools or languages like Python, SQL, React, or Docker.
                      </p>
                    )}
                  </div>

                  {analysis.top_priority_gaps.length > 0 && (
                    <div className="pt-3 border-t border-[var(--border)] space-y-2">
                      <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)] flex items-center gap-1.5">
                        <Lightbulb className="w-3.5 h-3.5 text-[var(--accent-orange)]" />
                        Top Priority Skill Gaps
                      </h4>
                      <ul className="space-y-2">
                        {analysis.top_priority_gaps.slice(0, 3).map((gap) => (
                          <li
                            key={gap.skill}
                            className="text-xs text-[var(--text-secondary)] bg-[var(--bg-card)] border border-[var(--border)] rounded-lg p-2.5"
                          >
                            <span className="font-semibold text-white">{gap.skill}: </span>
                            {gap.recommendation}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              ) : (
                <div className="h-full flex flex-col items-center justify-center text-center py-6 space-y-3">
                  <div className="w-12 h-12 rounded-xl bg-[var(--accent-pink)]/10 border border-[var(--accent-pink)]/20 flex items-center justify-center">
                    <FileText className="w-6 h-6 text-[var(--accent-pink)]" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-white">
                      Skill Comparison Ready
                    </h3>
                    <p className="text-xs text-[var(--text-secondary)] mt-1 max-w-xs">
                      Upload or paste your resume, or load your saved JobPilot profile, to rank live
                      listings by compatibility and skill gaps.
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>
        </section>

        {/* ── Filters & Results ───────────────────────────────────────────── */}
        <section className="space-y-5">
          <div className="jp-card p-6 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <Filter className="w-4 h-4 text-[var(--accent-pink)]" />
                <h2 className="text-base font-bold text-white">
                  Filter Live Multi-Source Jobs
                </h2>
              </div>
              {hasActiveFilters && (
                <button
                  type="button"
                  onClick={handleClearFilters}
                  className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--accent-pink)] hover:underline cursor-pointer self-start sm:self-auto"
                >
                  <X className="w-3.5 h-3.5" />
                  Clear all filters
                </button>
              )}
            </div>

            <div className="relative">
              <Search className="w-4 h-4 text-[var(--text-muted)] absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search by job title, company, skill, or description..."
                className="jp-input pl-10"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-3">
              {[
                {
                  label: "Location",
                  val: location,
                  set: setLocation,
                  all: "All locations",
                  opts: filterOptions.locations,
                },
                {
                  label: "Job Role",
                  val: jobRole,
                  set: setJobRole,
                  all: "All roles",
                  opts: filterOptions.job_roles,
                },
                {
                  label: "Experience Level",
                  val: experienceLevel,
                  set: setExperienceLevel,
                  all: "All levels",
                  opts: filterOptions.experience_levels,
                },
                {
                  label: "Job Type",
                  val: employmentType,
                  set: setEmploymentType,
                  all: "All job types",
                  opts: filterOptions.employment_types,
                },
                {
                  label: "Work Mode",
                  val: workMode,
                  set: setWorkMode,
                  all: "All work modes",
                  opts: filterOptions.work_modes,
                },
                {
                  label: "Source",
                  val: sourceName,
                  set: setSourceName,
                  all: "All sources",
                  opts: filterOptions.source_names,
                },
              ].map((f) => (
                <div key={f.label}>
                  <label className="block text-[11px] font-semibold uppercase tracking-wide text-[var(--text-secondary)] mb-1.5">
                    {f.label}
                  </label>
                  <select
                    value={f.val}
                    onChange={(e) => f.set(e.target.value)}
                    className="jp-input py-2.5 px-3 text-sm cursor-pointer"
                  >
                    <option value="">{f.all}</option>
                    {f.opts.map((o) => (
                      <option key={o} value={o}>
                        {o}
                      </option>
                    ))}
                  </select>
                </div>
              ))}
            </div>

            {/* Skills Multi-Select Filter */}
            <div className="pt-3 border-t border-[var(--border)] space-y-2.5">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <span className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                  Filter by Required Skills
                  {selectedSkills.length > 0 && ` (${selectedSkills.length} selected)`}
                </span>
                <input
                  type="text"
                  value={skillFilterQuery}
                  onChange={(e) => setSkillFilterQuery(e.target.value)}
                  placeholder="Find skill chip..."
                  className="jp-input py-1.5 px-3 text-xs w-full sm:w-52"
                />
              </div>
              <div className="flex flex-wrap gap-1.5">
                {visibleSkillChips.map((skill) => {
                  const active = selectedSkills.includes(skill);
                  return (
                    <button
                      key={skill}
                      type="button"
                      onClick={() => toggleSkillFilter(skill)}
                      className={`px-2.5 py-1 rounded-md text-xs font-medium border transition-colors cursor-pointer ${
                        active
                          ? "bg-gradient-to-r from-[var(--accent-pink)] to-[var(--accent-orange)] text-white border-transparent"
                          : "bg-[var(--bg-elevated)] text-[var(--text-secondary)] border-[var(--border)] hover:text-white hover:border-[var(--border-light)]"
                      }`}
                    >
                      {skill}
                    </button>
                  );
                })}
                {filterOptions.skills.length > 14 && !skillFilterQuery.trim() && (
                  <button
                    type="button"
                    onClick={() => setShowAllSkillsFilter((v) => !v)}
                    className="px-2.5 py-1 rounded-md text-xs font-semibold text-[var(--accent-pink)] hover:bg-[var(--accent-pink)]/10 transition-colors cursor-pointer"
                  >
                    {showAllSkillsFilter
                      ? "Show fewer"
                      : `+${filterOptions.skills.length - 14} more skills`}
                  </button>
                )}
              </div>
            </div>
          </div>

          <div className="text-sm text-[var(--text-secondary)]">
            {analysis ? (
              <>
                Showing{" "}
                <span className="font-bold text-white text-base">
                  {displayedRecommendations?.length || 0}
                </span>{" "}
                live job recommendations ranked by resume skill fit
              </>
            ) : (
              <>
                Showing{" "}
                <span className="font-bold text-white text-base">{jobs.length}</span>{" "}
                live listings in database
              </>
            )}
          </div>

          {loadingJobs || analyzing ? (
            <div className="space-y-4">
              {[1, 2, 3].map((i) => (
                <div key={i} className="jp-skeleton h-40 w-full" />
              ))}
            </div>
          ) : displayedRecommendations ? (
            displayedRecommendations.length === 0 ? (
              <EmptyState onClear={handleClearFilters} />
            ) : (
              <div className="space-y-4">
                {displayedRecommendations.map((rec) => (
                  <JobDiscoveryCard
                    key={rec.job.id}
                    job={rec.job}
                    recommendation={rec}
                    loggedIn={loggedIn}
                    isSaved={Boolean(rec.job.main_job_id && savedMainIds.has(rec.job.main_job_id))}
                    onToggleSave={handleToggleSave}
                    onTrackApply={handleTrackApply}
                  />
                ))}
              </div>
            )
          ) : jobs.length === 0 ? (
            <EmptyState onClear={handleClearFilters} />
          ) : (
            <div className="space-y-4">
              {jobs.map((job) => (
                <JobDiscoveryCard
                  key={job.id}
                  job={job}
                  loggedIn={loggedIn}
                  isSaved={Boolean(job.main_job_id && savedMainIds.has(job.main_job_id))}
                  onToggleSave={handleToggleSave}
                  onTrackApply={handleTrackApply}
                />
              ))}
            </div>
          )}
        </section>

        {/* ── Footer ──────────────────────────────────────────────────────── */}
        <footer className="jp-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[var(--accent-pink)] to-[var(--accent-orange)] text-white flex items-center justify-center shrink-0">
              <Database className="w-4 h-4" />
            </div>
            <div>
              <p className="text-sm font-bold text-white">
                JobPilot AI · Live Multi-Source Job Discovery
              </p>
              <p className="text-xs text-[var(--text-secondary)] mt-0.5">
                Powered by Remotive, Arbeitnow, Jobicy public APIs and authorized career listings stored in SQLite.
              </p>
            </div>
          </div>
        </footer>
      </div>
    </DashboardLayout>
  );
}

function EmptyState({ onClear }: { onClear: () => void }) {
  return (
    <div className="jp-card p-10 text-center space-y-3">
      <p className="text-base font-semibold text-white">
        No live listings match the selected filters.
      </p>
      <p className="text-sm text-[var(--text-secondary)]">
        Try clearing a skill chip or broadening your location, role, or work mode filter.
      </p>
      <button
        type="button"
        onClick={onClear}
        className="jp-btn-primary px-5 py-2.5 text-sm"
      >
        Reset Filters
      </button>
    </div>
  );
}

function JobDiscoveryCard({
  job,
  recommendation,
  loggedIn,
  isSaved,
  onToggleSave,
  onTrackApply,
}: {
  job: DemoJobListing;
  recommendation?: DemoJobRecommendation;
  loggedIn: boolean;
  isSaved: boolean;
  onToggleSave: (mainJobId: string) => void;
  onTrackApply: (job: DemoJobListing) => void;
}) {
  const [expanded, setExpanded] = useState(false);

  const initials = job.company_name
    .split(/\s+/)
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() || "")
    .join("");

  const sourceStyle =
    SOURCE_BADGE_STYLES[job.source_name] ||
    "bg-white/5 text-[var(--text-secondary)] border-[var(--border)]";

  return (
    <article className="jp-card jp-card-hover p-6 space-y-4">
      <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-5">
        <div className="flex items-start gap-4 flex-1 min-w-0">
          <div className="w-14 h-14 rounded-2xl bg-[var(--bg-elevated)] border border-[var(--border-light)] text-white font-bold text-base hidden sm:flex items-center justify-center shrink-0">
            {initials || "JP"}
          </div>

          <div className="flex-1 min-w-0 space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-lg font-bold text-white">{job.job_title}</h3>
              <span
                className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${sourceStyle}`}
              >
                <Layers className="w-3 h-3" />
                {job.source_name}
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs sm:text-sm text-[var(--text-secondary)]">
              <span className="inline-flex items-center gap-1.5 font-medium text-white">
                <Building2 className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                {job.company_name}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                {job.location}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Globe className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                {job.work_mode}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Briefcase className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                {job.employment_type} &middot; {job.experience_level}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Calendar className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                {job.posted_date}
              </span>
            </div>

            <div className="pt-1">
              <p
                className={`text-sm text-[var(--text-secondary)] leading-relaxed ${
                  expanded ? "" : "line-clamp-3"
                }`}
              >
                {job.job_description}
              </p>
              {job.job_description.length > 220 && (
                <button
                  type="button"
                  onClick={() => setExpanded((v) => !v)}
                  className="text-xs font-semibold text-[var(--accent-pink)] hover:underline mt-1 cursor-pointer"
                >
                  {expanded ? "Show less" : "Read more"}
                </button>
              )}
            </div>
          </div>
        </div>

        <div className="flex flex-row lg:flex-col items-center lg:items-end justify-between gap-4 pt-3 lg:pt-0 border-t lg:border-t-0 lg:border-l border-[var(--border)] lg:pl-6 shrink-0">
          {recommendation ? (
            <div className="flex items-center gap-3">
              <div className="relative w-14 h-14 flex items-center justify-center">
                <svg className="w-full h-full -rotate-90" viewBox="0 0 36 36">
                  <circle
                    cx="18"
                    cy="18"
                    r="16"
                    fill="none"
                    strokeWidth="3.5"
                    className="progress-ring-bg"
                  />
                  <circle
                    cx="18"
                    cy="18"
                    r="16"
                    fill="none"
                    strokeWidth="3.5"
                    className="progress-ring-fill"
                    strokeDasharray="100 100"
                    strokeDashoffset={100 - recommendation.match_percentage}
                    strokeLinecap="round"
                  />
                </svg>
                <span className="absolute text-xs font-bold text-white">
                  {recommendation.match_percentage}%
                </span>
              </div>
              <div className="text-left lg:text-right">
                <span
                  className={`inline-block px-2.5 py-0.5 rounded-full text-xs font-bold border ${
                    MATCH_BADGE_STYLES[recommendation.qualitative_match] ||
                    "bg-white/5 text-[var(--text-secondary)] border-[var(--border)]"
                  }`}
                >
                  {recommendation.qualitative_match}
                </span>
                <p className="text-xs text-[var(--text-secondary)] mt-1">
                  {recommendation.matched_count} of {recommendation.total_required}{" "}
                  skills matched
                </p>
              </div>
            </div>
          ) : (
            <div className="text-xs text-[var(--text-secondary)] lg:text-right">
              <span className="font-semibold text-white block">{job.job_role}</span>
              <span>{job.required_skills.length} extracted skills</span>
            </div>
          )}

          <div className="flex items-center gap-2">
            {loggedIn && job.main_job_id && (
              <button
                type="button"
                onClick={() => onToggleSave(job.main_job_id!)}
                title={isSaved ? "Remove from saved jobs" : "Save job"}
                className={`w-10 h-10 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border)] flex items-center justify-center transition-colors cursor-pointer ${
                  isSaved
                    ? "text-[var(--accent-pink)]"
                    : "text-[var(--text-secondary)] hover:text-white"
                }`}
              >
                <Bookmark className={`w-4 h-4 ${isSaved ? "fill-current" : ""}`} />
              </button>
            )}

            <a
              href={job.original_application_url}
              target="_blank"
              rel="noopener noreferrer"
              onClick={() => onTrackApply(job)}
              className="jp-btn-primary py-2.5 px-5 text-sm whitespace-nowrap"
            >
              Apply Now
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
          </div>
        </div>
      </div>

      {recommendation ? (
        <div className="rounded-xl bg-[var(--bg-elevated)] border border-[var(--border)] p-4 space-y-3">
          <p className="text-xs sm:text-sm font-medium text-white">
            {recommendation.match_summary}
          </p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400 block mb-1.5">
                Matched Skills ({recommendation.matched_skills.length})
              </span>
              {recommendation.matched_skills.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {recommendation.matched_skills.map((skill) => (
                    <span
                      key={skill}
                      className="jp-badge bg-emerald-500/10 text-emerald-400 border-emerald-500/20 gap-1"
                    >
                      <CheckCircle2 className="w-3 h-3" />
                      {skill}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-xs text-[var(--text-secondary)]">
                  No direct skill matches yet
                </span>
              )}
            </div>

            <div>
              <span className="text-[11px] font-bold uppercase tracking-wider text-orange-400 block mb-1.5">
                Missing Skills ({recommendation.missing_skills.length})
              </span>
              {recommendation.missing_skills.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {recommendation.missing_skills.map((skill) => (
                    <span
                      key={skill}
                      className="jp-badge bg-orange-500/10 text-orange-400 border-orange-500/20 gap-1"
                    >
                      <AlertCircle className="w-3 h-3" />
                      {skill}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-xs font-medium text-emerald-400">
                  No skill gaps for this listing!
                </span>
              )}
            </div>
          </div>

          {recommendation.skill_gap_recommendations.length > 0 && (
            <div className="pt-2.5 border-t border-[var(--border)] space-y-1.5">
              <span className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)] flex items-center gap-1.5">
                <Lightbulb className="w-3.5 h-3.5 text-[var(--accent-orange)]" />
                Skill-Gap Recommendations
              </span>
              <ul className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {recommendation.skill_gap_recommendations.map((gap) => (
                  <li
                    key={gap.skill}
                    className="text-xs text-[var(--text-secondary)] bg-[var(--bg-card)] border border-[var(--border)] rounded-lg px-3 py-2"
                  >
                    <span className="font-semibold text-white">{gap.skill}: </span>
                    {gap.recommendation}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      ) : (
        <div className="flex flex-wrap items-center gap-1.5 pt-1">
          <span className="text-xs font-semibold text-[var(--text-secondary)] mr-1">
            Skills:
          </span>
          {job.required_skills.length > 0 ? (
            job.required_skills.map((skill) => (
              <span key={skill} className="jp-badge">
                {skill}
              </span>
            ))
          ) : (
            <span className="text-xs text-[var(--text-muted)]">
              General / See job description
            </span>
          )}
        </div>
      )}
    </article>
  );
}

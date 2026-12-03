"use client";
import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { jobs, applications } from "@/app/lib/api";
import {
  ArrowLeft,
  MapPin,
  Building2,
  Clock,
  Wifi,
  IndianRupee,
  Bookmark,
  Send,
  Zap,
  Target,
  Brain,
  GraduationCap,
  MapPinned,
  UserCheck,
  Briefcase,
  ExternalLink
} from "lucide-react";

export default function JobDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [job, setJob] = useState<any>(null);
  const [match, setMatch] = useState<any>(null);
  const [matchLoading, setMatchLoading] = useState(false);
  const [applying, setApplying] = useState(false);
  const [isSaved, setIsSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState("");

  useEffect(() => {
    if (!id) return;
    Promise.all([jobs.get(id), jobs.savedList().catch(() => [])])
      .then(([jobData, saved]) => {
        setJob(jobData);
        setIsSaved(Array.isArray(saved) && saved.some((s: any) => s.id === id));
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [id]);

  const toggleSave = async () => {
    setSaving(true);
    try {
      if (isSaved) {
        await jobs.unsave(id);
        setIsSaved(false);
        setToast("Removed from saved jobs.");
      } else {
        await jobs.save(id);
        setIsSaved(true);
        setToast("Saved to your jobs list.");
      }
    } catch (e: any) {
      setToast(e.message || "Failed to update saved state");
    } finally {
      setSaving(false);
    }
  };

  const computeMatch = async () => {
    setMatchLoading(true);
    try {
      const result = await jobs.match(id);
      setMatch(result);
    } catch (e: any) {
      setToast(e.message || "Match computation failed");
    } finally {
      setMatchLoading(false);
    }
  };

  const applyToJob = async () => {
    setApplying(true);
    try {
      await applications.create({
        job_id: id,
        status: "applied",
        application_url: job?.source_url || undefined,
      });
      setToast(
        job?.source_url
          ? "Opened original apply page and tracked in Applications."
          : "Application created! Track it in Applications."
      );
    } catch (e: any) {
      if (e.message?.toLowerCase().includes("already exists")) {
        setToast(
          job?.source_url
            ? "Opened original apply page (already tracked in Applications)."
            : "Already tracked in Applications."
        );
      } else {
        setToast(e.message || "Could not record application");
      }
    } finally {
      setApplying(false);
    }
  };

  const formatSalary = (min?: number, max?: number) => {
    if (!min && !max) return null;
    const fmt = (n: number) => (n >= 100000 ? `₹${(n / 100000).toFixed(1)}L` : `₹${(n / 1000).toFixed(0)}K`);
    if (min && max) return `${fmt(min)} – ${fmt(max)}`;
    if (max) return `Up to ${fmt(max)}`;
    return `${fmt(min!)}+`;
  };

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto space-y-6 pb-10">
        <div className="jp-skeleton h-6 w-24 mb-4" />
        <div className="jp-skeleton h-40 w-full" />
        <div className="flex gap-6">
          <div className="flex-1 space-y-4">
            <div className="jp-skeleton h-48 w-full" />
            <div className="jp-skeleton h-48 w-full" />
          </div>
          <div className="w-[320px] space-y-4">
            <div className="jp-skeleton h-64 w-full" />
          </div>
        </div>
      </div>
    );
  }

  if (!job) {
    return (
      <div className="text-center py-20">
        <h2 className="text-2xl font-bold text-white mb-4">Job not found</h2>
        <button onClick={() => router.back()} className="jp-btn-primary px-6 py-2">Go back</button>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6 animate-fade-in pb-10 relative">
      {/* Toast Notification */}
      {toast && (
        <div className="fixed bottom-6 right-6 z-50 bg-[var(--bg-elevated)] border border-[var(--border-light)] text-white px-4 py-3 rounded-xl shadow-2xl flex items-center gap-3 animate-fade-in">
          <div className="w-2 h-2 rounded-full bg-[var(--accent-pink)]"></div>
          <span className="text-sm font-medium">{toast}</span>
          <button onClick={() => setToast("")} className="text-[var(--text-secondary)] hover:text-white ml-4">×</button>
        </div>
      )}

      {/* Back */}
      <button
        onClick={() => router.back()}
        className="text-[var(--text-secondary)] hover:text-white flex items-center gap-2 text-sm transition-colors mb-2"
      >
        <ArrowLeft className="w-4 h-4" /> Back to jobs
      </button>

      {/* Header Card */}
      <div className="jp-card p-6 md:p-8">
        <div className="flex flex-col md:flex-row md:items-start justify-between gap-6">
          <div className="flex gap-6">
            <div className="w-16 h-16 rounded-2xl bg-[var(--bg-elevated)] border border-[var(--border-light)] flex items-center justify-center flex-shrink-0 text-xl font-bold text-white shadow-inner hidden sm:flex">
              {job.company?.substring(0, 2).toUpperCase() || "AC"}
            </div>
            
            <div>
              <h1 className="text-2xl lg:text-3xl font-bold text-white mb-2">{job.title}</h1>
              <p className="text-lg text-[var(--text-secondary)] mb-4">{job.company}</p>
              
              <div className="flex flex-wrap items-center gap-4 text-sm text-[var(--text-secondary)]">
                {job.location && (
                  <div className="flex items-center gap-1.5 bg-white/5 border border-white/10 px-3 py-1.5 rounded-full text-xs font-medium text-white">
                    <MapPin className="w-3.5 h-3.5 text-[var(--accent-pink)]" /> {job.location}
                  </div>
                )}
                {job.is_remote && (
                  <div className="flex items-center gap-1.5 bg-white/5 border border-white/10 px-3 py-1.5 rounded-full text-xs font-medium text-white">
                    <Wifi className="w-3.5 h-3.5 text-[var(--accent-coral)]" /> Remote
                  </div>
                )}
                {job.employment_type && (
                  <div className="flex items-center gap-1.5 bg-white/5 border border-white/10 px-3 py-1.5 rounded-full text-xs font-medium text-white">
                    <Briefcase className="w-3.5 h-3.5 text-[var(--accent-orange)]" /> {job.employment_type}
                  </div>
                )}
                {job.experience_level && (
                  <div className="flex items-center gap-1.5 text-white bg-white/5 border border-white/10 px-3 py-1.5 rounded-full text-xs font-medium">
                    {job.experience_level}
                  </div>
                )}
              </div>
              
              {(job.salary_min || job.salary_max) && (
                <p className="text-sm font-medium text-white mt-4 flex items-center gap-1.5">
                  <IndianRupee className="w-4 h-4 text-[var(--text-muted)]" />
                  {formatSalary(job.salary_min, job.salary_max)}
                  <span className="text-[var(--text-secondary)]">{job.salary_period === "monthly" ? " /month" : " /year"}</span>
                </p>
              )}
            </div>
          </div>

          <div className="flex items-center gap-3 flex-shrink-0 self-start w-full md:w-auto">
            <button
              onClick={toggleSave}
              disabled={saving}
              title={isSaved ? "Remove from saved" : "Save job"}
              className={`w-12 h-12 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border)] flex items-center justify-center transition-colors flex-shrink-0 cursor-pointer ${
                isSaved
                  ? "text-[var(--accent-pink)]"
                  : "text-[var(--text-secondary)] hover:text-[var(--accent-pink)]"
              }`}
            >
              <Bookmark className={`w-5 h-5 ${isSaved ? "fill-current" : ""}`} />
            </button>
            <button onClick={computeMatch} disabled={matchLoading} className="jp-btn-secondary py-3 flex-1 md:w-32 justify-center gap-2 border-[var(--accent-pink)]/30 hover:border-[var(--accent-pink)] text-white">
              <SparklesIcon className="w-4 h-4 text-[var(--accent-pink)]" /> {matchLoading ? "Analyzing..." : "Check match"}
            </button>
            {job.source_url ? (
              <a
                href={job.source_url}
                target="_blank"
                rel="noopener noreferrer"
                onClick={applyToJob}
                className="jp-btn-primary py-3 px-5 flex-1 md:flex-initial justify-center shadow-lg shadow-black/20 whitespace-nowrap"
              >
                {applying ? "Applying..." : "Apply now"} <ExternalLink className="w-4 h-4" />
              </a>
            ) : (
              <button onClick={applyToJob} disabled={applying} className="jp-btn-primary py-3 flex-1 md:w-32 justify-center shadow-lg shadow-black/20">
                {applying ? "Applying..." : "Apply now"}
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="flex flex-col lg:flex-row gap-6">
        {/* Main Content (Left) */}
        <div className="flex-1 space-y-6">
          
          {job.description && (
            <div className="jp-card p-6 md:p-8">
              <h2 className="text-xl font-bold text-white mb-4">About the role</h2>
              <div className="text-sm text-[var(--text-secondary)] leading-relaxed space-y-4 whitespace-pre-wrap">
                {job.description}
              </div>
            </div>
          )}

          {job.responsibilities && (
            <div className="jp-card p-6 md:p-8">
              <h2 className="text-xl font-bold text-white mb-4">Key responsibilities</h2>
              <div className="text-sm text-[var(--text-secondary)] leading-relaxed space-y-4 whitespace-pre-wrap">
                {job.responsibilities}
              </div>
            </div>
          )}

          {job.requirements && (
            <div className="jp-card p-6 md:p-8">
              <h2 className="text-xl font-bold text-white mb-4">Requirements</h2>
              <div className="text-sm text-[var(--text-secondary)] leading-relaxed space-y-4 whitespace-pre-wrap">
                {job.requirements}
              </div>
            </div>
          )}

        </div>

        {/* Sidebar (Right) */}
        <div className="w-full lg:w-[320px] xl:w-[360px] flex-shrink-0 space-y-6">
          
          {/* Match Analysis */}
          {match && (
            <div className="jp-card p-6 border-gradient relative overflow-hidden">
              <div className="absolute top-0 right-0 w-32 h-32 bg-[var(--accent-pink)] rounded-full blur-[80px] opacity-20"></div>
              
              <h3 className="text-lg font-bold text-white mb-6 flex items-center gap-2">
                <Target className="w-5 h-5 text-[var(--accent-pink)]" /> Match analysis
              </h3>
              
              <div className="flex flex-col items-center justify-center mb-6">
                <div className="relative w-32 h-32 flex items-center justify-center mb-4">
                  <svg className="w-full h-full -rotate-90" viewBox="0 0 36 36">
                    <circle cx="18" cy="18" r="16" fill="none" strokeWidth="3" className="progress-ring-bg" />
                    <circle cx="18" cy="18" r="16" fill="none" strokeWidth="3" className="progress-ring-fill" strokeDasharray="100 100" strokeDashoffset={100 - match.overall_score} strokeLinecap="round" />
                    <defs>
                      <linearGradient id="score-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stopColor="var(--accent-pink)" />
                        <stop offset="100%" stopColor="var(--accent-orange)" />
                      </linearGradient>
                    </defs>
                  </svg>
                  <div className="absolute flex flex-col items-center justify-center text-center">
                    <span className="text-3xl font-bold text-white leading-none">{match.overall_score}%</span>
                  </div>
                </div>
                <h4 className="text-white font-bold">{match.label}</h4>
                <p className="text-xs text-[var(--text-secondary)] text-center mt-2 leading-relaxed">{match.explanation}</p>
              </div>

              {match.skill_gap && (
                <div className="space-y-4 mt-6 pt-6 border-t border-[var(--border)]">
                  {match.skill_gap.matched_skills?.length > 0 && (
                    <div>
                      <h4 className="text-xs font-semibold text-white uppercase tracking-wider mb-2 flex items-center gap-1">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-500"></span> Matched skills
                      </h4>
                      <div className="flex flex-wrap gap-1.5">
                        {match.skill_gap.matched_skills.map((s: string) => (
                          <span key={s} className="jp-badge text-[10px] bg-emerald-500/10 text-emerald-400 border-emerald-500/20">{s}</span>
                        ))}
                      </div>
                    </div>
                  )}
                  {match.skill_gap.missing_skills?.length > 0 && (
                    <div className="pt-2">
                      <h4 className="text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wider mb-2 flex items-center gap-1">
                        <span className="w-1.5 h-1.5 rounded-full bg-orange-500"></span> Missing skills
                      </h4>
                      <div className="flex flex-wrap gap-1.5">
                        {match.skill_gap.missing_skills.map((s: string) => (
                          <span key={s} className="jp-badge text-[10px] bg-orange-500/10 text-orange-400 border-orange-500/20">{s}</span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Required Skills */}
          {job.skills_required?.length > 0 && (
            <div className="jp-card p-6">
              <h3 className="text-base font-bold text-white mb-4">Required skills</h3>
              <div className="flex flex-wrap gap-2">
                {job.skills_required.map((s: string) => (
                  <span key={s} className="jp-badge">{s}</span>
                ))}
              </div>
            </div>
          )}

          {/* Nice to have */}
          {job.skills_preferred?.length > 0 && (
            <div className="jp-card p-6">
              <h3 className="text-base font-bold text-white mb-4">Nice to have</h3>
              <div className="flex flex-wrap gap-2">
                {job.skills_preferred.map((s: string) => (
                  <span key={s} className="jp-badge bg-white/5 border-white/10 text-[var(--text-secondary)]">{s}</span>
                ))}
              </div>
            </div>
          )}

          {/* Benefits */}
          {job.benefits && (
            <div className="jp-card p-6">
              <h3 className="text-base font-bold text-white mb-4">Benefits</h3>
              <p className="text-sm text-[var(--text-secondary)] leading-relaxed whitespace-pre-wrap">{job.benefits}</p>
            </div>
          )}
          
        </div>
      </div>

    </div>
  );
}

// Simple icon component to match design
function SparklesIcon(props: any) {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>
      <path d="M20 3v4"/>
      <path d="M22 5h-4"/>
      <path d="M4 17v2"/>
      <path d="M5 18H3"/>
    </svg>
  );
}

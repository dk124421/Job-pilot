"use client";
import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/app/lib/auth-context";
import { analytics, jobs as jobsApi, notifications } from "@/app/lib/api";
import {
  Bookmark,
  FileText,
  Calendar,
  Trophy,
  CheckCircle2,
  Circle,
  ChevronRight,
  Bell,
  ArrowRight,
  Sparkles,
} from "lucide-react";

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const [dashboardData, setDashboardData] = useState<any>(null);
  const [unreadCount, setUnreadCount] = useState<number>(0);
  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState<string | null>(null);

  const loadDashboard = async () => {
    try {
      const [data, notifCount] = await Promise.all([
        analytics.dashboard(),
        notifications.unreadCount().catch(() => ({ count: 0 })),
      ]);
      setDashboardData(data);
      setUnreadCount(notifCount?.count || 0);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const toggleSaveJob = async (jobId: string, currentlySaved: boolean) => {
    setSavingId(jobId);
    try {
      if (currentlySaved) {
        await jobsApi.unsave(jobId);
      } else {
        await jobsApi.save(jobId);
      }
      await loadDashboard();
    } catch (e) {
      console.error(e);
    } finally {
      setSavingId(null);
    }
  };

  const greeting = () => {
    const hour = new Date().getHours();
    if (hour < 12) return "Good morning";
    if (hour < 18) return "Good afternoon";
    return "Good evening";
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="jp-skeleton h-12 w-64" />
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          <div className="xl:col-span-2 space-y-6">
            <div className="jp-skeleton h-48 w-full" />
            <div className="jp-skeleton h-80 w-full" />
          </div>
          <div className="space-y-6">
            <div className="jp-skeleton h-64 w-full" />
            <div className="jp-skeleton h-48 w-full" />
          </div>
        </div>
      </div>
    );
  }

  const counts = dashboardData?.counts || {
    saved_jobs: 0,
    applied: 0,
    assessment: 0,
    interview: 0,
    offer: 0,
  };
  const profileStrength = dashboardData?.profile_strength || {
    score: 0,
    checklist: [],
  };
  const topMatches: any[] = dashboardData?.top_matches || [];
  const nextStep = dashboardData?.next_step;
  const strengthOffset = 100 - (profileStrength.score || 0);

  return (
    <div className="space-y-5 animate-fade-in pb-10">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white mb-1 tracking-tight">
            {greeting()}, {user?.full_name?.split(" ")[0] || "there"}
          </h1>
          <p className="text-[var(--text-secondary)] text-sm">
            Live overview from your JobPilot database.
          </p>
        </div>
        <div className="hidden lg:flex items-center gap-4 flex-shrink-0">
          <Link
            href="/dashboard/applications"
            className="relative w-10 h-10 rounded-full bg-[var(--bg-card)] border border-[var(--border)] flex items-center justify-center text-[var(--text-secondary)] hover:text-white transition-colors shadow-sm"
            title="Applications & Activity"
          >
            <Bell className="w-5 h-5" />
            {unreadCount > 0 && (
              <span className="absolute top-2 right-2 w-2 h-2 rounded-full bg-[var(--accent-pink)] border-2 border-[var(--bg-card)]" />
            )}
          </Link>
          <button
            onClick={logout}
            title="Click to sign out"
            className="flex items-center gap-3 px-3 py-1.5 rounded-full bg-[var(--bg-card)] border border-[var(--border)] cursor-pointer shadow-sm transition-colors hover:border-[var(--border-light)]"
          >
            {dashboardData?.avatar_url ? (
              <img
                src={dashboardData.avatar_url}
                alt={user?.full_name || "Avatar"}
                className="w-7 h-7 rounded-full object-cover border border-[var(--border)]"
              />
            ) : (
              <div className="w-7 h-7 rounded-full bg-[var(--bg-elevated)] flex items-center justify-center text-xs font-medium text-white border border-[var(--border)]">
                {user?.full_name?.[0]?.toUpperCase() || user?.email?.[0]?.toUpperCase() || "U"}
              </div>
            )}
            <span className="text-sm font-medium text-white pr-1">
              {user?.full_name?.split(" ")[0] || user?.email || "Account"}
            </span>
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Left/Main Column */}
        <div className="xl:col-span-2 space-y-6">
          {/* Career Overview */}
          <div className="jp-card p-6">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-lg font-semibold text-white">Career overview</h2>
                <p className="text-sm text-[var(--text-secondary)] mt-1">
                  Real-time counts from your saved jobs &amp; applications
                </p>
              </div>
              <Link
                href="/dashboard/applications"
                className="text-xs font-medium text-[var(--text-secondary)] hover:text-white transition-colors"
              >
                Manage tracker &rarr;
              </Link>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <Link
                href="/dashboard/saved"
                className="bg-[var(--bg-elevated)] p-5 rounded-xl border border-[var(--border)] hover:border-[var(--border-light)] transition-colors"
              >
                <div className="flex items-center gap-4 mb-4">
                  <div className="w-10 h-10 rounded-lg bg-[var(--bg-body)] flex items-center justify-center">
                    <Bookmark className="w-5 h-5 text-[var(--accent-pink)]" />
                  </div>
                  <div className="text-3xl font-bold text-white">{counts.saved_jobs}</div>
                </div>
                <div className="text-sm font-bold text-white mb-1">Saved jobs</div>
                <div className="text-xs text-[var(--text-secondary)] leading-relaxed">
                  Jobs bookmarked for later.
                </div>
              </Link>

              <Link
                href="/dashboard/applications"
                className="bg-[var(--bg-elevated)] p-5 rounded-xl border border-[var(--border)] hover:border-[var(--border-light)] transition-colors"
              >
                <div className="flex items-center gap-4 mb-4">
                  <div className="w-10 h-10 rounded-lg bg-[var(--bg-body)] flex items-center justify-center">
                    <FileText className="w-5 h-5 text-[var(--accent-pink)]" />
                  </div>
                  <div className="text-3xl font-bold text-white">{counts.applied}</div>
                </div>
                <div className="text-sm font-bold text-white mb-1">Applied</div>
                <div className="text-xs text-[var(--text-secondary)] leading-relaxed">
                  Applications submitted.
                </div>
              </Link>

              <Link
                href="/dashboard/applications"
                className="bg-[var(--bg-elevated)] p-5 rounded-xl border border-[var(--border)] hover:border-[var(--border-light)] transition-colors"
              >
                <div className="flex items-center gap-4 mb-4">
                  <div className="w-10 h-10 rounded-lg bg-[var(--bg-body)] flex items-center justify-center">
                    <Calendar className="w-5 h-5 text-[var(--accent-pink)]" />
                  </div>
                  <div className="text-3xl font-bold text-white">{counts.interview}</div>
                </div>
                <div className="text-sm font-bold text-white mb-1">Interviews</div>
                <div className="text-xs text-[var(--text-secondary)] leading-relaxed">
                  Active interview stages.
                </div>
              </Link>

              <Link
                href="/dashboard/applications"
                className="bg-[var(--bg-elevated)] p-5 rounded-xl border border-[var(--border)] hover:border-[var(--border-light)] transition-colors"
              >
                <div className="flex items-center gap-4 mb-4">
                  <div className="w-10 h-10 rounded-lg bg-[var(--bg-body)] flex items-center justify-center">
                    <Trophy className="w-5 h-5 text-[var(--accent-pink)]" />
                  </div>
                  <div className="text-3xl font-bold text-white">{counts.offer}</div>
                </div>
                <div className="text-sm font-bold text-white mb-1">Offers</div>
                <div className="text-xs text-[var(--text-secondary)] leading-relaxed">
                  Offers recorded.
                </div>
              </Link>
            </div>
          </div>

          {/* Top Matches */}
          <div className="jp-card p-6">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-lg font-semibold text-white">Top jobs for you</h2>
                <p className="text-sm text-[var(--text-secondary)] mt-1">
                  Loaded from the active jobs database and ranked against your profile skills
                </p>
              </div>
              <Link
                href="/discovery"
                className="text-sm text-[var(--text-secondary)] hover:text-white flex items-center transition-colors"
              >
                View all <ChevronRight className="w-4 h-4 ml-1" />
              </Link>
            </div>

            {topMatches.length === 0 ? (
              <div className="text-center py-10 text-sm text-[var(--text-secondary)]">
                No jobs found in the database yet.
              </div>
            ) : (
              <div className="space-y-4">
                {topMatches.map((job) => {
                  const workLabel = job.is_remote
                    ? "Remote"
                    : job.is_hybrid
                    ? "Hybrid"
                    : "On-site";
                  const score = job.match_score;
                  return (
                    <div
                      key={job.id}
                      className="bg-[var(--bg-elevated)] border border-[var(--border)] rounded-xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 jp-card-hover"
                    >
                      <div>
                        <Link
                          href={`/dashboard/jobs/${job.id}`}
                          className="font-semibold text-white text-base hover:text-[var(--accent-pink)] transition-colors"
                        >
                          {job.title}
                        </Link>
                        <div className="flex flex-wrap items-center gap-2 text-sm text-[var(--text-secondary)] mt-1 mb-3">
                          <span>{job.company}</span>
                          <span>&bull;</span>
                          <span>{job.location || workLabel}</span>
                          <span>&bull;</span>
                          <span className="capitalize">{job.employment_type || "Role"}</span>
                        </div>
                        <div className="flex flex-wrap gap-2">
                          {(job.skills_required || []).map((skill: string) => (
                            <span key={skill} className="jp-badge">
                              {skill}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div className="flex items-center gap-4 mt-2 sm:mt-0">
                        {score !== null && score !== undefined ? (
                          <div className="relative w-14 h-14 flex items-center justify-center">
                            <svg className="w-full h-full -rotate-90" viewBox="0 0 36 36">
                              <circle
                                cx="18"
                                cy="18"
                                r="16"
                                fill="none"
                                strokeWidth="3"
                                className="progress-ring-bg"
                              />
                              <circle
                                cx="18"
                                cy="18"
                                r="16"
                                fill="none"
                                strokeWidth="3"
                                className="progress-ring-fill"
                                strokeDasharray="100 100"
                                strokeDashoffset={100 - score}
                                strokeLinecap="round"
                              />
                            </svg>
                            <span className="absolute text-sm font-bold text-white">
                              {score}%
                            </span>
                          </div>
                        ) : (
                          <Link
                            href="/dashboard/profile"
                            className="text-xs text-[var(--accent-pink)] hover:underline whitespace-nowrap"
                          >
                            Add skills for match
                          </Link>
                        )}
                        <button
                          onClick={() => toggleSaveJob(job.id, Boolean(job.is_saved))}
                          disabled={savingId === job.id}
                          title={job.is_saved ? "Remove from saved" : "Save job"}
                          className={`w-10 h-10 rounded-lg bg-[var(--bg-card)] border border-[var(--border)] flex items-center justify-center transition-colors cursor-pointer ${
                            job.is_saved
                              ? "text-[var(--accent-pink)]"
                              : "text-[var(--text-secondary)] hover:text-white"
                          }`}
                        >
                          <Bookmark
                            className={`w-4 h-4 ${job.is_saved ? "fill-current" : ""}`}
                          />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Right Column */}
        <div className="space-y-6">
          {/* Profile Strength */}
          <div className="jp-card p-6">
            <div className="flex justify-between items-start mb-6">
              <div>
                <h2 className="text-lg font-semibold text-white">Profile strength</h2>
                <p className="text-sm text-[var(--text-secondary)] mt-1">
                  Calculated from your saved profile &amp; resume
                </p>
              </div>
              <Link
                href="/dashboard/profile"
                className="text-xs text-[var(--accent-pink)] hover:underline"
              >
                Edit
              </Link>
            </div>

            <div className="flex flex-col sm:flex-row xl:flex-col gap-6 items-center">
              <div className="relative w-32 h-32 flex-shrink-0 flex items-center justify-center">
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
                    stroke="url(#accent-gradient)"
                    strokeDasharray="100 100"
                    strokeDashoffset={strengthOffset}
                    strokeLinecap="round"
                  />
                </svg>
                <span className="absolute text-3xl font-bold text-white">
                  {profileStrength.score}%
                </span>
              </div>

              <div className="w-full space-y-3">
                {(profileStrength.checklist || []).map((item: any) => (
                  <div key={item.key} className="flex items-center gap-3">
                    {item.completed ? (
                      <CheckCircle2 className="w-5 h-5 text-[var(--accent-pink)] flex-shrink-0" />
                    ) : (
                      <Circle className="w-5 h-5 text-[var(--border-light)] flex-shrink-0" />
                    )}
                    <span
                      className={`text-sm ${
                        item.completed
                          ? "text-white"
                          : "text-[var(--text-secondary)]"
                      }`}
                    >
                      {item.label}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Next Step */}
          {nextStep && (
            <div className="jp-card p-6">
              <div className="flex justify-between items-start mb-5">
                <div>
                  <h2 className="text-lg font-semibold text-white">Next step</h2>
                  <p className="text-sm text-[var(--text-secondary)] mt-1">
                    Recommended from your current state
                  </p>
                </div>
                <Sparkles className="w-5 h-5 text-[var(--accent-pink)]" />
              </div>

              <div className="flex items-start gap-4 mb-6">
                <div className="w-12 h-12 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border)] flex items-center justify-center flex-shrink-0">
                  <Calendar className="w-6 h-6 text-[var(--accent-pink)]" />
                </div>
                <div>
                  <h3 className="font-semibold text-white text-base">
                    {nextStep.title}
                  </h3>
                  <p className="text-sm text-[var(--text-secondary)] mt-1 leading-relaxed">
                    {nextStep.description}
                  </p>
                </div>
              </div>

              <Link href={nextStep.href} className="jp-btn-primary w-full py-3">
                {nextStep.cta_label} <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          )}

          {/* Application Timeline */}
          <div className="jp-card p-6">
            <div className="flex items-center justify-between mb-8">
              <h2 className="text-lg font-semibold text-white">
                Application timeline
              </h2>
              <Link
                href="/dashboard/applications"
                className="text-sm text-[var(--text-secondary)] hover:text-white flex items-center transition-colors"
              >
                View all <ChevronRight className="w-4 h-4 ml-1" />
              </Link>
            </div>

            <div className="relative px-2">
              <div className="absolute top-2 left-2 right-2 h-0.5 bg-[var(--border)] z-0" />
              <div className="relative z-10 flex justify-between">
                {[
                  { label: "Applied", value: counts.applied },
                  { label: "Assessment", value: counts.assessment },
                  { label: "Interview", value: counts.interview },
                  { label: "Offer", value: counts.offer },
                ].map((stage) => (
                  <div key={stage.label} className="flex flex-col items-center gap-2">
                    <div
                      className={`w-4 h-4 rounded-full ${
                        stage.value > 0
                          ? "bg-[var(--bg-card)] border-4 border-[var(--accent-pink)]"
                          : "bg-[var(--bg-elevated)] border-2 border-[var(--border)]"
                      }`}
                    />
                    <span className="text-xs text-[var(--text-secondary)] mt-1">
                      {stage.label}
                    </span>
                    <span className="text-sm font-bold text-white">
                      {stage.value}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

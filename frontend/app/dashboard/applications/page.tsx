"use client";
import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { applications as appsApi } from "@/app/lib/api";
import {
  Bookmark,
  Send,
  Calendar,
  Briefcase,
  ChevronDown,
  Clock,
  ArrowRight,
  FileText,
  MapPin,
  Trash2,
  Plus,
  ExternalLink,
  Edit3,
  Save,
  X,
} from "lucide-react";

const STATUS_OPTIONS = [
  { value: "saved", label: "Saved" },
  { value: "applied", label: "Applied" },
  { value: "assessment", label: "Assessment" },
  { value: "interview", label: "Interview" },
  { value: "offer", label: "Offer" },
  { value: "rejected", label: "Rejected" },
  { value: "withdrawn", label: "Withdrawn" },
];

const STAGE_ORDER = ["saved", "applied", "assessment", "interview", "offer"];

function formatRelativeDate(iso?: string | null) {
  if (!iso) return "Recently";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "Recently";
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

export default function ApplicationsPage() {
  const [apps, setApps] = useState<any[]>([]);
  const [stats, setStats] = useState<any>(null);
  const [activity, setActivity] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState("");
  const [sortBy, setSortBy] = useState("newest");
  const [toast, setToast] = useState("");
  const [editingAppId, setEditingAppId] = useState<string | null>(null);
  const [editDetails, setEditDetails] = useState({ interview_at: "", notes: "" });

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [listData, statsData, activityData] = await Promise.all([
        appsApi.list(statusFilter || undefined),
        appsApi.stats(),
        appsApi.activity().catch(() => []),
      ]);
      setApps(listData || []);
      setStats(statsData || null);
      setActivity(activityData || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleStatusChange = async (appId: string, newStatus: string) => {
    try {
      await appsApi.update(appId, { status: newStatus });
      setToast(`Status updated to ${newStatus}`);
      await loadAll();
    } catch (e: any) {
      setToast(e.message || "Failed to update status");
    }
  };

  const openEditDetails = (app: any) => {
    const localDt = app.interview_at
      ? new Date(app.interview_at).toISOString().slice(0, 16)
      : "";
    setEditDetails({ interview_at: localDt, notes: app.notes || "" });
    setEditingAppId(app.id);
  };

  const handleSaveDetails = async (appId: string) => {
    try {
      await appsApi.update(appId, {
        interview_at: editDetails.interview_at
          ? new Date(editDetails.interview_at).toISOString()
          : null,
        notes: editDetails.notes || null,
      });
      setEditingAppId(null);
      setToast("Interview date/time & notes saved.");
      await loadAll();
    } catch (e: any) {
      setToast(e.message || "Failed to save details");
    }
  };

  const handleDelete = async (appId: string) => {
    try {
      await appsApi.delete(appId);
      setToast("Application removed.");
      await loadAll();
    } catch (e: any) {
      setToast(e.message || "Failed to delete application");
    }
  };

  const sortedApps = [...apps].sort((a, b) => {
    if (sortBy === "oldest") {
      return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
    }
    if (sortBy === "status") {
      return a.status.localeCompare(b.status);
    }
    return new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime();
  });

  const upcomingApps = sortedApps.filter((a) =>
    ["interview", "assessment", "applied"].includes(a.status)
  );

  return (
    <div className="flex flex-col lg:flex-row gap-8 pb-10 relative">
      {toast && (
        <div className="fixed bottom-6 right-6 z-50 bg-[var(--bg-elevated)] border border-[var(--border-light)] text-white px-4 py-3 rounded-xl shadow-2xl flex items-center gap-3">
          <div className="w-2 h-2 rounded-full bg-[var(--accent-pink)]" />
          <span className="text-sm font-medium">{toast}</span>
          <button
            onClick={() => setToast("")}
            className="text-[var(--text-secondary)] hover:text-white ml-2"
          >
            &times;
          </button>
        </div>
      )}

      {/* Main content */}
      <div className="flex-1 animate-fade-in space-y-8">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div>
            <h1 className="text-3xl lg:text-4xl font-extrabold text-white tracking-tight mb-2">
              My applications
            </h1>
            <p className="text-lg text-[var(--text-secondary)]">
              Live application tracker synced with your database.
            </p>
          </div>
          <Link href="/discovery" className="jp-btn-primary px-4 py-2.5 text-sm">
            <Plus className="w-4 h-4" /> Browse jobs
          </Link>
        </div>

        {/* Stats Row */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="bg-[var(--bg-card)] border border-[var(--border)] rounded-xl p-5 flex items-center gap-4">
            <Bookmark className="w-8 h-8 text-[var(--accent-pink)]" />
            <div>
              <div className="text-xs text-[var(--text-secondary)] mb-1">Saved</div>
              <div className="text-2xl font-bold text-white">{stats?.saved ?? 0}</div>
            </div>
          </div>
          <div className="bg-[var(--bg-card)] border border-[var(--border)] rounded-xl p-5 flex items-center gap-4">
            <Send className="w-8 h-8 text-[var(--accent-coral)]" />
            <div>
              <div className="text-xs text-[var(--text-secondary)] mb-1">Applied</div>
              <div className="text-2xl font-bold text-white">{stats?.applied ?? 0}</div>
            </div>
          </div>
          <div className="bg-[var(--bg-card)] border border-[var(--border)] rounded-xl p-5 flex items-center gap-4">
            <Calendar className="w-8 h-8 text-[var(--accent-pink)]" />
            <div>
              <div className="text-xs text-[var(--text-secondary)] mb-1">Interviews</div>
              <div className="text-2xl font-bold text-white">{stats?.interview ?? 0}</div>
            </div>
          </div>
          <div className="bg-[var(--bg-card)] border border-[var(--border)] rounded-xl p-5 flex items-center gap-4">
            <Briefcase className="w-8 h-8 text-[var(--accent-orange)]" />
            <div>
              <div className="text-xs text-[var(--text-secondary)] mb-1">Offers</div>
              <div className="text-2xl font-bold text-white">{stats?.offer ?? 0}</div>
            </div>
          </div>
        </div>

        {/* Application Tracker */}
        <div>
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
            <h2 className="text-2xl font-bold text-white">Application tracker</h2>
            <div className="flex items-center gap-3">
              <div className="relative">
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="jp-input py-2 pl-4 pr-10 appearance-none bg-[var(--bg-card)] font-medium text-white text-sm cursor-pointer"
                >
                  <option value="">All statuses</option>
                  {STATUS_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
                <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[var(--text-muted)] pointer-events-none" />
              </div>
              <div className="relative">
                <select
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value)}
                  className="jp-input py-2 pl-4 pr-10 appearance-none bg-[var(--bg-card)] font-medium text-white text-sm cursor-pointer"
                >
                  <option value="newest">Newest first</option>
                  <option value="oldest">Oldest first</option>
                  <option value="status">By status</option>
                </select>
                <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[var(--text-muted)] pointer-events-none" />
              </div>
            </div>
          </div>

          {loading ? (
            <div className="space-y-4">
              {[1, 2].map((i) => (
                <div key={i} className="jp-skeleton h-40 w-full" />
              ))}
            </div>
          ) : sortedApps.length === 0 ? (
            <div className="jp-card p-10 text-center space-y-3">
              <p className="text-lg font-semibold text-white">No applications tracked yet</p>
              <p className="text-sm text-[var(--text-secondary)]">
                Open any role in Job Discovery and click &ldquo;Apply Now&rdquo; to track your progress here.
              </p>
              <Link href="/discovery" className="jp-btn-primary inline-flex px-5 py-2.5 text-sm">
                Job Discovery <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          ) : (
            <div className="space-y-4">
              {sortedApps.map((app) => {
                const job = app.job || {};
                const workMode = job.is_remote
                  ? "Remote"
                  : job.is_hybrid
                  ? "Hybrid"
                  : "On-site";
                const stageIdx = Math.max(0, STAGE_ORDER.indexOf(app.status));
                return (
                  <div
                    key={app.id}
                    className="jp-card p-6 border-[var(--border)] flex flex-col md:flex-row gap-6 relative jp-card-hover"
                  >
                    <div className="w-14 h-14 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-light)] flex items-center justify-center flex-shrink-0 text-lg font-bold text-white">
                      {(job.company || "JP").substring(0, 2).toUpperCase()}
                    </div>

                    <div className="flex-1">
                      <div className="flex flex-wrap justify-between items-start gap-3 mb-4">
                        <div>
                          <Link
                            href={`/dashboard/jobs/${app.job_id}`}
                            className="text-lg font-bold text-white hover:text-[var(--accent-pink)] transition-colors"
                          >
                            {job.title || "Untitled Role"}
                          </Link>
                          <p className="text-sm text-[var(--text-secondary)] mb-3">
                            {job.company || "Company"}
                          </p>
                          <div className="flex flex-wrap items-center gap-4 text-xs text-[var(--text-secondary)]">
                            {job.location && (
                              <span className="flex items-center gap-1.5">
                                <MapPin className="w-3.5 h-3.5" /> {job.location}
                              </span>
                            )}
                            <span className="flex items-center gap-1.5">
                              <Briefcase className="w-3.5 h-3.5" /> {workMode}
                            </span>
                            {job.employment_type && (
                              <span className="flex items-center gap-1.5 capitalize">
                                <FileText className="w-3.5 h-3.5" /> {job.employment_type}
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-[var(--text-muted)] mt-3">
                            Updated {formatRelativeDate(app.updated_at)}
                            {app.interview_at && (
                              <span className="ml-3 text-[var(--accent-pink)] font-medium">
                                &middot; Interview:{" "}
                                {new Date(app.interview_at).toLocaleString(undefined, {
                                  month: "short",
                                  day: "numeric",
                                  hour: "2-digit",
                                  minute: "2-digit",
                                })}
                              </span>
                            )}
                          </p>
                          {app.notes && editingAppId !== app.id && (
                            <p className="text-xs text-[var(--text-secondary)] mt-1.5 italic">
                              Note: {app.notes}
                            </p>
                          )}
                        </div>

                        <div className="flex items-center gap-2">
                          {(app.application_url || job.source_url) && (
                            <a
                              href={app.application_url || job.source_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-[var(--bg-elevated)] border border-[var(--border-light)] text-xs font-medium text-white hover:border-[var(--accent-pink)] transition-colors"
                              title="Open original job website"
                            >
                              Apply link <ExternalLink className="w-3 h-3" />
                            </a>
                          )}
                          <select
                            value={app.status}
                            onChange={(e) => handleStatusChange(app.id, e.target.value)}
                            className="bg-[var(--bg-elevated)] border border-[var(--border-light)] rounded-full px-3 py-1.5 text-xs font-medium text-white outline-none focus:border-[var(--accent-pink)] cursor-pointer"
                          >
                            {STATUS_OPTIONS.map((opt) => (
                              <option key={opt.value} value={opt.value}>
                                {opt.label}
                              </option>
                            ))}
                          </select>
                          <button
                            onClick={() =>
                              editingAppId === app.id ? setEditingAppId(null) : openEditDetails(app)
                            }
                            title="Edit interview date/time & notes"
                            className="p-2 rounded-lg text-[var(--text-secondary)] hover:text-white hover:bg-white/5 transition-colors cursor-pointer"
                          >
                            {editingAppId === app.id ? (
                              <X className="w-4 h-4" />
                            ) : (
                              <Edit3 className="w-4 h-4" />
                            )}
                          </button>
                          <button
                            onClick={() => handleDelete(app.id)}
                            title="Delete application"
                            className="p-2 rounded-lg text-[var(--text-secondary)] hover:text-red-400 hover:bg-red-500/10 transition-colors cursor-pointer"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </div>

                      {editingAppId === app.id && (
                        <div className="mb-4 p-4 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border)] space-y-3">
                          <div>
                            <label className="block text-xs text-[var(--text-secondary)] mb-1">
                              Interview / Follow-up Date &amp; Time
                            </label>
                            <input
                              type="datetime-local"
                              value={editDetails.interview_at}
                              onChange={(e) =>
                                setEditDetails({ ...editDetails, interview_at: e.target.value })
                              }
                              className="jp-input py-2 text-xs max-w-xs"
                            />
                          </div>
                          <div>
                            <label className="block text-xs text-[var(--text-secondary)] mb-1">
                              Notes
                            </label>
                            <textarea
                              rows={2}
                              value={editDetails.notes}
                              onChange={(e) =>
                                setEditDetails({ ...editDetails, notes: e.target.value })
                              }
                              placeholder="Interviewer name, prep topics, follow-up reminder..."
                              className="jp-input py-2 text-xs"
                            />
                          </div>
                          <div className="flex gap-2">
                            <button
                              type="button"
                              onClick={() => handleSaveDetails(app.id)}
                              className="jp-btn-primary py-1.5 px-3 text-xs"
                            >
                              <Save className="w-3.5 h-3.5" /> Save
                            </button>
                            <button
                              type="button"
                              onClick={() => setEditingAppId(null)}
                              className="jp-btn-secondary py-1.5 px-3 text-xs"
                            >
                              Cancel
                            </button>
                          </div>
                        </div>
                      )}

                      {/* Progress bar */}
                      <div className="relative mt-6 px-2 max-w-md">
                        <div className="absolute top-1.5 left-2 right-2 h-[1px] bg-[var(--border)] z-0" />
                        <div
                          className="absolute top-1.5 left-2 h-[1px] bg-[var(--accent-pink)] z-0 transition-all"
                          style={{ width: `${(stageIdx / (STAGE_ORDER.length - 1)) * 100}%` }}
                        />
                        <div className="relative z-10 flex justify-between">
                          {STAGE_ORDER.map((stage, idx) => {
                            const reached = idx <= stageIdx;
                            return (
                              <div key={stage} className="flex flex-col items-center gap-2">
                                <div
                                  className={`w-3 h-3 rounded-full ring-4 ring-[var(--bg-card)] ${
                                    reached
                                      ? "bg-[var(--accent-pink)]"
                                      : "bg-[var(--bg-elevated)] border border-[var(--border-light)]"
                                  }`}
                                />
                                <span
                                  className={`text-[10px] capitalize ${
                                    reached
                                      ? "text-white font-medium"
                                      : "text-[var(--text-secondary)]"
                                  }`}
                                >
                                  {stage}
                                </span>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Right Column - Upcoming & Real Activity */}
      <div className="w-full lg:w-[320px] xl:w-[360px] flex-shrink-0 space-y-6">
        <div className="jp-card p-6">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-lg font-bold text-white">Active pipeline</h2>
            <span className="text-xs text-[var(--text-secondary)]">
              {upcomingApps.length} active
            </span>
          </div>

          {upcomingApps.length === 0 ? (
            <p className="text-xs text-[var(--text-secondary)]">
              Move an application to Applied, Assessment, or Interview to see active items here.
            </p>
          ) : (
            <div className="space-y-3">
              {upcomingApps.slice(0, 4).map((app) => (
                <Link
                  key={app.id}
                  href={`/dashboard/jobs/${app.job_id}`}
                  className="block bg-[var(--bg-elevated)] rounded-xl border border-[var(--border)] p-4 hover:border-[var(--border-light)] transition-colors"
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <h4 className="text-sm font-bold text-white truncate">
                      {app.job?.title || "Application"}
                    </h4>
                    <span className="text-[10px] uppercase font-bold px-2 py-0.5 rounded bg-[var(--accent-pink)]/15 text-[var(--accent-pink)]">
                      {app.status}
                    </span>
                  </div>
                  <p className="text-xs text-[var(--text-secondary)]">
                    {app.job?.company} &middot; {formatRelativeDate(app.updated_at)}
                  </p>
                </Link>
              ))}
            </div>
          )}
        </div>

        {/* Application Activity */}
        <div className="jp-card p-6">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-lg font-bold text-white">Application activity</h2>
            <Clock className="w-4 h-4 text-[var(--text-secondary)]" />
          </div>

          {activity.length === 0 ? (
            <p className="text-xs text-[var(--text-secondary)]">
              No activity events logged yet.
            </p>
          ) : (
            <div className="relative">
              <div className="absolute top-2 bottom-2 left-[7px] w-[1px] bg-[var(--border)] z-0" />
              <div className="space-y-5 relative z-10">
                {activity.slice(0, 6).map((ev) => (
                  <div key={ev.id} className="flex gap-4">
                    <div className="w-4 h-4 rounded-full bg-[var(--bg-card)] border-4 border-[var(--accent-pink)] flex-shrink-0 mt-1" />
                    <div className="flex-1 min-w-0">
                      <div className="flex justify-between items-start gap-2 mb-0.5">
                        <h4 className="text-sm font-semibold text-white capitalize truncate">
                          {ev.new_status
                            ? `Status: ${ev.new_status}`
                            : ev.event_type.replace(/_/g, " ")}
                        </h4>
                        <span className="text-[11px] text-[var(--text-secondary)] shrink-0">
                          {formatRelativeDate(ev.event_date || ev.created_at)}
                        </span>
                      </div>
                      <p className="text-xs text-[var(--text-secondary)] truncate">
                        {ev.job_title} &bull; {ev.company}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

"use client";
import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { applications as appsApi, jobs as jobsApi } from "@/app/lib/api";
import {
  Bookmark,
  MapPin,
  Building2,
  Briefcase,
  ChevronDown,
  Folder,
  Plus,
  Trash2,
  Send,
  ExternalLink
} from "lucide-react";

export default function SavedJobsPage() {
  const [savedJobs, setSavedJobs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeFolder, setActiveFolder] = useState("All saved");
  const [sortBy, setSortBy] = useState("recent");
  const [customFolders, setCustomFolders] = useState<string[]>([]);
  const [newFolderName, setNewFolderName] = useState("");
  const [showNewFolder, setShowNewFolder] = useState(false);
  const [toast, setToast] = useState("");

  const loadSaved = useCallback(async () => {
    setLoading(true);
    try {
      const data = await jobsApi.savedList();
      setSavedJobs(data || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSaved();
  }, [loadSaved]);

  const folderNames = useMemo(() => {
    const names = new Set<string>(["General"]);
    savedJobs.forEach((j) => {
      if (j.folder) names.add(j.folder);
    });
    customFolders.forEach((f) => names.add(f));
    return Array.from(names);
  }, [savedJobs, customFolders]);

  const folders = useMemo(() => {
    const counts: Record<string, number> = {};
    savedJobs.forEach((j) => {
      const f = j.folder || "General";
      counts[f] = (counts[f] || 0) + 1;
    });
    return [
      { name: "All saved", count: savedJobs.length },
      ...folderNames.map((name) => ({ name, count: counts[name] || 0 })),
    ];
  }, [savedJobs, folderNames]);

  const handleUnsave = async (jobId: string) => {
    try {
      await jobsApi.unsave(jobId);
      setSavedJobs((prev) => prev.filter((j) => j.id !== jobId));
      setToast("Removed from saved jobs.");
    } catch (e: any) {
      setToast(e.message || "Failed to remove job");
    }
  };

  const handleFolderMove = async (jobId: string, folder: string) => {
    try {
      await jobsApi.updateSavedFolder(jobId, folder);
      setSavedJobs((prev) =>
        prev.map((j) => (j.id === jobId ? { ...j, folder } : j))
      );
      setToast(`Moved to "${folder}"`);
    } catch (e: any) {
      setToast(e.message || "Failed to update folder");
    }
  };

  const handleApply = async (job: any) => {
    try {
      await appsApi.create({
        job_id: job.id,
        status: "applied",
        application_url: job.source_url || undefined,
      });
      setToast("Opened original listing and added to Application Tracker!");
    } catch (e: any) {
      if (e.message?.toLowerCase().includes("already exists")) {
        setToast("Opened original listing (already in Application Tracker).");
      } else {
        setToast(e.message || "Could not create application");
      }
    }
  };

  const handleCreateFolder = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = newFolderName.trim();
    if (!trimmed) return;
    if (!customFolders.includes(trimmed)) {
      setCustomFolders((prev) => [...prev, trimmed]);
    }
    setActiveFolder(trimmed);
    setNewFolderName("");
    setShowNewFolder(false);
  };

  const visibleJobs = useMemo(() => {
    const filtered = savedJobs.filter(
      (job) => activeFolder === "All saved" || (job.folder || "General") === activeFolder
    );
    return [...filtered].sort((a, b) => {
      if (sortBy === "match") {
        return (b.match_score || 0) - (a.match_score || 0);
      }
      if (sortBy === "company") {
        return (a.company || "").localeCompare(b.company || "");
      }
      return (
        new Date(b.saved_at || b.posted_at || 0).getTime() -
        new Date(a.saved_at || a.posted_at || 0).getTime()
      );
    });
  }, [savedJobs, activeFolder, sortBy]);

  return (
    <div className="animate-fade-in pb-10 relative">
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

      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8">
        <div>
          <h1 className="text-3xl lg:text-4xl font-extrabold text-white tracking-tight mb-2">
            Saved jobs
          </h1>
          <p className="text-lg text-[var(--text-secondary)]">
            Bookmarked opportunities stored in your database.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {showNewFolder ? (
            <form onSubmit={handleCreateFolder} className="flex items-center gap-2">
              <input
                type="text"
                value={newFolderName}
                onChange={(e) => setNewFolderName(e.target.value)}
                placeholder="Folder name..."
                className="jp-input py-2 px-3 text-sm w-44"
                autoFocus
              />
              <button type="submit" className="jp-btn-primary py-2 px-4 text-sm">
                Add
              </button>
              <button
                type="button"
                onClick={() => setShowNewFolder(false)}
                className="jp-btn-secondary py-2 px-3 text-sm"
              >
                Cancel
              </button>
            </form>
          ) : (
            <button
              onClick={() => setShowNewFolder(true)}
              className="jp-btn-secondary px-4 py-2 flex items-center gap-2"
            >
              <Plus className="w-4 h-4" /> New folder
            </button>
          )}
        </div>
      </div>

      <div className="flex flex-col lg:flex-row gap-8">
        {/* Left Sidebar - Folders */}
        <div className="w-full lg:w-[240px] flex-shrink-0">
          <div className="jp-card p-4 space-y-1">
            {folders.map((folder) => (
              <button
                key={folder.name}
                onClick={() => setActiveFolder(folder.name)}
                className={`w-full flex items-center justify-between p-3 rounded-xl transition-colors cursor-pointer ${
                  activeFolder === folder.name
                    ? "bg-[var(--bg-elevated)] border border-[var(--border)] shadow-sm"
                    : "hover:bg-white/5 border border-transparent text-[var(--text-secondary)] hover:text-white"
                }`}
              >
                <div className="flex items-center gap-3">
                  <Folder
                    className={`w-5 h-5 ${
                      activeFolder === folder.name ? "text-[var(--accent-pink)]" : ""
                    }`}
                  />
                  <span
                    className={`text-sm font-medium ${
                      activeFolder === folder.name ? "text-white" : ""
                    }`}
                  >
                    {folder.name}
                  </span>
                </div>
                <span
                  className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                    activeFolder === folder.name
                      ? "bg-[var(--bg-card)] text-white"
                      : "bg-white/5"
                  }`}
                >
                  {folder.count}
                </span>
              </button>
            ))}
          </div>
        </div>

        {/* Main Content - Saved Jobs List */}
        <div className="flex-1 space-y-6">
          <div className="flex items-center justify-between mb-2">
            <h2 className="text-xl font-bold text-white">{activeFolder}</h2>
            <div className="flex items-center gap-2">
              <span className="text-sm text-[var(--text-secondary)] hidden sm:inline-block">
                Sort by
              </span>
              <div className="relative">
                <select
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value)}
                  className="jp-input py-2 pl-4 pr-10 appearance-none bg-[var(--bg-card)] font-medium text-white text-sm cursor-pointer"
                >
                  <option value="recent">Recently saved</option>
                  <option value="match">Highest match</option>
                  <option value="company">Company (A–Z)</option>
                </select>
                <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[var(--text-muted)] pointer-events-none" />
              </div>
            </div>
          </div>

          {loading ? (
            <div className="space-y-4">
              {[1, 2].map((i) => (
                <div key={i} className="jp-skeleton h-36 w-full" />
              ))}
            </div>
          ) : visibleJobs.length === 0 ? (
            <div className="jp-card p-10 text-center space-y-3">
              <Bookmark className="w-10 h-10 text-[var(--text-muted)] mx-auto" />
              <p className="text-lg font-semibold text-white">No saved jobs here</p>
              <p className="text-sm text-[var(--text-secondary)]">
                Bookmark roles from Job Discovery and organize them into folders.
              </p>
              <Link href="/discovery" className="jp-btn-primary inline-flex px-5 py-2.5 text-sm">
                Explore jobs
              </Link>
            </div>
          ) : (
            <div className="space-y-4">
              {visibleJobs.map((job) => {
                const workType = job.is_remote
                  ? "Remote"
                  : job.is_hybrid
                  ? "Hybrid"
                  : "On-site";
                return (
                  <div
                    key={job.id}
                    className="jp-card p-6 flex flex-col md:flex-row gap-6 md:items-center relative jp-card-hover group"
                  >
                    <div className="w-14 h-14 rounded-2xl bg-[var(--bg-elevated)] border border-[var(--border-light)] flex items-center justify-center flex-shrink-0 text-xl font-bold text-white shadow-inner hidden sm:flex">
                      {(job.company || "JP").substring(0, 2).toUpperCase()}
                    </div>

                    <div className="flex-1">
                      <Link
                        href={`/dashboard/jobs/${job.id}`}
                        className="text-lg font-bold text-white hover:text-[var(--accent-pink)] transition-colors"
                      >
                        {job.title}
                      </Link>
                      <p className="text-sm text-[var(--text-secondary)] mb-3">{job.company}</p>

                      <div className="flex flex-wrap items-center gap-4 text-xs text-[var(--text-secondary)] mb-4">
                        <div className="flex items-center gap-1.5">
                          <MapPin className="w-4 h-4" /> {job.location || "India"}
                        </div>
                        <div className="flex items-center gap-1.5">
                          <Building2 className="w-4 h-4" /> {workType}
                        </div>
                        {job.employment_type && (
                          <div className="flex items-center gap-1.5 capitalize">
                            <Briefcase className="w-4 h-4" /> {job.employment_type}
                          </div>
                        )}
                      </div>

                      <div className="flex flex-wrap gap-2">
                        {(job.skills_required || []).map((skill: string) => (
                          <span
                            key={skill}
                            className="jp-badge text-[10px] sm:text-xs py-1 px-2"
                          >
                            {skill}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="flex md:flex-col items-center md:items-end justify-between gap-4 border-t md:border-t-0 md:border-l border-[var(--border)] pt-4 md:pt-0 md:pl-6">
                      <div className="flex items-center gap-2">
                        <select
                          value={job.folder || "General"}
                          onChange={(e) => handleFolderMove(job.id, e.target.value)}
                          className="bg-[var(--bg-elevated)] border border-[var(--border)] rounded-lg px-2.5 py-1 text-xs text-white outline-none"
                          title="Move to folder"
                        >
                          {folderNames.map((fn) => (
                            <option key={fn} value={fn}>
                              {fn}
                            </option>
                          ))}
                        </select>
                        <button
                          onClick={() => handleUnsave(job.id)}
                          title="Remove from saved"
                          className="w-8 h-8 rounded-lg flex items-center justify-center text-[var(--text-secondary)] hover:text-red-400 hover:bg-red-500/10 transition-colors cursor-pointer"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>

                      {job.match_score !== null && job.match_score !== undefined && (
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold text-white">
                            {Math.round(job.match_score)}%
                          </span>
                          <span className="text-xs text-[var(--text-secondary)]">Match</span>
                        </div>
                      )}

                      {job.source_url ? (
                        <a
                          href={job.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          onClick={() => handleApply(job)}
                          className="jp-btn-primary py-2 px-4 w-full md:w-auto text-sm whitespace-nowrap"
                        >
                          Apply now <ExternalLink className="w-3.5 h-3.5" />
                        </a>
                      ) : (
                        <button
                          onClick={() => handleApply(job)}
                          className="jp-btn-primary py-2 px-4 w-full md:w-auto text-sm whitespace-nowrap"
                        >
                          <Send className="w-3.5 h-3.5" /> Track application
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

"use client";
import React, { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/app/lib/auth-context";
import { auth as authApi, profile as profileApi } from "@/app/lib/api";
import {
  MapPin,
  Edit3,
  Briefcase,
  GraduationCap,
  Code,
  Settings,
  Plus,
  Trash2,
  Save,
  X,
  Link as LinkIcon,
  Globe,
  Mail,
  RefreshCw,
  ExternalLink,
  Star,
  Calendar,
} from "lucide-react";

function formatDateRange(item: {
  start_date?: string;
  end_date?: string;
  is_current?: boolean;
  period?: string;
}): string {
  if (item.start_date) {
    const fmt = (d: string) => {
      const parsed = new Date(`${d}T00:00:00`);
      if (Number.isNaN(parsed.getTime())) return d;
      return parsed.toLocaleDateString(undefined, { month: "short", year: "numeric" });
    };
    const startLabel = fmt(item.start_date);
    const endLabel = item.is_current
      ? "Present"
      : item.end_date
      ? fmt(item.end_date)
      : "Present";
    return `${startLabel} – ${endLabel}`;
  }
  return item.period || "";
}

export default function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [prof, setProf] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [importingGithub, setImportingGithub] = useState(false);
  const [activeTab, setActiveTab] = useState("Experience");
  const [toast, setToast] = useState("");

  // Edit modes
  const [editingHeader, setEditingHeader] = useState(false);
  const [editingBio, setEditingBio] = useState(false);
  const [editingPrefs, setEditingPrefs] = useState(false);
  const [newSkill, setNewSkill] = useState("");
  const [githubInput, setGithubInput] = useState("");

  // Forms
  const [headerForm, setHeaderForm] = useState({
    full_name: "",
    headline: "",
    location: "",
    phone: "",
    linkedin_url: "",
    github_url: "",
    portfolio_url: "",
  });
  const [bioInput, setBioInput] = useState("");
  const [prefsForm, setPrefsForm] = useState({
    preferred_roles: "",
    preferred_locations: "",
    remote_preference: "any",
    employment_type: "any",
    experience_level: "fresher",
  });

  // Experience add/edit state
  const [showExpForm, setShowExpForm] = useState(false);
  const [editingExpIdx, setEditingExpIdx] = useState<number | null>(null);
  const [expForm, setExpForm] = useState({
    title: "",
    company: "",
    start_date: "",
    end_date: "",
    is_current: false,
    description: "",
  });

  // Education add/edit state
  const [showEduForm, setShowEduForm] = useState(false);
  const [editingEduIdx, setEditingEduIdx] = useState<number | null>(null);
  const [eduForm, setEduForm] = useState({
    degree: "",
    institution: "",
    start_date: "",
    end_date: "",
    is_current: false,
    details: "",
  });

  // Project add/edit state
  const [showProjForm, setShowProjForm] = useState(false);
  const [editingProjIdx, setEditingProjIdx] = useState<number | null>(null);
  const [projForm, setProjForm] = useState({
    name: "",
    description: "",
    tech: "",
    url: "",
  });

  const loadProfile = useCallback(async () => {
    setLoading(true);
    try {
      const data = await profileApi.get();
      setProf(data);
      setHeaderForm({
        full_name: user?.full_name || "",
        headline: data.headline || "",
        location: data.location || "",
        phone: data.phone || "",
        linkedin_url: data.linkedin_url || "",
        github_url: data.github_url || "",
        portfolio_url: data.portfolio_url || "",
      });
      setGithubInput(data.github_url || "");
      setBioInput(data.bio || "");
      setPrefsForm({
        preferred_roles: (data.preferred_roles || []).join(", "),
        preferred_locations: (data.preferred_locations || []).join(", "),
        remote_preference: data.remote_preference || "any",
        employment_type: data.employment_type || "any",
        experience_level: data.experience_level || "fresher",
      });
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, [user?.full_name]);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  const updateProfileFields = async (patch: Record<string, any>, msg: string) => {
    setSaving(true);
    try {
      const updated = await profileApi.update(patch);
      setProf(updated);
      setToast(msg);
    } catch (e: any) {
      setToast(e.message || "Failed to save profile");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveHeader = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (headerForm.full_name.trim() && headerForm.full_name.trim() !== user?.full_name) {
        await authApi.updateMe({ full_name: headerForm.full_name.trim() });
        await refreshUser();
      }
      const prevCount = (prof?.projects || []).length;
      const updated = await profileApi.update({
        headline: headerForm.headline || null,
        location: headerForm.location || null,
        phone: headerForm.phone || null,
        linkedin_url: headerForm.linkedin_url || null,
        github_url: headerForm.github_url || null,
        portfolio_url: headerForm.portfolio_url || null,
      });
      setProf(updated);
      setGithubInput(updated.github_url || "");
      setEditingHeader(false);
      const nextCount = (updated.projects || []).length;
      if (headerForm.github_url.trim() && nextCount > prevCount) {
        setToast(
          `Profile saved & auto-fetched ${nextCount - prevCount} GitHub project(s)!`
        );
      } else {
        setToast("Profile header saved.");
      }
    } catch (err: any) {
      setToast(err.message || "Failed to update header");
    } finally {
      setSaving(false);
    }
  };

  const handleImportGithub = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const target = (githubInput || prof?.github_url || "").trim();
    if (!target) {
      setToast("Enter a GitHub profile URL or username first.");
      return;
    }
    setImportingGithub(true);
    try {
      const res = await profileApi.importGithub(target);
      setProf(res.profile);
      setGithubInput(res.profile?.github_url || target);
      setHeaderForm((prev) => ({
        ...prev,
        github_url: res.profile?.github_url || target,
      }));
      setToast(
        `Synced @${res.github_username}: ${res.imported_count} new project(s) added (${res.total_projects} total).`
      );
    } catch (err: any) {
      setToast(err.message || "Failed to import GitHub projects");
    } finally {
      setImportingGithub(false);
    }
  };

  const handleAddSkill = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = newSkill.trim();
    if (!trimmed) return;
    const current: string[] = prof?.skills || [];
    if (current.some((s) => s.toLowerCase() === trimmed.toLowerCase())) {
      setNewSkill("");
      return;
    }
    await updateProfileFields({ skills: [...current, trimmed] }, `Added skill "${trimmed}"`);
    setNewSkill("");
  };

  const handleRemoveSkill = async (skill: string) => {
    const updatedSkills = (prof?.skills || []).filter((s: string) => s !== skill);
    await updateProfileFields({ skills: updatedSkills }, `Removed skill "${skill}"`);
  };

  // ── Experience Handlers ────────────────────────────────────────────────────
  const openAddExperience = () => {
    setEditingExpIdx(null);
    setExpForm({
      title: "",
      company: "",
      start_date: "",
      end_date: "",
      is_current: false,
      description: "",
    });
    setShowExpForm(true);
  };

  const openEditExperience = (idx: number, exp: any) => {
    setEditingExpIdx(idx);
    setExpForm({
      title: exp.title || "",
      company: exp.company || "",
      start_date: exp.start_date || "",
      end_date: exp.end_date || "",
      is_current: Boolean(exp.is_current),
      description: exp.description || "",
    });
    setShowExpForm(true);
  };

  const handleSaveExperience = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!expForm.title.trim() || !expForm.company.trim()) return;
    const currentList = [...(prof?.experiences || [])];
    const entry = {
      id:
        editingExpIdx !== null
          ? currentList[editingExpIdx]?.id || Date.now().toString()
          : Date.now().toString(),
      title: expForm.title.trim(),
      company: expForm.company.trim(),
      start_date: expForm.start_date || "",
      end_date: expForm.is_current ? "" : expForm.end_date || "",
      is_current: expForm.is_current,
      period: formatDateRange(expForm),
      description: expForm.description.trim(),
    };
    if (editingExpIdx !== null) {
      currentList[editingExpIdx] = entry;
    } else {
      currentList.push(entry);
    }
    await updateProfileFields(
      { experiences: currentList },
      editingExpIdx !== null ? "Experience updated." : "Experience added."
    );
    setShowExpForm(false);
    setEditingExpIdx(null);
  };

  const handleDeleteExperience = async (idx: number) => {
    const next = (prof?.experiences || []).filter((_: any, i: number) => i !== idx);
    await updateProfileFields({ experiences: next }, "Experience removed.");
  };

  // ── Education Handlers ─────────────────────────────────────────────────────
  const openAddEducation = () => {
    setEditingEduIdx(null);
    setEduForm({
      degree: "",
      institution: "",
      start_date: "",
      end_date: "",
      is_current: false,
      details: "",
    });
    setShowEduForm(true);
  };

  const openEditEducation = (idx: number, edu: any) => {
    setEditingEduIdx(idx);
    setEduForm({
      degree: edu.degree || "",
      institution: edu.institution || "",
      start_date: edu.start_date || "",
      end_date: edu.end_date || "",
      is_current: Boolean(edu.is_current),
      details: edu.details || "",
    });
    setShowEduForm(true);
  };

  const handleSaveEducation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!eduForm.degree.trim() || !eduForm.institution.trim()) return;
    const currentList = [...(prof?.educations || [])];
    const entry = {
      id:
        editingEduIdx !== null
          ? currentList[editingEduIdx]?.id || Date.now().toString()
          : Date.now().toString(),
      degree: eduForm.degree.trim(),
      institution: eduForm.institution.trim(),
      start_date: eduForm.start_date || "",
      end_date: eduForm.is_current ? "" : eduForm.end_date || "",
      is_current: eduForm.is_current,
      period: formatDateRange(eduForm),
      details: eduForm.details.trim(),
    };
    if (editingEduIdx !== null) {
      currentList[editingEduIdx] = entry;
    } else {
      currentList.push(entry);
    }
    await updateProfileFields(
      {
        educations: currentList,
        degree: currentList[0]?.degree || eduForm.degree.trim(),
        institution: currentList[0]?.institution || eduForm.institution.trim(),
      },
      editingEduIdx !== null ? "Education updated." : "Education added."
    );
    setShowEduForm(false);
    setEditingEduIdx(null);
  };

  const handleDeleteEducation = async (idx: number) => {
    const next = (prof?.educations || []).filter((_: any, i: number) => i !== idx);
    await updateProfileFields({ educations: next }, "Education removed.");
  };

  // ── Project Handlers ───────────────────────────────────────────────────────
  const openAddProject = () => {
    setEditingProjIdx(null);
    setProjForm({ name: "", description: "", tech: "", url: "" });
    setShowProjForm(true);
  };

  const openEditProject = (idx: number, proj: any) => {
    setEditingProjIdx(idx);
    setProjForm({
      name: proj.name || "",
      description: proj.description || "",
      tech: Array.isArray(proj.tech) ? proj.tech.join(", ") : "",
      url: proj.url || "",
    });
    setShowProjForm(true);
  };

  const handleSaveProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projForm.name.trim()) return;
    const techList = projForm.tech
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const currentList = [...(prof?.projects || [])];
    const existing = editingProjIdx !== null ? currentList[editingProjIdx] : null;
    const entry = {
      ...(existing || {}),
      id: existing?.id || Date.now().toString(),
      name: projForm.name.trim(),
      description: projForm.description.trim(),
      tech: techList,
      url: projForm.url.trim(),
    };
    if (editingProjIdx !== null) {
      currentList[editingProjIdx] = entry;
    } else {
      currentList.push(entry);
    }
    await updateProfileFields(
      { projects: currentList },
      editingProjIdx !== null ? "Project updated." : "Project added."
    );
    setShowProjForm(false);
    setEditingProjIdx(null);
  };

  const handleDeleteProject = async (idx: number) => {
    const next = (prof?.projects || []).filter((_: any, i: number) => i !== idx);
    await updateProfileFields({ projects: next }, "Project removed.");
  };

  const handleSavePrefs = async (e: React.FormEvent) => {
    e.preventDefault();
    const roles = prefsForm.preferred_roles
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const locs = prefsForm.preferred_locations
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    await updateProfileFields(
      {
        preferred_roles: roles,
        preferred_locations: locs,
        remote_preference: prefsForm.remote_preference,
        employment_type: prefsForm.employment_type,
        experience_level: prefsForm.experience_level,
      },
      "Preferences saved."
    );
    setEditingPrefs(false);
  };

  if (loading) {
    return (
      <div className="flex flex-col lg:flex-row gap-8">
        <div className="w-full lg:w-[340px] space-y-6">
          <div className="jp-skeleton h-72 w-full" />
          <div className="jp-skeleton h-48 w-full" />
        </div>
        <div className="flex-1 space-y-6">
          <div className="jp-skeleton h-20 w-72" />
          <div className="jp-skeleton h-64 w-full" />
        </div>
      </div>
    );
  }

  const skills: string[] = prof?.skills || [];
  const experiences: any[] = prof?.experiences || [];
  const educations: any[] = prof?.educations || [];
  const projects: any[] = prof?.projects || [];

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

      {/* Left Sidebar - Profile Overview */}
      <div className="w-full lg:w-[340px] flex-shrink-0 space-y-6">
        <div className="jp-card p-6 text-center relative">
          <button
            onClick={() => setEditingHeader((v) => !v)}
            className="absolute top-4 right-4 w-8 h-8 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border)] flex items-center justify-center text-[var(--text-secondary)] hover:text-white transition-colors cursor-pointer"
            title="Edit profile info"
          >
            {editingHeader ? <X className="w-4 h-4" /> : <Edit3 className="w-4 h-4" />}
          </button>

          {editingHeader ? (
            <form onSubmit={handleSaveHeader} className="space-y-3 text-left pt-4">
              <input
                type="text"
                placeholder="Full name"
                value={headerForm.full_name}
                onChange={(e) => setHeaderForm({ ...headerForm, full_name: e.target.value })}
                className="jp-input py-2 text-sm"
              />
              <input
                type="text"
                placeholder="Headline (e.g. Software Engineer)"
                value={headerForm.headline}
                onChange={(e) => setHeaderForm({ ...headerForm, headline: e.target.value })}
                className="jp-input py-2 text-sm"
              />
              <input
                type="text"
                placeholder="Location (e.g. Bengaluru, India)"
                value={headerForm.location}
                onChange={(e) => setHeaderForm({ ...headerForm, location: e.target.value })}
                className="jp-input py-2 text-sm"
              />
              <div>
                <input
                  type="text"
                  placeholder="GitHub URL or username (auto-fetches projects)"
                  value={headerForm.github_url}
                  onChange={(e) => setHeaderForm({ ...headerForm, github_url: e.target.value })}
                  className="jp-input py-2 text-sm"
                />
                <p className="text-[11px] text-[var(--text-muted)] mt-1">
                  Saving a GitHub link automatically imports your public repositories.
                </p>
              </div>
              <input
                type="url"
                placeholder="LinkedIn URL"
                value={headerForm.linkedin_url}
                onChange={(e) => setHeaderForm({ ...headerForm, linkedin_url: e.target.value })}
                className="jp-input py-2 text-sm"
              />
              <input
                type="url"
                placeholder="Portfolio URL"
                value={headerForm.portfolio_url}
                onChange={(e) => setHeaderForm({ ...headerForm, portfolio_url: e.target.value })}
                className="jp-input py-2 text-sm"
              />
              <button type="submit" disabled={saving} className="jp-btn-primary w-full py-2 text-sm">
                <Save className="w-4 h-4" /> {saving ? "Saving & syncing..." : "Save"}
              </button>
            </form>
          ) : (
            <>
              {prof?.avatar_url ? (
                <img
                  src={prof.avatar_url}
                  alt={user?.full_name || "GitHub Avatar"}
                  className="w-24 h-24 rounded-full object-cover mx-auto mb-4 border-2 border-[var(--accent-pink)]/50 shadow-lg bg-[var(--bg-elevated)]"
                />
              ) : (
                <div className="w-24 h-24 rounded-full bg-gradient-to-br from-[var(--accent-pink)] to-[var(--accent-orange)] mx-auto mb-4 flex items-center justify-center text-3xl font-bold text-white shadow-lg">
                  {user?.full_name?.[0]?.toUpperCase() || user?.email?.[0]?.toUpperCase() || "U"}
                </div>
              )}
              <h2 className="text-xl font-bold text-white mb-1">
                {user?.full_name || user?.email || "User"}
              </h2>
              <p className="text-[var(--text-secondary)] text-sm font-medium mb-3">
                {prof?.headline || "Add your career headline"}
              </p>
              <div className="flex items-center justify-center gap-1.5 text-sm text-[var(--text-muted)] mb-5">
                <MapPin className="w-4 h-4" />
                {prof?.location || "Location not set"}
              </div>

              <div className="flex items-center justify-center gap-4 pt-4 border-t border-[var(--border)]">
                <a
                  href={`mailto:${user?.email || ""}`}
                  className="text-[var(--text-secondary)] hover:text-white transition-colors"
                  title={user?.email}
                >
                  <Mail className="w-5 h-5" />
                </a>
                {prof?.portfolio_url && (
                  <a
                    href={prof.portfolio_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-[var(--text-secondary)] hover:text-white transition-colors"
                    title="Portfolio"
                  >
                    <Globe className="w-5 h-5" />
                  </a>
                )}
                {(prof?.github_url || prof?.linkedin_url) && (
                  <a
                    href={prof.github_url || prof.linkedin_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-[var(--text-secondary)] hover:text-white transition-colors"
                    title="GitHub / LinkedIn"
                  >
                    <LinkIcon className="w-5 h-5" />
                  </a>
                )}
              </div>
            </>
          )}
        </div>

        {/* Skills Card */}
        <div className="jp-card p-6">
          <h3 className="text-lg font-bold text-white mb-4">Skills</h3>
          <div className="flex flex-wrap gap-2 mb-4">
            {skills.length === 0 ? (
              <p className="text-xs text-[var(--text-secondary)]">
                No skills saved yet. Add your technical skills or sync GitHub projects.
              </p>
            ) : (
              skills.map((skill) => (
                <span
                  key={skill}
                  className="bg-[var(--bg-elevated)] border border-[var(--border)] text-white text-xs px-3 py-1.5 rounded-full inline-flex items-center gap-1.5"
                >
                  {skill}
                  <button
                    onClick={() => handleRemoveSkill(skill)}
                    className="text-[var(--text-muted)] hover:text-red-400 cursor-pointer"
                    title="Remove skill"
                  >
                    &times;
                  </button>
                </span>
              ))
            )}
          </div>
          <form onSubmit={handleAddSkill} className="flex gap-2">
            <input
              type="text"
              value={newSkill}
              onChange={(e) => setNewSkill(e.target.value)}
              placeholder="Add skill (e.g. Python)"
              className="jp-input py-2 px-3 text-xs flex-1"
            />
            <button type="submit" disabled={saving} className="jp-btn-secondary px-3 py-2 text-xs">
              <Plus className="w-3.5 h-3.5" />
            </button>
          </form>
        </div>

        {/* About Card */}
        <div className="jp-card p-6 relative">
          <button
            onClick={() => setEditingBio((v) => !v)}
            className="absolute top-5 right-5 text-[var(--text-secondary)] hover:text-white transition-colors cursor-pointer"
            title="Edit bio"
          >
            {editingBio ? <X className="w-4 h-4" /> : <Edit3 className="w-4 h-4" />}
          </button>
          <h3 className="text-lg font-bold text-white mb-3">About you</h3>
          {editingBio ? (
            <div className="space-y-3">
              <textarea
                rows={4}
                value={bioInput}
                onChange={(e) => setBioInput(e.target.value)}
                placeholder="Write a concise summary about your skills and goals..."
                className="jp-input text-sm"
              />
              <button
                onClick={async () => {
                  await updateProfileFields({ bio: bioInput }, "Bio saved.");
                  setEditingBio(false);
                }}
                disabled={saving}
                className="jp-btn-primary w-full py-2 text-sm"
              >
                Save bio
              </button>
            </div>
          ) : (
            <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
              {prof?.bio || "No bio added yet. Click edit to tell employers about your background."}
            </p>
          )}
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 animate-fade-in">
        <div className="mb-8">
          <h1 className="text-3xl lg:text-4xl font-extrabold text-white tracking-tight mb-2">
            Career profile
          </h1>
          <p className="text-lg text-[var(--text-secondary)]">
            Completeness:{" "}
            <span className="text-white font-semibold">{prof?.completeness_score ?? 0}%</span>{" "}
            &middot; Saved in database
          </p>
        </div>

        {/* Tabs */}
        <div className="flex items-center gap-2 mb-8 border-b border-[var(--border)] overflow-x-auto pb-1">
          {[
            { name: "Experience", icon: Briefcase },
            { name: "Education", icon: GraduationCap },
            { name: "Projects", icon: Code },
            { name: "Preferences", icon: Settings },
          ].map((tab) => (
            <button
              key={tab.name}
              onClick={() => setActiveTab(tab.name)}
              className={`px-4 py-2.5 text-sm font-semibold whitespace-nowrap flex items-center gap-2 cursor-pointer ${
                activeTab === tab.name
                  ? "text-white border-b-2 border-white"
                  : "text-[var(--text-secondary)] hover:text-white transition-colors border-b-2 border-transparent"
              }`}
            >
              <tab.icon
                className={`w-4 h-4 ${
                  activeTab === tab.name ? "text-[var(--accent-pink)]" : ""
                }`}
              />
              {tab.name}
            </button>
          ))}
        </div>

        <div className="space-y-6">
          {/* ── Experience Tab (Editable + Date Inputs) ─────────────────── */}
          {activeTab === "Experience" && (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-bold text-white">Experience</h2>
                <button
                  onClick={openAddExperience}
                  className="jp-btn-secondary px-4 py-2 text-sm flex items-center gap-2"
                >
                  <Plus className="w-4 h-4" /> Add experience
                </button>
              </div>

              {showExpForm && (
                <form onSubmit={handleSaveExperience} className="jp-card p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-bold text-white">
                      {editingExpIdx !== null ? "Edit experience" : "Add experience"}
                    </h3>
                    <button
                      type="button"
                      onClick={() => {
                        setShowExpForm(false);
                        setEditingExpIdx(null);
                      }}
                      className="text-[var(--text-secondary)] hover:text-white"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <input
                      type="text"
                      placeholder="Role title *"
                      value={expForm.title}
                      onChange={(e) => setExpForm({ ...expForm, title: e.target.value })}
                      className="jp-input py-2 text-sm"
                      required
                    />
                    <input
                      type="text"
                      placeholder="Company *"
                      value={expForm.company}
                      onChange={(e) => setExpForm({ ...expForm, company: e.target.value })}
                      className="jp-input py-2 text-sm"
                      required
                    />
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 items-end">
                    <div>
                      <label className="block text-xs text-[var(--text-secondary)] mb-1">
                        Start date
                      </label>
                      <input
                        type="date"
                        value={expForm.start_date}
                        onChange={(e) => setExpForm({ ...expForm, start_date: e.target.value })}
                        className="jp-input py-2 text-sm"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[var(--text-secondary)] mb-1">
                        End date
                      </label>
                      <input
                        type="date"
                        value={expForm.end_date}
                        disabled={expForm.is_current}
                        onChange={(e) => setExpForm({ ...expForm, end_date: e.target.value })}
                        className="jp-input py-2 text-sm disabled:opacity-40"
                      />
                    </div>
                  </div>
                  <label className="flex items-center gap-2 text-xs text-[var(--text-secondary)] cursor-pointer">
                    <input
                      type="checkbox"
                      checked={expForm.is_current}
                      onChange={(e) =>
                        setExpForm({ ...expForm, is_current: e.target.checked, end_date: "" })
                      }
                      className="jp-checkbox"
                    />
                    Currently working here
                  </label>
                  <textarea
                    rows={3}
                    placeholder="Key work and impact..."
                    value={expForm.description}
                    onChange={(e) => setExpForm({ ...expForm, description: e.target.value })}
                    className="jp-input py-2 text-sm"
                  />
                  <div className="flex gap-2">
                    <button type="submit" disabled={saving} className="jp-btn-primary py-2 px-4 text-sm">
                      {editingExpIdx !== null ? "Update experience" : "Save experience"}
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setShowExpForm(false);
                        setEditingExpIdx(null);
                      }}
                      className="jp-btn-secondary py-2 px-4 text-sm"
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              )}

              {experiences.length === 0 ? (
                <div className="jp-card p-8 text-center text-sm text-[var(--text-secondary)]">
                  No experience entries saved yet.
                </div>
              ) : (
                experiences.map((exp, idx) => {
                  const dateLabel = formatDateRange(exp);
                  return (
                    <div key={exp.id || idx} className="jp-card p-6 border-[var(--border)] flex gap-5">
                      <div className="w-12 h-12 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-light)] flex items-center justify-center flex-shrink-0 text-base font-bold text-white">
                        {(exp.company || "EX").substring(0, 2).toUpperCase()}
                      </div>
                      <div className="flex-1">
                        <div className="flex justify-between items-start gap-2">
                          <div>
                            <h3 className="text-lg font-bold text-white">{exp.title}</h3>
                            <p className="text-sm font-medium text-[var(--accent-pink)] mb-1">
                              {exp.company}
                            </p>
                          </div>
                          <div className="flex items-center gap-2">
                            <button
                              onClick={() => openEditExperience(idx, exp)}
                              className="text-[var(--text-secondary)] hover:text-white cursor-pointer p-1"
                              title="Edit experience"
                            >
                              <Edit3 className="w-4 h-4" />
                            </button>
                            <button
                              onClick={() => handleDeleteExperience(idx)}
                              className="text-[var(--text-secondary)] hover:text-red-400 cursor-pointer p-1"
                              title="Delete"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </div>
                        </div>
                        {dateLabel && (
                          <p className="text-xs text-[var(--text-muted)] mb-2 uppercase tracking-wider flex items-center gap-1.5">
                            <Calendar className="w-3.5 h-3.5" /> {dateLabel}
                          </p>
                        )}
                        {exp.description && (
                          <p className="text-sm text-[var(--text-secondary)] whitespace-pre-wrap">
                            {exp.description}
                          </p>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          )}

          {/* ── Education Tab (Editable + Date Inputs) ──────────────────── */}
          {activeTab === "Education" && (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-bold text-white">Education</h2>
                <button
                  onClick={openAddEducation}
                  className="jp-btn-secondary px-4 py-2 text-sm flex items-center gap-2"
                >
                  <Plus className="w-4 h-4" /> Add education
                </button>
              </div>

              {showEduForm && (
                <form onSubmit={handleSaveEducation} className="jp-card p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-bold text-white">
                      {editingEduIdx !== null ? "Edit education" : "Add education"}
                    </h3>
                    <button
                      type="button"
                      onClick={() => {
                        setShowEduForm(false);
                        setEditingEduIdx(null);
                      }}
                      className="text-[var(--text-secondary)] hover:text-white"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <input
                      type="text"
                      placeholder="Degree (e.g. B.Tech Computer Science) *"
                      value={eduForm.degree}
                      onChange={(e) => setEduForm({ ...eduForm, degree: e.target.value })}
                      className="jp-input py-2 text-sm"
                      required
                    />
                    <input
                      type="text"
                      placeholder="Institution *"
                      value={eduForm.institution}
                      onChange={(e) => setEduForm({ ...eduForm, institution: e.target.value })}
                      className="jp-input py-2 text-sm"
                      required
                    />
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 items-end">
                    <div>
                      <label className="block text-xs text-[var(--text-secondary)] mb-1">
                        Start date
                      </label>
                      <input
                        type="date"
                        value={eduForm.start_date}
                        onChange={(e) => setEduForm({ ...eduForm, start_date: e.target.value })}
                        className="jp-input py-2 text-sm"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[var(--text-secondary)] mb-1">
                        End / Expected graduation date
                      </label>
                      <input
                        type="date"
                        value={eduForm.end_date}
                        disabled={eduForm.is_current}
                        onChange={(e) => setEduForm({ ...eduForm, end_date: e.target.value })}
                        className="jp-input py-2 text-sm disabled:opacity-40"
                      />
                    </div>
                  </div>
                  <label className="flex items-center gap-2 text-xs text-[var(--text-secondary)] cursor-pointer">
                    <input
                      type="checkbox"
                      checked={eduForm.is_current}
                      onChange={(e) =>
                        setEduForm({ ...eduForm, is_current: e.target.checked, end_date: "" })
                      }
                      className="jp-checkbox"
                    />
                    Currently studying here
                  </label>
                  <textarea
                    rows={2}
                    placeholder="CGPA / coursework..."
                    value={eduForm.details}
                    onChange={(e) => setEduForm({ ...eduForm, details: e.target.value })}
                    className="jp-input py-2 text-sm"
                  />
                  <div className="flex gap-2">
                    <button type="submit" disabled={saving} className="jp-btn-primary py-2 px-4 text-sm">
                      {editingEduIdx !== null ? "Update education" : "Save education"}
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setShowEduForm(false);
                        setEditingEduIdx(null);
                      }}
                      className="jp-btn-secondary py-2 px-4 text-sm"
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              )}

              {educations.length === 0 ? (
                <div className="jp-card p-8 text-center text-sm text-[var(--text-secondary)]">
                  No education entries saved yet.
                </div>
              ) : (
                educations.map((edu, idx) => {
                  const dateLabel = formatDateRange(edu);
                  return (
                    <div key={edu.id || idx} className="jp-card p-6 border-[var(--border)] flex gap-5">
                      <div className="w-12 h-12 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-light)] flex items-center justify-center flex-shrink-0">
                        <GraduationCap className="w-6 h-6 text-[var(--accent-pink)]" />
                      </div>
                      <div className="flex-1">
                        <div className="flex justify-between items-start gap-2">
                          <div>
                            <h3 className="text-lg font-bold text-white">{edu.degree}</h3>
                            <p className="text-sm font-medium text-[var(--accent-pink)] mb-1">
                              {edu.institution}
                            </p>
                          </div>
                          <div className="flex items-center gap-2">
                            <button
                              onClick={() => openEditEducation(idx, edu)}
                              className="text-[var(--text-secondary)] hover:text-white cursor-pointer p-1"
                              title="Edit education"
                            >
                              <Edit3 className="w-4 h-4" />
                            </button>
                            <button
                              onClick={() => handleDeleteEducation(idx)}
                              className="text-[var(--text-secondary)] hover:text-red-400 cursor-pointer p-1"
                              title="Delete"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </div>
                        </div>
                        {dateLabel && (
                          <p className="text-xs text-[var(--text-muted)] mb-2 uppercase tracking-wider flex items-center gap-1.5">
                            <Calendar className="w-3.5 h-3.5" /> {dateLabel}
                          </p>
                        )}
                        {edu.details && (
                          <p className="text-sm text-[var(--text-secondary)]">{edu.details}</p>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          )}

          {/* ── Projects Tab (Auto-Fetch from GitHub + Manual Add/Edit) ─── */}
          {activeTab === "Projects" && (
            <div className="space-y-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-xl font-bold text-white">Projects</h2>
                <button
                  onClick={openAddProject}
                  className="jp-btn-secondary px-4 py-2 text-sm flex items-center gap-2"
                >
                  <Plus className="w-4 h-4" /> Add project
                </button>
              </div>

              {/* GitHub Auto-Fetch Bar */}
              <form
                onSubmit={handleImportGithub}
                className="jp-card p-4 flex flex-col sm:flex-row sm:items-center gap-3 border-[var(--border)]"
              >
                <div className="flex-1">
                  <label className="block text-xs font-semibold text-white mb-1">
                    Auto-fetch public projects from GitHub
                  </label>
                  <input
                    type="text"
                    value={githubInput}
                    onChange={(e) => setGithubInput(e.target.value)}
                    placeholder="https://github.com/your-username or username"
                    className="jp-input py-2 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  disabled={importingGithub}
                  className="jp-btn-primary py-2.5 px-4 text-sm sm:mt-5 whitespace-nowrap"
                >
                  <RefreshCw className={`w-4 h-4 ${importingGithub ? "animate-spin" : ""}`} />
                  {importingGithub ? "Fetching..." : "Import from GitHub"}
                </button>
              </form>

              {showProjForm && (
                <form onSubmit={handleSaveProject} className="jp-card p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-bold text-white">
                      {editingProjIdx !== null ? "Edit project" : "Add project"}
                    </h3>
                    <button
                      type="button"
                      onClick={() => {
                        setShowProjForm(false);
                        setEditingProjIdx(null);
                      }}
                      className="text-[var(--text-secondary)] hover:text-white"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                  <input
                    type="text"
                    placeholder="Project name *"
                    value={projForm.name}
                    onChange={(e) => setProjForm({ ...projForm, name: e.target.value })}
                    className="jp-input py-2 text-sm"
                    required
                  />
                  <textarea
                    rows={2}
                    placeholder="Short description..."
                    value={projForm.description}
                    onChange={(e) => setProjForm({ ...projForm, description: e.target.value })}
                    className="jp-input py-2 text-sm"
                  />
                  <input
                    type="text"
                    placeholder="Tech stack (comma-separated, e.g. Next.js, FastAPI, SQLite)"
                    value={projForm.tech}
                    onChange={(e) => setProjForm({ ...projForm, tech: e.target.value })}
                    className="jp-input py-2 text-sm"
                  />
                  <input
                    type="url"
                    placeholder="GitHub / Demo URL (optional)"
                    value={projForm.url}
                    onChange={(e) => setProjForm({ ...projForm, url: e.target.value })}
                    className="jp-input py-2 text-sm"
                  />
                  <div className="flex gap-2">
                    <button type="submit" disabled={saving} className="jp-btn-primary py-2 px-4 text-sm">
                      {editingProjIdx !== null ? "Update project" : "Save project"}
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setShowProjForm(false);
                        setEditingProjIdx(null);
                      }}
                      className="jp-btn-secondary py-2 px-4 text-sm"
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              )}

              {projects.length === 0 ? (
                <div className="jp-card p-8 text-center text-sm text-[var(--text-secondary)]">
                  No projects saved yet. Enter your GitHub link above to auto-fetch repositories or add one manually.
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {projects.map((proj, idx) => (
                    <div key={proj.id || idx} className="jp-card p-6 border-[var(--border)] space-y-3">
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex items-center gap-3 min-w-0">
                          <div className="w-10 h-10 rounded-lg bg-pink-500/10 flex items-center justify-center text-[var(--accent-pink)] shrink-0">
                            <Code className="w-5 h-5" />
                          </div>
                          <div className="min-w-0">
                            <h3 className="font-bold text-white text-lg truncate">{proj.name}</h3>
                            {proj.source === "github" && (
                              <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-[var(--accent-pink)]">
                                GitHub
                                {typeof proj.stars === "number" && (
                                  <span className="inline-flex items-center gap-0.5 text-[var(--text-secondary)] ml-1">
                                    &middot; <Star className="w-3 h-3" /> {proj.stars}
                                  </span>
                                )}
                              </span>
                            )}
                          </div>
                        </div>
                        <div className="flex items-center gap-1.5 shrink-0">
                          {proj.url && (
                            <a
                              href={proj.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-[var(--text-secondary)] hover:text-white p-1"
                              title="Open repository / demo"
                            >
                              <ExternalLink className="w-4 h-4" />
                            </a>
                          )}
                          <button
                            onClick={() => openEditProject(idx, proj)}
                            className="text-[var(--text-secondary)] hover:text-white cursor-pointer p-1"
                            title="Edit project"
                          >
                            <Edit3 className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleDeleteProject(idx)}
                            className="text-[var(--text-secondary)] hover:text-red-400 cursor-pointer p-1"
                            title="Delete"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </div>
                      {proj.description && (
                        <p className="text-sm text-[var(--text-secondary)] line-clamp-3">
                          {proj.description}
                        </p>
                      )}
                      {(proj.tech || []).length > 0 && (
                        <div className="flex flex-wrap gap-2">
                          {proj.tech.map((t: string) => (
                            <span
                              key={t}
                              className="text-xs px-2 py-1 rounded bg-[var(--bg-elevated)] text-[var(--text-secondary)] border border-[var(--border)]"
                            >
                              {t}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Preferences */}
          {activeTab === "Preferences" && (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-bold text-white">Job Preferences</h2>
                <button
                  onClick={() => setEditingPrefs((v) => !v)}
                  className="jp-btn-secondary px-4 py-2 text-sm flex items-center gap-2"
                >
                  <Edit3 className="w-4 h-4" /> {editingPrefs ? "Cancel" : "Edit preferences"}
                </button>
              </div>

              {editingPrefs ? (
                <form onSubmit={handleSavePrefs} className="jp-card p-6 space-y-4">
                  <div>
                    <label className="jp-label">Preferred Roles (comma-separated)</label>
                    <input
                      type="text"
                      value={prefsForm.preferred_roles}
                      onChange={(e) =>
                        setPrefsForm({ ...prefsForm, preferred_roles: e.target.value })
                      }
                      placeholder="Backend Developer, ML Engineer"
                      className="jp-input py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="jp-label">Preferred Locations (comma-separated)</label>
                    <input
                      type="text"
                      value={prefsForm.preferred_locations}
                      onChange={(e) =>
                        setPrefsForm({ ...prefsForm, preferred_locations: e.target.value })
                      }
                      placeholder="Bengaluru, Remote"
                      className="jp-input py-2 text-sm"
                    />
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    <div>
                      <label className="jp-label">Experience level</label>
                      <select
                        value={prefsForm.experience_level}
                        onChange={(e) =>
                          setPrefsForm({ ...prefsForm, experience_level: e.target.value })
                        }
                        className="jp-input py-2 text-sm"
                      >
                        <option value="fresher">Fresher</option>
                        <option value="junior">Junior</option>
                        <option value="mid">Mid</option>
                        <option value="senior">Senior</option>
                        <option value="lead">Lead</option>
                      </select>
                    </div>
                    <div>
                      <label className="jp-label">Work mode</label>
                      <select
                        value={prefsForm.remote_preference}
                        onChange={(e) =>
                          setPrefsForm({ ...prefsForm, remote_preference: e.target.value })
                        }
                        className="jp-input py-2 text-sm"
                      >
                        <option value="any">Any</option>
                        <option value="remote">Remote</option>
                        <option value="hybrid">Hybrid</option>
                        <option value="onsite">On-site</option>
                      </select>
                    </div>
                    <div>
                      <label className="jp-label">Employment type</label>
                      <select
                        value={prefsForm.employment_type}
                        onChange={(e) =>
                          setPrefsForm({ ...prefsForm, employment_type: e.target.value })
                        }
                        className="jp-input py-2 text-sm"
                      >
                        <option value="any">Any</option>
                        <option value="full-time">Full-time</option>
                        <option value="internship">Internship</option>
                        <option value="part-time">Part-time</option>
                        <option value="contract">Contract</option>
                      </select>
                    </div>
                  </div>
                  <button type="submit" disabled={saving} className="jp-btn-primary py-2.5 px-5 text-sm">
                    Save preferences
                  </button>
                </form>
              ) : (
                <div className="jp-card p-6 border-[var(--border)] space-y-6">
                  <div>
                    <h4 className="text-sm font-semibold text-white mb-2">Preferred Roles</h4>
                    {(prof?.preferred_roles || []).length > 0 ? (
                      <div className="flex flex-wrap gap-2">
                        {prof.preferred_roles.map((r: string) => (
                          <span
                            key={r}
                            className="text-sm px-3 py-1.5 rounded-full bg-[var(--accent-pink)]/10 text-[var(--accent-pink)] border border-[var(--accent-pink)]/20"
                          >
                            {r}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <p className="text-sm text-[var(--text-secondary)]">Not set yet</p>
                    )}
                  </div>
                  <div>
                    <h4 className="text-sm font-semibold text-white mb-2">Locations</h4>
                    <p className="text-sm text-[var(--text-secondary)]">
                      {(prof?.preferred_locations || []).join(", ") || "Not set yet"}
                    </p>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <div>
                      <h4 className="text-sm font-semibold text-white mb-1">Experience Level</h4>
                      <p className="text-sm text-[var(--text-secondary)] capitalize">
                        {prof?.experience_level || "Not set"}
                      </p>
                    </div>
                    <div>
                      <h4 className="text-sm font-semibold text-white mb-1">Work Mode</h4>
                      <p className="text-sm text-[var(--text-secondary)] capitalize">
                        {prof?.remote_preference || "Not set"}
                      </p>
                    </div>
                    <div>
                      <h4 className="text-sm font-semibold text-white mb-1">Job Type</h4>
                      <p className="text-sm text-[var(--text-secondary)] capitalize">
                        {prof?.employment_type || "Not set"}
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

"use client";
import React, { useCallback, useEffect, useRef, useState } from "react";
import { resumes as resumesApi } from "@/app/lib/api";
import {
  FileText,
  UploadCloud,
  Clock,
  CheckCircle2,
  Sparkles,
  Eye,
  Download,
  Trash2,
  Star,
  X,
  AlertCircle,
} from "lucide-react";

export default function ResumePage() {
  const [resumeList, setResumeList] = useState<any[]>([]);
  const [selectedResume, setSelectedResume] = useState<any | null>(null);
  const [previewResume, setPreviewResume] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [toast, setToast] = useState("");
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const loadResumes = useCallback(async () => {
    setLoading(true);
    try {
      const data = await resumesApi.list();
      const list = data || [];
      setResumeList(list);
      setSelectedResume((prev: any) => {
        if (prev && list.some((r: any) => r.id === prev.id)) {
          return list.find((r: any) => r.id === prev.id);
        }
        return list.find((r: any) => r.is_primary) || list[0] || null;
      });
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadResumes();
  }, [loadResumes]);

  const handleFileSelected = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const uploaded = await resumesApi.upload(file);
      setToast(`Uploaded and parsed ${uploaded.original_filename}`);
      await loadResumes();
      setSelectedResume(uploaded);
    } catch (err: any) {
      setToast(err.message || "Failed to upload resume");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleSetPrimary = async (id: string) => {
    try {
      await resumesApi.setPrimary(id);
      setToast("Primary resume updated.");
      await loadResumes();
    } catch (err: any) {
      setToast(err.message || "Could not update primary resume");
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await resumesApi.delete(id);
      setToast("Resume deleted.");
      await loadResumes();
    } catch (err: any) {
      setToast(err.message || "Failed to delete resume");
    }
  };

  const handleDownload = async (resume: any) => {
    try {
      await resumesApi.download(resume.id, resume.original_filename);
    } catch (err: any) {
      setToast(err.message || "Download failed");
    }
  };

  const score = selectedResume?.completeness_score ?? 0;
  const keywordsCount = selectedResume?.extracted_keywords?.length ?? 0;
  const skillsCount = selectedResume?.extracted_skills?.length ?? 0;
  const suggestions: string[] = selectedResume?.improvement_suggestions || [];

  const scoreLabel =
    score >= 80
      ? "Excellent"
      : score >= 60
      ? "Strong"
      : score >= 40
      ? "Fair"
      : selectedResume
      ? "Needs work"
      : "No resume";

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

      {/* Preview Modal */}
      {previewResume && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="jp-card max-w-2xl w-full max-h-[85vh] flex flex-col p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
              <div>
                <h3 className="text-lg font-bold text-white">
                  {previewResume.original_filename}
                </h3>
                <p className="text-xs text-[var(--text-secondary)]">
                  Status: {previewResume.parse_status} &middot;{" "}
                  {(previewResume.extracted_skills || []).length} skills detected
                </p>
              </div>
              <button
                onClick={() => setPreviewResume(null)}
                className="text-[var(--text-secondary)] hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            {(previewResume.extracted_skills || []).length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {previewResume.extracted_skills.map((skill: string) => (
                  <span key={skill} className="jp-badge-accent">
                    {skill}
                  </span>
                ))}
              </div>
            )}
            <div className="flex-1 overflow-y-auto bg-[var(--bg-input)] border border-[var(--border)] rounded-xl p-4 text-xs text-[var(--text-secondary)] whitespace-pre-wrap leading-relaxed">
              {previewResume.raw_text || "No extracted text stored for this resume."}
            </div>
          </div>
        </div>
      )}

      {/* Main content */}
      <div className="flex-1 animate-fade-in space-y-8">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div>
            <h1 className="text-3xl lg:text-4xl font-extrabold text-white tracking-tight mb-2">
              Resume workspace
            </h1>
            <p className="text-lg text-[var(--text-secondary)]">
              Upload real PDF or DOCX resumes to extract skills and power job matching.
            </p>
          </div>

          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx"
            className="hidden"
            onChange={handleFileSelected}
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="jp-btn-primary px-5 py-2.5 flex items-center justify-center gap-2"
          >
            <UploadCloud className="w-5 h-5" />
            {uploading ? "Uploading & Parsing..." : "Upload new (.pdf / .docx)"}
          </button>
        </div>

        {loading ? (
          <div className="space-y-4">
            {[1, 2].map((i) => (
              <div key={i} className="jp-skeleton h-28 w-full" />
            ))}
          </div>
        ) : resumeList.length === 0 ? (
          <div className="jp-card p-10 text-center space-y-3">
            <FileText className="w-10 h-10 text-[var(--text-muted)] mx-auto" />
            <p className="text-lg font-semibold text-white">No resumes uploaded yet</p>
            <p className="text-sm text-[var(--text-secondary)] max-w-md mx-auto">
              Upload your PDF or DOCX resume to store it in the database and extract skills automatically.
            </p>
            <button
              onClick={() => fileInputRef.current?.click()}
              className="jp-btn-primary px-5 py-2.5 text-sm inline-flex"
            >
              <UploadCloud className="w-4 h-4" /> Upload resume
            </button>
          </div>
        ) : (
          <div className="space-y-4">
            {resumeList.map((resume) => {
              const isSelected = selectedResume?.id === resume.id;
              return (
                <div
                  key={resume.id}
                  onClick={() => setSelectedResume(resume)}
                  className={`jp-card p-6 flex flex-col md:flex-row gap-6 md:items-center relative jp-card-hover group cursor-pointer ${
                    isSelected ? "border-[var(--accent-pink)]/50" : "border-[var(--border)]"
                  }`}
                >
                  <div
                    className={`w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0 ${
                      resume.is_primary
                        ? "bg-gradient-to-br from-[var(--accent-pink)] to-[var(--accent-coral)] text-white shadow-lg"
                        : "bg-[var(--bg-elevated)] border border-[var(--border)] text-[var(--text-secondary)]"
                    }`}
                  >
                    <FileText className="w-6 h-6" />
                  </div>

                  <div className="flex-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2 mb-2">
                      <h3 className="text-lg font-bold text-white truncate">
                        {resume.original_filename}
                      </h3>
                      {resume.is_primary && (
                        <span className="bg-white/10 text-white text-[10px] font-bold px-2 py-0.5 rounded-sm uppercase tracking-wider">
                          Primary
                        </span>
                      )}
                      <span className="jp-badge text-[10px] capitalize">
                        {resume.parse_status}
                      </span>
                    </div>
                    <div className="flex flex-wrap items-center gap-4 text-xs text-[var(--text-secondary)]">
                      <span className="flex items-center gap-1.5">
                        <Clock className="w-3.5 h-3.5" />
                        Uploaded {new Date(resume.created_at).toLocaleDateString()}
                      </span>
                      <span>{Math.max(1, Math.round((resume.file_size || 0) / 1024))} KB</span>
                      <span>{(resume.extracted_skills || []).length} skills detected</span>
                    </div>
                  </div>

                  <div
                    className="flex items-center gap-2"
                    onClick={(e) => e.stopPropagation()}
                  >
                    {!resume.is_primary && (
                      <button
                        onClick={() => handleSetPrimary(resume.id)}
                        title="Set as primary resume"
                        className="w-10 h-10 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border)] flex items-center justify-center text-[var(--text-secondary)] hover:text-[var(--accent-orange)] transition-colors cursor-pointer"
                      >
                        <Star className="w-4 h-4" />
                      </button>
                    )}
                    <button
                      onClick={() => setPreviewResume(resume)}
                      title="Preview extracted text & skills"
                      className="w-10 h-10 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border)] flex items-center justify-center text-[var(--text-secondary)] hover:text-white transition-colors cursor-pointer"
                    >
                      <Eye className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => handleDownload(resume)}
                      title="Download file"
                      className="w-10 h-10 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border)] flex items-center justify-center text-[var(--text-secondary)] hover:text-white transition-colors cursor-pointer"
                    >
                      <Download className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => handleDelete(resume.id)}
                      title="Delete resume"
                      className="w-10 h-10 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border)] flex items-center justify-center text-[var(--text-secondary)] hover:text-red-400 transition-colors cursor-pointer"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Right Column - Real Resume Analytics */}
      <div className="w-full lg:w-[320px] xl:w-[360px] flex-shrink-0 space-y-6">
        <div className="jp-card p-6">
          <h2 className="text-lg font-bold text-white mb-6">Resume analytics</h2>

          <div className="flex flex-col items-center justify-center mb-6 relative">
            <div className="relative w-40 h-40 flex items-center justify-center mb-4">
              <svg className="w-full h-full -rotate-90" viewBox="0 0 36 36">
                <circle
                  cx="18"
                  cy="18"
                  r="16"
                  fill="none"
                  strokeWidth="2.5"
                  className="progress-ring-bg"
                />
                <circle
                  cx="18"
                  cy="18"
                  r="16"
                  fill="none"
                  strokeWidth="2.5"
                  stroke="url(#accent-gradient)"
                  strokeDasharray="100 100"
                  strokeDashoffset={100 - score}
                  strokeLinecap="round"
                />
              </svg>
              <div className="absolute flex flex-col items-center justify-center text-center">
                <span className="text-4xl font-extrabold text-white leading-none tracking-tighter">
                  {score}
                </span>
                <span className="text-xs font-medium text-[var(--text-secondary)] mt-1 uppercase tracking-widest">
                  / 100
                </span>
              </div>
            </div>
            <h3 className="text-lg font-bold text-white text-center">{scoreLabel}</h3>
            <p className="text-xs text-[var(--text-secondary)] text-center mt-1 truncate max-w-full">
              {selectedResume
                ? selectedResume.original_filename
                : "Upload a resume to calculate score"}
            </p>
          </div>

          <div className="space-y-3 mb-6">
            <div className="bg-[var(--bg-elevated)] p-4 rounded-xl border border-[var(--border)] flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-emerald-500/10 flex items-center justify-center">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                </div>
                <span className="text-sm font-medium text-white">Skills extracted</span>
              </div>
              <span className="text-lg font-bold text-white">{skillsCount}</span>
            </div>

            <div className="bg-[var(--bg-elevated)] p-4 rounded-xl border border-[var(--border)] flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-[var(--accent-pink)]/10 flex items-center justify-center">
                  <Sparkles className="w-4 h-4 text-[var(--accent-pink)]" />
                </div>
                <span className="text-sm font-medium text-white">Keywords detected</span>
              </div>
              <span className="text-lg font-bold text-white">{keywordsCount}</span>
            </div>
          </div>

          {suggestions.length > 0 && (
            <div className="pt-4 border-t border-[var(--border)] space-y-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
                Improvement suggestions
              </h4>
              <ul className="space-y-2">
                {suggestions.map((s, idx) => (
                  <li
                    key={idx}
                    className="text-xs text-[var(--text-secondary)] flex items-start gap-2"
                  >
                    <AlertCircle className="w-3.5 h-3.5 text-[var(--accent-orange)] shrink-0 mt-0.5" />
                    <span>{s}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

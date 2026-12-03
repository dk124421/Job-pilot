"use client";
import React, { useEffect, useState } from "react";
import Link from "next/link";
import { recommendations } from "@/app/lib/api";
import {
  Star,
  RefreshCw,
  Building2,
  MapPin,
  Target,
  XCircle,
  Sparkles,
} from "lucide-react";

export default function RecommendationsPage() {
  const [recs, setRecs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [toast, setToast] = useState("");

  const loadRecs = async () => {
    setLoading(true);
    try {
      const data = await recommendations.list(20);
      setRecs(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRecs();
  }, []);

  const generate = async () => {
    setGenerating(true);
    try {
      const res = await recommendations.generate();
      setToast(res.message);
      await loadRecs();
    } catch (e: any) {
      setToast(e.message || "Failed to generate recommendations");
    } finally {
      setGenerating(false);
    }
  };

  const dismiss = async (id: string) => {
    try {
      await recommendations.dismiss(id);
      setRecs((prev) => prev.filter((r) => r.recommendation_id !== id));
    } catch (e) {
      console.error(e);
    }
  };

  const scoreColor = (score: number) =>
    score >= 80 ? "text-emerald-400" : score >= 60 ? "text-amber-400" : "text-zinc-400";

  return (
    <div className="max-w-5xl mx-auto space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Star className="w-6 h-6 text-amber-400" /> For You
          </h1>
          <p className="text-sm text-zinc-500 mt-1">AI-powered personalized job recommendations</p>
        </div>
        <button
          onClick={generate}
          disabled={generating}
          className="btn-primary flex items-center gap-2"
        >
          <RefreshCw className={`w-4 h-4 ${generating ? "animate-spin" : ""}`} />
          {generating ? "Generating..." : "Generate"}
        </button>
      </div>

      {loading ? (
        <div className="space-y-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="glass-card p-5 flex items-center gap-5">
              <div className="skeleton h-14 w-14 rounded-xl" />
              <div className="flex-1 space-y-2">
                <div className="skeleton h-4 w-64" />
                <div className="skeleton h-3 w-48" />
              </div>
            </div>
          ))}
        </div>
      ) : recs.length === 0 ? (
        <div className="text-center py-20">
          <Sparkles className="w-14 h-14 text-zinc-700 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-zinc-400">No recommendations yet</h3>
          <p className="text-sm text-zinc-600 mt-1 max-w-md mx-auto">
            Complete your profile with skills and preferences, then click &quot;Generate&quot; to get
            AI-personalized job recommendations.
          </p>
          <div className="flex gap-3 justify-center mt-6">
            <Link href="/dashboard/profile" className="btn-secondary">Complete Profile</Link>
            <button onClick={generate} disabled={generating} className="btn-primary">
              Generate Now
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          {recs.map((rec) => (
            <div key={rec.recommendation_id} className="glass-card p-5 flex items-start gap-4 group">
              {/* Score */}
              <div className="w-14 h-14 rounded-xl bg-white/[0.03] flex flex-col items-center justify-center flex-shrink-0">
                <span className={`text-lg font-bold ${scoreColor(rec.score)}`}>
                  {Math.round(rec.score)}
                </span>
                <span className="text-[9px] text-zinc-600">match</span>
              </div>

              {/* Content */}
              <Link href={`/dashboard/jobs/${rec.job.id}`} className="flex-1 min-w-0">
                <h3 className="text-sm font-semibold text-white hover:text-indigo-300 transition-colors truncate">
                  {rec.job.title}
                </h3>
                <p className="text-xs text-zinc-500 flex items-center gap-2 mt-0.5">
                  <Building2 className="w-3 h-3" /> {rec.job.company}
                  {rec.job.location && (
                    <>
                      <MapPin className="w-3 h-3 ml-1" /> {rec.job.location}
                    </>
                  )}
                </p>
                {rec.reason && (
                  <p className="text-xs text-zinc-500 mt-2 line-clamp-2">{rec.reason}</p>
                )}
                {rec.matched_skills?.length > 0 && (
                  <div className="flex flex-wrap gap-1 mt-2">
                    {rec.matched_skills.slice(0, 5).map((s: string) => (
                      <span key={s} className="badge badge-success text-[10px]">{s}</span>
                    ))}
                  </div>
                )}
              </Link>

              {/* Dismiss */}
              <button
                onClick={() => dismiss(rec.recommendation_id)}
                className="p-1.5 rounded-lg text-zinc-600 hover:text-red-400 hover:bg-red-500/10 transition-colors opacity-0 group-hover:opacity-100"
                title="Dismiss"
              >
                <XCircle className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      )}

      {toast && (
        <div className="toast">
          {toast}
          <button onClick={() => setToast("")} className="ml-3 text-zinc-500 hover:text-white">×</button>
        </div>
      )}
    </div>
  );
}

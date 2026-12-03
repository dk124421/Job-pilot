"use client";
import React from "react";
import Link from "next/link";
import Image from "next/image";
import { useAuth } from "@/app/lib/auth-context";
import { ArrowRight, Target, Brain, Shield, BarChart3 } from "lucide-react";

export default function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen flex flex-col">
      {/* Navbar */}
      <nav className="flex items-center justify-between px-6 lg:px-12 py-4 border-b border-white/[0.06]">
        <Link href="/" className="flex items-center gap-2.5">
          <Image
            src="/jobpilot-icon.svg"
            alt="JobPilot AI Logo"
            width={36}
            height={40}
            className="w-9 h-10 object-contain"
            priority
          />
          <span className="text-lg font-bold text-white tracking-tight">JobPilot AI</span>
        </Link>
        <div className="flex items-center gap-3">
          {user ? (
            <Link href="/dashboard" className="btn-primary flex items-center gap-2">
              Dashboard <ArrowRight className="w-4 h-4" />
            </Link>
          ) : (
            <>
              <Link href="/login" className="btn-ghost">
                Sign In
              </Link>
              <Link href="/register" className="btn-primary">
                Get Started
              </Link>
            </>
          )}
        </div>
      </nav>

      {/* Hero */}
      <section className="flex-1 flex flex-col items-center justify-center text-center px-6 py-20 lg:py-32 relative overflow-hidden">
        {/* Gradient orbs */}
        <div className="absolute top-1/4 -left-32 w-96 h-96 bg-indigo-600/10 rounded-full blur-[120px] pointer-events-none" />
        <div className="absolute bottom-1/4 -right-32 w-96 h-96 bg-cyan-500/10 rounded-full blur-[120px] pointer-events-none" />

        <div className="badge badge-primary mb-6 text-sm px-4 py-2">
          🚀 AI-Powered Career Intelligence
        </div>

        <h1 className="text-4xl lg:text-6xl font-extrabold tracking-tight max-w-3xl leading-tight">
          Your <span className="gradient-text">AI Career</span>
          <br />
          Co-Pilot
        </h1>

        <p className="mt-6 text-lg lg:text-xl text-zinc-400 max-w-2xl leading-relaxed">
          Smart job matching, intelligent resume analysis, and personalized
          recommendations — all powered by AI to accelerate your career.
        </p>

        <div className="flex flex-col sm:flex-row gap-4 mt-10">
          <Link
            href={user ? "/dashboard" : "/register"}
            className="btn-primary text-base px-8 py-3 flex items-center gap-2"
          >
            Start Free <ArrowRight className="w-4 h-4" />
          </Link>
          <Link href="/discovery" className="btn-secondary text-base px-8 py-3">
            Job Discovery
          </Link>
        </div>

        {/* Feature cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mt-20 max-w-5xl w-full">
          {[
            {
              icon: Brain,
              title: "AI Matching",
              desc: "Multi-signal compatibility scoring with explainable breakdowns",
              color: "from-indigo-500/20 to-indigo-500/5",
            },
            {
              icon: Target,
              title: "Smart Search",
              desc: "Hybrid keyword + semantic search across aggregated listings",
              color: "from-cyan-500/20 to-cyan-500/5",
            },
            {
              icon: BarChart3,
              title: "Resume Analysis",
              desc: "Automated skill extraction, scoring, and improvement suggestions",
              color: "from-emerald-500/20 to-emerald-500/5",
            },
            {
              icon: Shield,
              title: "Track Progress",
              desc: "Application pipeline management with analytics dashboard",
              color: "from-amber-500/20 to-amber-500/5",
            },
          ].map((f) => (
            <div
              key={f.title}
              className="glass-card p-5 text-left group cursor-default"
            >
              <div
                className={`w-10 h-10 rounded-xl bg-gradient-to-br ${f.color} flex items-center justify-center mb-4`}
              >
                <f.icon className="w-5 h-5 text-white/80" />
              </div>
              <h3 className="text-sm font-semibold text-white mb-1">{f.title}</h3>
              <p className="text-xs text-zinc-500 leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className="text-center py-6 text-xs text-zinc-600 border-t border-white/[0.04]">
        © {new Date().getFullYear()} JobPilot AI — Built for developers, by developers.
      </footer>
    </div>
  );
}

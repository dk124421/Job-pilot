"use client";
import React, { useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { useAuth } from "@/app/lib/auth-context";
import { Eye, EyeOff, ArrowRight } from "lucide-react";

export default function RegisterPage() {
  const { register, user, loading: authLoading } = useAuth();
  const router = useRouter();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [agreeTerms, setAgreeTerms] = useState(false);

  useEffect(() => {
    if (!authLoading && user) {
      router.replace("/dashboard");
    }
  }, [authLoading, user, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!agreeTerms) {
      setError("Please agree to the Terms and Privacy Policy");
      return;
    }
    setError("");
    setLoading(true);
    try {
      await register(email, password, fullName);
      router.replace("/dashboard");
    } catch (err: any) {
      setError(err.message || "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  if (authLoading || user) {
    return (
      <div className="min-h-screen bg-[var(--bg-body)] flex items-center justify-center p-6">
        <div className="flex flex-col items-center gap-3">
          <Image src="/jobpilot-icon.svg" alt="JobPilot Logo" width={40} height={44} className="w-10 h-11 object-contain animate-pulse" />
          <p className="text-sm text-[var(--text-secondary)]">
            {user ? "Redirecting to dashboard..." : "Checking session..."}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-[var(--bg-body)]">
      {/* Left side (branding) */}
      <div className="relative hidden lg:flex flex-col justify-center flex-1 p-12 overflow-hidden">
        {/* Decorative glows */}
        <div className="absolute top-1/4 -right-1/4 w-[600px] h-[600px] bg-[var(--accent-orange)] opacity-[0.03] rounded-full blur-[100px] pointer-events-none" />
        <div className="absolute bottom-0 -left-1/4 w-[800px] h-[800px] bg-[var(--accent-pink)] opacity-[0.03] rounded-full blur-[120px] pointer-events-none" />

        <div className="relative z-10 max-w-lg mx-auto w-full">
          <div className="flex items-center gap-3 mb-16">
            <Image src="/jobpilot-logo.svg" alt="JobPilot Logo" width={140} height={49} className="w-36 h-auto object-contain" priority />
          </div>

          <h1 className="text-5xl lg:text-7xl font-extrabold text-white tracking-tight leading-[1.1] mb-6">
            Start building
            <br />
            <span className="gradient-text">your career path.</span>
          </h1>

          <p className="text-xl text-[var(--text-secondary)] leading-relaxed max-w-md">
            Find the right opportunities, faster. JobPilot helps you discover roles that fit your skills, goals, and next step.
          </p>
        </div>
      </div>

      {/* Right side (form) */}
      <div className="flex-1 flex items-center justify-center p-6 lg:p-12 relative z-10">
        <div className="jp-card w-full max-w-[480px] p-8 lg:p-10 animate-fade-in shadow-2xl shadow-black/50">
          
          {/* Tabs */}
          <div className="flex w-full border-b border-[var(--border-light)] mb-10">
            <Link href="/login" className="flex-1 text-center py-4 text-sm font-semibold text-[var(--text-secondary)] hover:text-white transition-colors">
              Log in
            </Link>
            <Link href="/register" className="flex-1 text-center py-4 text-sm font-semibold text-white relative">
              Create account
              <div className="absolute bottom-[-1px] left-0 w-full h-[2px] bg-gradient-to-r from-[var(--accent-pink)] to-[var(--accent-orange)]" />
            </Link>
          </div>

          <h2 className="text-3xl font-bold text-white mb-8">Create your account</h2>

          {error && (
            <div className="mb-6 p-4 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label className="jp-label">Full name</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
                  <svg className="h-5 w-5 text-[var(--text-muted)]" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                  </svg>
                </div>
                <input
                  type="text"
                  className="jp-input pl-11"
                  placeholder="Your full name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                />
              </div>
            </div>

            <div>
              <label className="jp-label">Email address</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
                  <svg className="h-5 w-5 text-[var(--text-muted)]" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                  </svg>
                </div>
                <input
                  type="email"
                  className="jp-input pl-11"
                  placeholder="you@company.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>
            </div>

            <div>
              <label className="jp-label">Password</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
                  <svg className="h-5 w-5 text-[var(--text-muted)]" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                  </svg>
                </div>
                <input
                  type={showPassword ? "text" : "password"}
                  className="jp-input pl-11 pr-11"
                  placeholder="Create a password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  minLength={8}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-4 top-1/2 -translate-y-1/2 text-[var(--text-muted)] hover:text-white transition-colors"
                >
                  {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                </button>
              </div>
            </div>

            <div className="flex items-center">
              <label className="flex items-center gap-2 text-sm text-[var(--text-primary)] cursor-pointer">
                <input 
                  type="checkbox" 
                  className="jp-checkbox"
                  checked={agreeTerms}
                  onChange={(e) => setAgreeTerms(e.target.checked)}
                />
                I agree to the <Link href="#" className="underline decoration-[var(--text-muted)] hover:text-white transition-colors">Terms</Link> and <Link href="#" className="underline decoration-[var(--text-muted)] hover:text-white transition-colors">Privacy Policy</Link>
              </label>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="jp-btn-primary w-full py-3.5 text-base mt-2"
            >
              {loading ? "Creating account..." : (
                <>
                  Create account <ArrowRight className="w-5 h-5" />
                </>
              )}
            </button>
          </form>

          <div className="mt-8 mb-6 flex items-center justify-center">
            <div className="h-[1px] flex-1 bg-[var(--border-light)]" />
            <span className="px-4 text-xs text-[var(--text-secondary)]">or continue with</span>
            <div className="h-[1px] flex-1 bg-[var(--border-light)]" />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <button type="button" className="jp-btn-secondary w-full py-3">
              <svg className="w-5 h-5" viewBox="0 0 24 24">
                <path fill="currentColor" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                <path fill="currentColor" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                <path fill="currentColor" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
                <path fill="currentColor" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
              </svg>
              Google
            </button>
            <button type="button" className="jp-btn-secondary w-full py-3">
              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
                <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/>
              </svg>
              LinkedIn
            </button>
          </div>

          <p className="mt-8 text-center text-sm text-[var(--text-secondary)]">
            Already have an account?{" "}
            <Link href="/login" className="text-white hover:underline underline-offset-4 decoration-[var(--text-secondary)] transition-all">
              Log in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}

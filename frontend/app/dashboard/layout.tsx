"use client";
import React, { useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/app/lib/auth-context";
import { isLoggedIn } from "@/app/lib/api";
import {
  LayoutDashboard,
  Briefcase,
  Bookmark,
  FileText,
  User,
  LogOut,
  Menu,
  X,
  Compass
} from "lucide-react";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/discovery", label: "Job Discovery", icon: Compass },
  { href: "/dashboard/applications", label: "Applications", icon: Briefcase },
  { href: "/dashboard/saved", label: "Saved jobs", icon: Bookmark },
  { href: "/dashboard/resumes", label: "Resume", icon: FileText },
  { href: "/dashboard/profile", label: "Profile", icon: User },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const isProtectedRoute = pathname === "/dashboard" || pathname.startsWith("/dashboard/");

  useEffect(() => {
    if (isProtectedRoute && !loading && (!user || !isLoggedIn())) {
      router.replace("/login");
    }
  }, [isProtectedRoute, loading, user, router]);

  if (isProtectedRoute && (loading || !user)) {
    return (
      <div className="min-h-screen bg-[var(--bg-body)] flex items-center justify-center p-6">
        <div className="flex flex-col items-center gap-3 text-center">
          <Image src="/jobpilot-icon.svg" alt="JobPilot Logo" width={40} height={44} className="w-10 h-11 object-contain animate-pulse" />
          <p className="text-sm text-[var(--text-secondary)]">
            {loading ? "Checking your session..." : "Redirecting to login..."}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[var(--bg-body)] flex">
      {/* Global SVG Gradients for Progress Rings */}
      <svg width="0" height="0" className="absolute pointer-events-none">
        <defs>
          <linearGradient id="accent-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="var(--accent-pink)" />
            <stop offset="50%" stopColor="var(--accent-coral)" />
            <stop offset="100%" stopColor="var(--accent-orange)" />
          </linearGradient>
        </defs>
      </svg>

      {/* Sidebar overlay on mobile */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 lg:hidden backdrop-blur-sm"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 z-50 h-screen w-[260px] bg-[var(--bg-sidebar)] border-r border-[var(--border)] transition-transform duration-300 flex flex-col ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        <button
          className="absolute top-4 right-4 lg:hidden p-1 text-[var(--text-secondary)] hover:text-white"
          onClick={() => setSidebarOpen(false)}
        >
          <X className="w-5 h-5" />
        </button>

        {/* Logo */}
        <div className="flex items-center gap-3 px-6 pt-6 pb-6">
          <Image src="/jobpilot-logo.svg" alt="JobPilot Logo" width={140} height={49} className="w-36 h-auto object-contain" priority />
        </div>

        {/* Nav */}
        <nav className="flex-1 px-4 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const isActive =
              pathname === item.href ||
              (item.href !== "/dashboard" && pathname.startsWith(item.href));
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`jp-sidebar-link ${isActive ? "active" : ""}`}
                onClick={() => setSidebarOpen(false)}
              >
                <item.icon className="w-5 h-5" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        {/* Bottom Auth Action */}
        <div className="p-4 border-t border-[var(--border)]">
          {user ? (
            <button
              type="button"
              onClick={() => {
                setSidebarOpen(false);
                logout();
              }}
              className="jp-sidebar-link w-full text-left cursor-pointer"
            >
              <LogOut className="w-5 h-5" />
              Sign out
            </button>
          ) : (
            <Link
              href="/login"
              className="jp-sidebar-link"
              onClick={() => setSidebarOpen(false)}
            >
              <User className="w-5 h-5" />
              Log in
            </Link>
          )}
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 max-w-full">
        {/* Mobile top bar (hamburger + logo only) */}
        <div className="flex items-center gap-3 lg:hidden px-6 py-3 bg-[var(--bg-body)] sticky top-0 z-30">
          <button
            onClick={() => setSidebarOpen(true)}
            className="p-2 -ml-2 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--bg-card)] hover:text-white transition-colors"
          >
            <Menu className="w-6 h-6" />
          </button>
          <Image src="/jobpilot-logo.svg" alt="JobPilot Logo" width={112} height={40} className="w-28 h-auto object-contain" />
        </div>

        <main className="flex-1 px-6 lg:px-10 pt-2 lg:pt-5 pb-6 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}

"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import { Compass, LayoutDashboard, LogOut, Menu, Sparkles, X } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { getInitials } from "@/lib/format";
import { useToast } from "./Toast";

export default function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const { user, isAuthenticated, isCreator, logout, loading } = useAuth();
  const toast = useToast();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    setMobileOpen(false);
    toast.info("Signed out safely.");
    router.push("/");
  };

  const navLinkClass = (active) =>
    `inline-flex items-center gap-1.5 rounded-full px-3.5 py-2 text-sm font-medium transition-colors ${
      active
        ? "bg-sage-50 text-sage-800"
        : "text-ink-muted hover:bg-sand/40 hover:text-ink"
    }`;

  return (
    <header className="sticky top-0 z-40 border-b border-sand/80 bg-ivory/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
        <Link
          href="/"
          className="flex items-center gap-2.5 text-sage-800 transition hover:opacity-85"
          onClick={() => setMobileOpen(false)}
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-sage-700 text-ivory shadow-sm">
            <Sparkles className="h-4 w-4" />
          </span>
          <div className="leading-tight">
            <span className="font-serif text-xl font-semibold tracking-tight text-ink">
              Ahoum
            </span>
            <span className="hidden text-[10px] font-medium uppercase tracking-[0.2em] text-clay-500 sm:block">
              Sessions Marketplace
            </span>
          </div>
        </Link>

        {/* Desktop Nav */}
        <nav className="hidden items-center gap-2 md:flex">
          <Link href="/" className={navLinkClass(pathname === "/")}>
            <Compass className="h-4 w-4" />
            Explore
          </Link>
          {isAuthenticated && (
            <Link
              href="/dashboard/"
              className={navLinkClass(pathname?.startsWith("/dashboard"))}
            >
              <LayoutDashboard className="h-4 w-4" />
              My Dashboard
            </Link>
          )}
          {isCreator && (
            <Link
              href="/creator/"
              className={navLinkClass(pathname?.startsWith("/creator"))}
            >
              <Sparkles className="h-4 w-4" />
              Creator Studio
            </Link>
          )}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          {loading ? (
            <div className="h-9 w-24 animate-pulse rounded-full bg-sand/60" />
          ) : isAuthenticated ? (
            <>
              <Link
                href="/dashboard/"
                className="flex items-center gap-2.5 rounded-full border border-sand bg-white py-1 pl-1 pr-3 text-sm transition hover:border-sage-500"
              >
                {user?.avatar ? (
                  <img
                    src={user.avatar}
                    alt={user.name || "Avatar"}
                    className="h-7 w-7 rounded-full object-cover"
                  />
                ) : (
                  <span className="flex h-7 w-7 items-center justify-center rounded-full bg-sage-100 text-xs font-semibold text-sage-800">
                    {getInitials(user?.name, user?.email)}
                  </span>
                )}
                <span className="max-w-[120px] truncate font-medium text-ink">
                  {user?.name || "Profile"}
                </span>
                <span className="rounded-full bg-clay-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-clay-600">
                  {user?.role === "CREATOR" ? "Creator" : "Seeker"}
                </span>
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-sand bg-white text-ink-muted transition hover:border-red-200 hover:bg-red-50 hover:text-red-700"
                title="Sign out"
                aria-label="Sign out"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </>
          ) : (
            <Link href="/auth/" className="btn-primary">
              Sign in with Google
            </Link>
          )}
        </div>

        {/* Mobile menu button */}
        <button
          type="button"
          className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-sand bg-white text-ink md:hidden"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-label="Toggle navigation menu"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Mobile Nav */}
      {mobileOpen && (
        <div className="border-t border-sand bg-ivory px-4 py-4 md:hidden">
          <div className="flex flex-col gap-2">
            <Link
              href="/"
              onClick={() => setMobileOpen(false)}
              className="rounded-xl px-3 py-2.5 text-sm font-medium text-ink hover:bg-sand/40"
            >
              Explore Sessions
            </Link>
            {isAuthenticated ? (
              <>
                <Link
                  href="/dashboard/"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-xl px-3 py-2.5 text-sm font-medium text-ink hover:bg-sand/40"
                >
                  My Dashboard & Profile
                </Link>
                {isCreator && (
                  <Link
                    href="/creator/"
                    onClick={() => setMobileOpen(false)}
                    className="rounded-xl px-3 py-2.5 text-sm font-medium text-ink hover:bg-sand/40"
                  >
                    Creator Studio
                  </Link>
                )}
                <button
                  type="button"
                  onClick={handleLogout}
                  className="mt-2 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2.5 text-sm font-medium text-red-700"
                >
                  <LogOut className="h-4 w-4" />
                  Sign out
                </button>
              </>
            ) : (
              <Link
                href="/auth/"
                onClick={() => setMobileOpen(false)}
                className="btn-primary mt-2 w-full"
              >
                Sign in with Google
              </Link>
            )}
          </div>
        </div>
      )}
    </header>
  );
}

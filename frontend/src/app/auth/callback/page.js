"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Compass, Sparkles } from "lucide-react";
import { useToast } from "@/components/Toast";
import { apiRequest, refreshAccessToken } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function AuthCallbackPage() {
  const router = useRouter();
  const toast = useToast();
  const { applyAuthSession } = useAuth();
  const [needsOnboarding, setNeedsOnboarding] = useState(false);
  const [selecting, setSelecting] = useState(false);
  const [statusMessage, setStatusMessage] = useState("Completing secure sign-in...");

  useEffect(() => {
    let active = true;

    const finishAuth = async () => {
      const data = await refreshAccessToken();
      if (!active) return;

      if (!data?.user) {
        setStatusMessage("Could not verify your session. Redirecting to sign in...");
        setTimeout(() => router.replace("/auth/?error=invalid_state"), 1000);
        return;
      }

      applyAuthSession(data.access, data.user);

      if (!data.user.role_selected) {
        setNeedsOnboarding(true);
        return;
      }

      const nextPath =
        typeof window !== "undefined" ? sessionStorage.getItem("ahoum_post_auth_next") : null;
      if (nextPath) {
        sessionStorage.removeItem("ahoum_post_auth_next");
        router.replace(nextPath);
      } else {
        router.replace(data.user.role === "CREATOR" ? "/creator/" : "/dashboard/");
      }
    };

    finishAuth();
    return () => {
      active = false;
    };
  }, [applyAuthSession, router]);

  const handleSelectRole = async (role) => {
    setSelecting(true);
    try {
      const data = await apiRequest("/auth/onboarding/role/", {
        method: "POST",
        body: { role },
      });
      applyAuthSession(data.access, data.user);
      toast.success(
        role === "CREATOR"
          ? "Welcome to Creator Studio! You can now publish sessions."
          : "Welcome! Explore and book your first session."
      );
      const nextPath =
        typeof window !== "undefined" ? sessionStorage.getItem("ahoum_post_auth_next") : null;
      if (nextPath) {
        sessionStorage.removeItem("ahoum_post_auth_next");
        router.replace(nextPath);
      } else {
        router.replace(role === "CREATOR" ? "/creator/" : "/dashboard/");
      }
    } catch (err) {
      toast.error(err.message || "Could not save your role.");
    } finally {
      setSelecting(false);
    }
  };

  if (needsOnboarding) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 sm:px-6">
        <div className="text-center">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-clay-500">
            One-time setup
          </p>
          <h1 className="mt-2 font-serif text-4xl font-semibold text-ink sm:text-5xl">
            How will you use Ahoum?
          </h1>
          <p className="mt-2 text-sm text-ink-muted">
            Seekers can always upgrade to become a Creator later from their Profile.
          </p>
        </div>

        <div className="mt-10 grid gap-5 sm:grid-cols-2">
          <button
            type="button"
            disabled={selecting}
            onClick={() => handleSelectRole("USER")}
            className="card group flex flex-col items-start p-7 text-left transition hover:-translate-y-0.5 hover:border-sage-700 hover:shadow-soft"
          >
            <span className="flex h-12 w-12 items-center justify-center rounded-full bg-sage-50 text-sage-700 transition group-hover:bg-sage-700 group-hover:text-ivory">
              <Compass className="h-6 w-6" />
            </span>
            <h2 className="mt-5 font-serif text-3xl font-semibold text-ink">Seeker (User)</h2>
            <p className="mt-2 text-sm leading-relaxed text-ink-muted">
              Browse live meditation, breathwork, and coaching sessions, book seats, and track
              your journey.
            </p>
          </button>

          <button
            type="button"
            disabled={selecting}
            onClick={() => handleSelectRole("CREATOR")}
            className="card group flex flex-col items-start p-7 text-left transition hover:-translate-y-0.5 hover:border-clay-500 hover:shadow-soft"
          >
            <span className="flex h-12 w-12 items-center justify-center rounded-full bg-clay-50 text-clay-600 transition group-hover:bg-clay-500 group-hover:text-white">
              <Sparkles className="h-6 w-6" />
            </span>
            <h2 className="mt-5 font-serif text-3xl font-semibold text-ink">
              Facilitator (Creator)
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-ink-muted">
              Host sessions, upload cover art, track bookings and revenue analytics, and attend
              other guides&apos; sessions too.
            </p>
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto flex min-h-[60vh] max-w-md flex-col items-center justify-center px-4 text-center">
      <div className="h-10 w-10 animate-spin rounded-full border-2 border-sage-700 border-t-transparent" />
      <p className="mt-4 text-sm font-medium text-ink-muted">{statusMessage}</p>
    </div>
  );
}

"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect } from "react";
import { AlertCircle, Lock, ShieldCheck, Sparkles } from "lucide-react";
import { API_BASE } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

const ERROR_MESSAGES = {
  oauth_not_configured:
    "Google OAuth Client ID and Secret are not configured yet. Add GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET to .env and restart Docker Compose.",
  invalid_state: "Login session expired or state mismatch. Please try signing in again.",
  google_access_denied: "Google sign-in was cancelled. You can try again anytime.",
  token_exchange_failed:
    "Could not exchange authorization code with Google. Check your redirect URI matches http://localhost/api/auth/google/callback/.",
  invalid_id_token: "Google identity token verification failed. Please retry.",
  email_not_verified: "Your Google account email must be verified to sign in.",
  missing_code: "Authorization code missing from Google callback.",
};

function AuthPageInner() {
  const searchParams = useSearchParams();
  const errorCode = searchParams.get("error");
  const nextPath = searchParams.get("next");
  const router = useRouter();
  const { isAuthenticated, isCreator, authConfig, loading } = useAuth();

  useEffect(() => {
    if (nextPath && typeof window !== "undefined") {
      sessionStorage.setItem("ahoum_post_auth_next", nextPath);
    }
  }, [nextPath]);

  useEffect(() => {
    if (!loading && isAuthenticated) {
      router.replace(isCreator ? "/creator/" : "/dashboard/");
    }
  }, [loading, isAuthenticated, isCreator, router]);

  const handleGoogleSignIn = () => {
    window.location.href = `${API_BASE}/auth/google/login/`;
  };

  return (
    <div className="mx-auto flex min-h-[75vh] max-w-md flex-col justify-center px-4 py-12">
      <div className="card p-8 shadow-soft sm:p-10">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-sage-700 text-ivory">
          <Sparkles className="h-5 w-5" />
        </div>
        <h1 className="mt-5 text-center font-serif text-4xl font-semibold text-ink">
          Welcome to Ahoum
        </h1>
        <p className="mt-2 text-center text-sm leading-relaxed text-ink-muted">
          Sign in securely with Google to book live sessions or host your own as a Creator.
        </p>

        {errorCode && (
          <div className="mt-6 flex items-start gap-2.5 rounded-2xl border border-red-200 bg-red-50 p-4 text-xs leading-relaxed text-red-800">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <p>{ERROR_MESSAGES[errorCode] || "Sign-in could not be completed. Please try again."}</p>
          </div>
        )}

        {!authConfig.google_oauth_enabled && !loading && !errorCode && (
          <div className="mt-6 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs leading-relaxed text-amber-900">
            <p className="font-semibold">Setup Required</p>
            <p className="mt-1">
              Add a Google <strong>OAuth 2.0 Client ID</strong> (Web application) in{" "}
              <code className="rounded bg-amber-100 px-1">.env</code> with redirect URI{" "}
              <code className="rounded bg-amber-100 px-1">
                http://localhost/api/auth/google/callback/
              </code>
              .
            </p>
          </div>
        )}

        <button
          type="button"
          onClick={handleGoogleSignIn}
          className="mt-6 flex w-full items-center justify-center gap-3 rounded-full border border-sand bg-white px-5 py-3 text-sm font-semibold text-ink shadow-sm transition hover:border-sage-500 hover:bg-sage-50"
        >
          <svg className="h-5 w-5" viewBox="0 0 24 24" aria-hidden="true">
            <path
              fill="#4285F4"
              d="M23.49 12.27c0-.79-.07-1.54-.19-2.27H12v4.51h6.47c-.29 1.48-1.14 2.73-2.4 3.58v3h3.86c2.26-2.09 3.56-5.17 3.56-8.82z"
            />
            <path
              fill="#34A853"
              d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.86-3c-1.08.72-2.45 1.16-4.07 1.16-3.13 0-5.78-2.11-6.73-4.96H1.29v3.09C3.26 21.3 7.31 24 12 24z"
            />
            <path
              fill="#FBBC05"
              d="M5.27 14.29c-.25-.72-.38-1.49-.38-2.29s.14-1.57.38-2.29V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.98-3.09z"
            />
            <path
              fill="#EA4335"
              d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.98 3.09c.95-2.85 3.6-4.96 6.73-4.96z"
            />
          </svg>
          Continue with Google
        </button>

        <div className="mt-7 space-y-2 border-t border-sand pt-5 text-xs text-ink-muted">
          <p className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-sage-600" />
            OAuth 2.0 Authorization Code + PKCE flow
          </p>
          <p className="flex items-center gap-2">
            <Lock className="h-4 w-4 text-sage-600" />
            In-memory JWT access token + HttpOnly refresh cookie
          </p>
        </div>

        <p className="mt-6 text-center text-xs text-ink-subtle">
          Just exploring?{" "}
          <Link href="/" className="font-medium text-sage-700 hover:underline">
            Browse sessions without signing in
          </Link>
        </p>
      </div>
    </div>
  );
}

export default function AuthPage() {
  return (
    <Suspense
      fallback={
        <div className="py-20 text-center text-sm text-ink-muted">Loading sign-in...</div>
      }
    >
      <AuthPageInner />
    </Suspense>
  );
}

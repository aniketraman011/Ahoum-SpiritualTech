"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import {
  ArrowLeft,
  Calendar,
  CheckCircle2,
  Clock,
  ExternalLink,
  Globe,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import StatusBadge from "@/components/StatusBadge";
import { useToast } from "@/components/Toast";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  CATEGORY_LABELS,
  FALLBACK_COVER,
  formatDateTime,
  formatINR,
  formatTimeRange,
  getInitials,
} from "@/lib/format";
import { loadRazorpayScript } from "@/lib/razorpay";

function SessionDetailInner() {
  const searchParams = useSearchParams();
  const sessionId = searchParams.get("id");
  const router = useRouter();
  const toast = useToast();
  const { user, isAuthenticated, authConfig, loading: authLoading } = useAuth();

  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [bookingBusy, setBookingBusy] = useState(false);

  const loadSession = useCallback(async () => {
    if (!sessionId) {
      setError("No session ID provided.");
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const data = await apiRequest(`/sessions/${encodeURIComponent(sessionId)}/`);
      setSession(data);
      if (data?.title && typeof document !== "undefined") {
        document.title = `${data.title} · Ahoum`;
      }
    } catch (err) {
      setError(err.message || "Could not load session details.");
    } finally {
      setLoading(false);
    }
  }, [sessionId]);

  useEffect(() => {
    if (!authLoading) {
      loadSession();
    }
  }, [authLoading, loadSession]);

  const completePaymentVerification = async (verifyPayload) => {
    await apiRequest("/payments/verify/", { method: "POST", body: verifyPayload });
    toast.success("Booking confirmed! A confirmation email is on its way.");
    await loadSession();
  };

  const handleBookNow = async () => {
    if (!isAuthenticated) {
      router.push(`/auth/?next=${encodeURIComponent(`/sessions/detail/?id=${sessionId}`)}`);
      return;
    }

    setBookingBusy(true);
    setError("");
    try {
      const res = await apiRequest("/bookings/", {
        method: "POST",
        body: { session_id: session.id },
      });

      const booking = res.booking;
      const order = res.payment_order;

      // Free session — already confirmed atomically
      if (!order) {
        toast.success("Seat confirmed! You can now view the meeting link.");
        await loadSession();
        return;
      }

      // Explicit local mock simulation mode (only enabled via env flag + DEBUG=true)
      if (order.provider === "mock") {
        await completePaymentVerification({
          razorpay_order_id: order.order_id,
          razorpay_payment_id: `pay_mock_${Date.now()}`,
          razorpay_signature: "mock_verified",
        });
        return;
      }

      // Real Razorpay Checkout (Test Mode)
      const scriptLoaded = await loadRazorpayScript();
      if (!scriptLoaded || !window.Razorpay) {
        toast.error("Could not load Razorpay Checkout. Check your internet connection.");
        return;
      }

      const keyId = order.key_id || authConfig.razorpay_key_id || process.env.NEXT_PUBLIC_RAZORPAY_KEY_ID;
      if (!keyId) {
        toast.error("Razorpay Test Key ID is missing. Add it to .env and restart.");
        return;
      }

      const rzp = new window.Razorpay({
        key: keyId,
        amount: order.amount_paise,
        currency: order.currency || "INR",
        name: "Ahoum SpiritualTech",
        description: session.title,
        order_id: order.order_id,
        prefill: {
          name: order.prefill?.name || user?.name || "",
          email: order.prefill?.email || user?.email || "",
        },
        theme: { color: "#1E3F35" },
        handler: async (response) => {
          try {
            await completePaymentVerification({
              razorpay_order_id: response.razorpay_order_id,
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_signature: response.razorpay_signature,
            });
          } catch (err) {
            toast.error(err.message || "Payment verification failed.");
          }
        },
        modal: {
          ondismiss: () => {
            toast.info(
              `Payment window closed. Your seat hold (#${String(booking.id).slice(0, 8)}) stays open briefly in your Dashboard.`
            );
            loadSession();
          },
        },
      });
      rzp.on("payment.failed", (resp) => {
        toast.error(resp?.error?.description || "Payment failed. You can retry from your Dashboard.");
      });
      rzp.open();
    } catch (err) {
      toast.error(err.message || "Unable to complete booking.");
      setError(err.message || "");
    } finally {
      setBookingBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6">
        <div className="h-80 w-full animate-pulse rounded-3xl bg-sand/60" />
        <div className="mt-8 grid gap-8 lg:grid-cols-3">
          <div className="space-y-4 lg:col-span-2">
            <div className="h-10 w-3/4 animate-pulse rounded bg-sand/70" />
            <div className="h-24 w-full animate-pulse rounded bg-sand/50" />
          </div>
          <div className="h-64 animate-pulse rounded-2xl bg-sand/60" />
        </div>
      </div>
    );
  }

  if (!session) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center sm:px-6">
        <h1 className="font-serif text-3xl font-semibold text-ink">Session unavailable</h1>
        <p className="mt-2 text-sm text-ink-muted">{error || "We could not find this session."}</p>
        <Link href="/" className="btn-primary mt-6">
          <ArrowLeft className="h-4 w-4" />
          Back to Catalog
        </Link>
      </div>
    );
  }

  const isOwner = user && session.creator?.id === user.id;
  const userBooking = session.user_booking;
  const isConfirmed = userBooking?.status === "CONFIRMED";
  const isPending = userBooking?.status === "PENDING_PAYMENT";
  const soldOut = session.seats_left <= 0 && !isPending;
  const occupancyPct = session.capacity
    ? Math.min(100, Math.round((session.seats_taken / session.capacity) * 100))
    : 0;

  return (
    <div className="mx-auto max-w-5xl px-4 pb-16 pt-8 sm:px-6">
      <Link
        href="/"
        className="mb-6 inline-flex items-center gap-1.5 text-sm font-medium text-ink-muted transition hover:text-sage-700"
      >
        <ArrowLeft className="h-4 w-4" />
        All Sessions
      </Link>

      {/* Cover Banner */}
      <div className="relative h-64 overflow-hidden rounded-[2rem] border border-sand bg-sage-900 shadow-soft sm:h-96">
        <img
          src={session.cover_image || FALLBACK_COVER}
          alt={session.title}
          className="h-full w-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/35 to-transparent" />
        <div className="absolute bottom-6 left-6 right-6 text-ivory">
          <span className="inline-flex rounded-full bg-ivory/90 px-3 py-1 text-xs font-semibold text-sage-800">
            {session.category_label || CATEGORY_LABELS[session.category] || session.category}
          </span>
          <h1 className="mt-3 font-serif text-3xl font-semibold leading-tight sm:text-5xl">
            {session.title}
          </h1>
          {session.subtitle && (
            <p className="mt-2 max-w-2xl text-sm text-ivory/85 sm:text-base">{session.subtitle}</p>
          )}
        </div>
      </div>

      {/* Main Content + Booking Sidebar */}
      <div className="mt-8 grid gap-8 lg:grid-cols-3">
        <div className="space-y-8 lg:col-span-2">
          {/* Meta strip */}
          <div className="card grid grid-cols-2 gap-4 p-5 sm:grid-cols-4">
            <div>
              <p className="flex items-center gap-1.5 text-xs font-medium text-ink-subtle">
                <Calendar className="h-3.5 w-3.5 text-clay-500" />
                Date
              </p>
              <p className="mt-1 text-sm font-semibold text-ink">
                {new Date(session.start_time).toLocaleDateString("en-IN", {
                  day: "numeric",
                  month: "short",
                  year: "numeric",
                })}
              </p>
            </div>
            <div>
              <p className="flex items-center gap-1.5 text-xs font-medium text-ink-subtle">
                <Clock className="h-3.5 w-3.5 text-sage-500" />
                Time
              </p>
              <p className="mt-1 text-sm font-semibold text-ink">
                {formatTimeRange(session.start_time, session.end_time)}
              </p>
            </div>
            <div>
              <p className="flex items-center gap-1.5 text-xs font-medium text-ink-subtle">
                <Globe className="h-3.5 w-3.5 text-sage-500" />
                Language
              </p>
              <p className="mt-1 text-sm font-semibold text-ink">{session.language}</p>
            </div>
            <div>
              <p className="flex items-center gap-1.5 text-xs font-medium text-ink-subtle">
                <Sparkles className="h-3.5 w-3.5 text-clay-500" />
                Format
              </p>
              <p className="mt-1 text-sm font-semibold text-ink">{session.format_type}</p>
            </div>
          </div>

          {/* Description */}
          <div>
            <h2 className="font-serif text-3xl font-semibold text-ink">About this session</h2>
            <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-ink-muted sm:text-base">
              {session.description}
            </p>
          </div>

          {/* Highlights */}
          {session.highlights?.length > 0 && (
            <div className="card bg-sage-50/60 p-6">
              <h3 className="font-serif text-2xl font-semibold text-sage-900">
                What you&apos;ll experience
              </h3>
              <ul className="mt-4 space-y-2.5">
                {session.highlights.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-2.5 text-sm text-ink">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-sage-700" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Facilitator Card */}
          <div className="card flex flex-col gap-4 p-6 sm:flex-row sm:items-center">
            {session.creator?.avatar ? (
              <img
                src={session.creator.avatar}
                alt={session.creator.name}
                className="h-16 w-16 shrink-0 rounded-full object-cover"
              />
            ) : (
              <span className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-sage-100 text-lg font-semibold text-sage-800">
                {getInitials(session.creator?.name)}
              </span>
            )}
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-clay-500">
                Facilitator
              </p>
              <h3 className="font-serif text-2xl font-semibold text-ink">
                {session.creator?.name || "Ahoum Guide"}
              </h3>
              <p className="mt-1 text-sm leading-relaxed text-ink-muted">
                {session.creator?.bio || "Experienced facilitator hosting mindful sessions on Ahoum."}
              </p>
            </div>
          </div>
        </div>

        {/* Sticky Booking Card */}
        <aside className="lg:sticky lg:top-24 lg:self-start">
          <div className="card p-6 shadow-soft">
            <div className="flex items-baseline justify-between">
              <span className="font-serif text-4xl font-bold text-sage-800">
                {formatINR(session.price_inr)}
              </span>
              <span className="text-xs font-medium text-ink-muted">
                {session.duration_minutes} mins
              </span>
            </div>

            {/* Seat Meter */}
            <div className="mt-5 rounded-xl bg-ivory p-4">
              <div className="flex items-center justify-between text-xs font-medium">
                <span className="inline-flex items-center gap-1.5 text-ink">
                  <Users className="h-3.5 w-3.5 text-sage-700" />
                  {session.seats_taken} of {session.capacity} booked
                </span>
                <span className={session.seats_left <= 3 ? "text-clay-600 font-semibold" : "text-sage-700"}>
                  {session.seats_left <= 0 ? "Sold Out" : `${session.seats_left} left`}
                </span>
              </div>
              <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-sand">
                <div
                  className="h-full rounded-full bg-sage-700 transition-all"
                  style={{ width: `${occupancyPct}%` }}
                />
              </div>
              <p className="mt-2 text-[11px] text-ink-subtle">
                Starts {formatDateTime(session.start_time)}
              </p>
            </div>

            {error && (
              <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-800">
                {error}
              </div>
            )}

            {/* Booking State Actions */}
            <div className="mt-5 space-y-3">
              {isOwner ? (
                <Link href="/creator/" className="btn-secondary w-full">
                  Manage in Creator Studio
                </Link>
              ) : isConfirmed ? (
                <div className="space-y-3">
                  <div className="flex items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs text-emerald-900">
                    <span className="font-semibold">You&apos;re booked!</span>
                    <StatusBadge status="CONFIRMED" />
                  </div>
                  {session.meeting_link && (
                    <a
                      href={session.meeting_link}
                      target="_blank"
                      rel="noreferrer"
                      className="btn-primary w-full"
                    >
                      Join Session Link
                      <ExternalLink className="h-4 w-4" />
                    </a>
                  )}
                  <Link href="/dashboard/" className="btn-secondary w-full text-xs">
                    View in My Dashboard
                  </Link>
                </div>
              ) : (
                <>
                  {isPending && (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900">
                      You have a seat temporarily held. Complete payment to confirm.
                    </div>
                  )}
                  <button
                    type="button"
                    disabled={bookingBusy || soldOut || session.is_past}
                    onClick={handleBookNow}
                    className="btn-primary w-full py-3 text-sm font-semibold"
                  >
                    {bookingBusy
                      ? "Reserving Seat..."
                      : session.is_past
                      ? "Session Ended"
                      : soldOut
                      ? "Fully Booked"
                      : isPending
                      ? "Complete Payment Now"
                      : !isAuthenticated
                      ? "Sign in to Book"
                      : Number(session.price_inr) > 0
                      ? `Book Now · ${formatINR(session.price_inr)}`
                      : "Book Free Seat"}
                  </button>
                </>
              )}
            </div>

            {authConfig.mock_payments_enabled && Number(session.price_inr) > 0 && (
              <p className="mt-3 rounded-lg bg-clay-50 px-3 py-2 text-center text-[11px] font-medium text-clay-600">
                Simulated Test Payment Mode active (DEBUG)
              </p>
            )}

            <p className="mt-4 flex items-center justify-center gap-1.5 text-[11px] text-ink-subtle">
              <ShieldCheck className="h-3.5 w-3.5 text-sage-600" />
              {Number(session.price_inr) > 0
                ? "Instant seat lock · Verified backend payment"
                : "Instant seat confirmation · No payment required"}
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}

export default function SessionDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-5xl px-4 py-12 text-center text-sm text-ink-muted">
          Loading session...
        </div>
      }
    >
      <SessionDetailInner />
    </Suspense>
  );
}

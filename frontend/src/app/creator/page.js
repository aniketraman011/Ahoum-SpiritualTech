"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  BarChart3,
  Calendar,
  Edit3,
  IndianRupee,
  Plus,
  Sparkles,
  Trash2,
  Users,
} from "lucide-react";
import AnalyticsChart from "@/components/AnalyticsChart";
import EmptyState from "@/components/EmptyState";
import SessionModal from "@/components/SessionModal";
import StatusBadge from "@/components/StatusBadge";
import { useToast } from "@/components/Toast";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  FALLBACK_COVER,
  formatCurrencyValue,
  formatDateTime,
  formatINR,
} from "@/lib/format";

export default function CreatorDashboardPage() {
  const router = useRouter();
  const toast = useToast();
  const { isAuthenticated, isCreator, loading: authLoading } = useAuth();

  const [tab, setTab] = useState("sessions");
  const [sessions, setSessions] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingSession, setEditingSession] = useState(null);
  const [statusFilter, setStatusFilter] = useState("");

  useEffect(() => {
    if (!authLoading) {
      if (!isAuthenticated) {
        router.replace("/auth/?next=/creator/");
      } else if (!isCreator) {
        router.replace("/dashboard/");
      }
    }
  }, [authLoading, isAuthenticated, isCreator, router]);

  const loadAll = useCallback(async () => {
    if (!isAuthenticated || !isCreator) return;
    setLoading(true);
    try {
      const [sessionsRes, bookingsRes, analyticsRes] = await Promise.all([
        apiRequest("/creator/sessions/"),
        apiRequest(`/creator/bookings/${statusFilter ? `?status=${statusFilter}` : ""}`),
        apiRequest("/creator/analytics/"),
      ]);
      // ListAPIView may return paginated object or array depending on global pagination
      setSessions(Array.isArray(sessionsRes) ? sessionsRes : sessionsRes?.results || []);
      setBookings(Array.isArray(bookingsRes) ? bookingsRes : bookingsRes?.results || []);
      setAnalytics(analyticsRes);
    } catch (err) {
      toast.error(err.message || "Could not load Creator Studio data.");
    } finally {
      setLoading(false);
    }
  }, [isAuthenticated, isCreator, statusFilter, toast]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleSaveSession = async (payload, coverFile, existingId) => {
    let saved;
    if (existingId) {
      saved = await apiRequest(`/creator/sessions/${existingId}/`, {
        method: "PATCH",
        body: payload,
      });
    } else {
      saved = await apiRequest("/creator/sessions/", {
        method: "POST",
        body: payload,
      });
    }

    if (coverFile && saved?.id) {
      const fd = new FormData();
      fd.append("cover_image", coverFile);
      await apiRequest(`/creator/sessions/${saved.id}/cover/`, {
        method: "POST",
        body: fd,
      });
    }

    toast.success(existingId ? "Session updated." : "Session published to catalog.");
    await loadAll();
  };

  const handleDeleteSession = async (session) => {
    if (
      !confirm(
        `Delete or cancel "${session.title}"? Sessions with existing bookings are safely cancelled.`
      )
    ) {
      return;
    }
    try {
      await apiRequest(`/creator/sessions/${session.id}/`, { method: "DELETE" });
      toast.success("Session updated.");
      await loadAll();
    } catch (err) {
      toast.error(err.message || "Could not delete session.");
    }
  };

  if (authLoading || !isAuthenticated || !isCreator) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-16 text-center text-sm text-ink-muted">
        Loading Creator Studio...
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 pb-16 pt-10 sm:px-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-clay-500">
            Creator Studio
          </p>
          <h1 className="mt-1 font-serif text-4xl font-semibold text-ink sm:text-5xl">
            Manage Sessions & Insights
          </h1>
        </div>
        <button
          type="button"
          onClick={() => {
            setEditingSession(null);
            setModalOpen(true);
          }}
          className="btn-primary self-start sm:self-auto"
        >
          <Plus className="h-4 w-4" />
          New Session
        </button>
      </div>

      {/* Analytics KPI Row */}
      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="card p-5">
          <p className="flex items-center gap-1.5 text-xs font-medium text-ink-muted">
            <IndianRupee className="h-4 w-4 text-sage-700" />
            Total Revenue
          </p>
          <p className="mt-2 font-serif text-4xl font-bold text-sage-800">
            {formatCurrencyValue(analytics?.total_revenue_inr || 0)}
          </p>
        </div>
        <div className="card p-5">
          <p className="flex items-center gap-1.5 text-xs font-medium text-ink-muted">
            <Users className="h-4 w-4 text-clay-500" />
            Confirmed Bookings
          </p>
          <p className="mt-2 font-serif text-4xl font-bold text-ink">
            {analytics?.total_confirmed_bookings ?? 0}
          </p>
        </div>
        <div className="card p-5">
          <p className="flex items-center gap-1.5 text-xs font-medium text-ink-muted">
            <Sparkles className="h-4 w-4 text-sage-700" />
            Active Sessions
          </p>
          <p className="mt-2 font-serif text-4xl font-bold text-ink">
            {analytics?.active_sessions ?? 0}
          </p>
        </div>
        <div className="card p-5">
          <p className="flex items-center gap-1.5 text-xs font-medium text-ink-muted">
            <BarChart3 className="h-4 w-4 text-clay-500" />
            Avg. Occupancy
          </p>
          <p className="mt-2 font-serif text-4xl font-bold text-ink">
            {analytics?.average_occupancy_pct ?? 0}%
          </p>
        </div>
      </div>

      {/* Tabs */}
      <div className="mt-8 flex flex-wrap gap-2 border-b border-sand pb-3">
        {[
          { key: "sessions", label: `My Sessions (${sessions.length})` },
          { key: "bookings", label: `Bookings Overview (${bookings.length})` },
          { key: "analytics", label: "Session Performance" },
        ].map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={() => setTab(t.key)}
            className={`rounded-full px-4 py-2 text-xs font-semibold transition sm:text-sm ${
              tab === t.key
                ? "bg-sage-700 text-ivory"
                : "text-ink-muted hover:bg-sand/50 hover:text-ink"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="mt-6">
        {loading ? (
          <div className="card h-48 animate-pulse bg-sand/50" />
        ) : tab === "sessions" ? (
          sessions.length ? (
            <div className="grid gap-5 md:grid-cols-2">
              {sessions.map((s) => (
                <div key={s.id} className="card flex flex-col overflow-hidden">
                  <div className="relative h-40 bg-sage-50">
                    <img
                      src={s.cover_image || FALLBACK_COVER}
                      alt={s.title}
                      className="h-full w-full object-cover"
                    />
                    <div className="absolute left-3 top-3">
                      <StatusBadge status={s.status} />
                    </div>
                  </div>
                  <div className="flex flex-1 flex-col p-5">
                    <div className="flex items-start justify-between gap-3">
                      <Link
                        href={`/sessions/detail/?id=${encodeURIComponent(s.id)}`}
                        className="font-serif text-2xl font-semibold text-ink hover:text-sage-700"
                      >
                        {s.title}
                      </Link>
                      <span className="shrink-0 font-semibold text-sage-800">
                        {formatINR(s.price_inr)}
                      </span>
                    </div>
                    <p className="mt-1.5 inline-flex items-center gap-1.5 text-xs text-ink-muted">
                      <Calendar className="h-3.5 w-3.5 text-clay-500" />
                      {formatDateTime(s.start_time)}
                    </p>
                    <p className="mt-1 text-xs text-ink-muted">
                      {s.seats_taken} / {s.capacity} seats booked
                    </p>
                    <div className="mt-auto flex items-center justify-end gap-2 border-t border-sand/70 pt-4">
                      <button
                        type="button"
                        onClick={() => {
                          setEditingSession(s);
                          setModalOpen(true);
                        }}
                        className="btn-secondary px-4 py-1.5 text-xs"
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteSession(s)}
                        className="btn-danger px-4 py-1.5 text-xs"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Remove
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              icon={Sparkles}
              title="Host your first session"
              description="Share breathwork, sound healing, meditation, or 1:1 guidance with seekers worldwide."
              action={
                <button
                  type="button"
                  onClick={() => {
                    setEditingSession(null);
                    setModalOpen(true);
                  }}
                  className="btn-primary"
                >
                  <Plus className="h-4 w-4" />
                  Create Session
                </button>
              }
            />
          )
        ) : tab === "bookings" ? (
          <div className="card overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-sand bg-white px-5 py-4">
              <h2 className="font-serif text-2xl font-semibold text-ink">Attendee Bookings</h2>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="input-field w-44 py-1.5 text-xs"
              >
                <option value="">All Statuses</option>
                <option value="CONFIRMED">Confirmed</option>
                <option value="PENDING_PAYMENT">Pending Payment</option>
                <option value="CANCELLED">Cancelled</option>
                <option value="EXPIRED">Expired</option>
                <option value="FAILED">Failed</option>
              </select>
            </div>

            {bookings.length ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-sand bg-ivory text-xs font-semibold uppercase tracking-wide text-ink-muted">
                    <tr>
                      <th className="px-5 py-3">Attendee</th>
                      <th className="px-5 py-3">Session</th>
                      <th className="px-5 py-3">Status</th>
                      <th className="px-5 py-3">Payment</th>
                      <th className="px-5 py-3 text-right">Amount</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-sand/70 bg-white">
                    {bookings.map((b) => (
                      <tr key={b.id} className="hover:bg-ivory/60">
                        <td className="px-5 py-3.5">
                          <p className="font-medium text-ink">{b.user?.name || "Seeker"}</p>
                          <p className="text-xs text-ink-muted">{b.user_email}</p>
                        </td>
                        <td className="px-5 py-3.5">
                          <p className="font-medium text-ink">{b.session_title}</p>
                          <p className="text-xs text-ink-muted">
                            {formatDateTime(b.session_start_time)}
                          </p>
                        </td>
                        <td className="px-5 py-3.5">
                          <StatusBadge status={b.status} />
                        </td>
                        <td className="px-5 py-3.5">
                          <StatusBadge status={b.payment_status} />
                          {b.razorpay_payment_id && (
                            <p className="mt-1 font-mono text-[10px] text-ink-subtle">
                              {b.razorpay_payment_id}
                            </p>
                          )}
                        </td>
                        <td className="px-5 py-3.5 text-right font-semibold text-sage-800">
                          {formatINR(b.amount_inr)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-10 text-center text-sm text-ink-muted">
                No bookings match this filter yet.
              </div>
            )}
          </div>
        ) : (
          <div className="card p-6">
            <h2 className="font-serif text-2xl font-semibold text-ink">
              Revenue & Occupancy by Session
            </h2>
            <p className="mt-1 text-xs text-ink-muted">
              Tracks confirmed bookings and verified INR revenue across your sessions.
            </p>
            <div className="mt-6">
              <AnalyticsChart sessions={analytics?.sessions || []} />
            </div>
          </div>
        )}
      </div>

      <SessionModal
        open={modalOpen}
        initialSession={editingSession}
        onClose={() => setModalOpen(false)}
        onSave={handleSaveSession}
      />
    </div>
  );
}

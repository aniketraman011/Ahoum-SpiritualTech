"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Calendar, Camera, ExternalLink, Sparkles, UserCheck } from "lucide-react";
import EmptyState from "@/components/EmptyState";
import StatusBadge from "@/components/StatusBadge";
import { useToast } from "@/components/Toast";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  FALLBACK_COVER,
  formatDateTime,
  formatINR,
  getInitials,
} from "@/lib/format";

export default function UserDashboardPage() {
  const router = useRouter();
  const toast = useToast();
  const { user, isAuthenticated, isCreator, loading: authLoading, applyAuthSession, refreshProfile } =
    useAuth();

  const [tab, setTab] = useState("active");
  const [bookings, setBookings] = useState([]);
  const [bookingsLoading, setBookingsLoading] = useState(true);

  const [profileForm, setProfileForm] = useState({ name: "", bio: "" });
  const [savingProfile, setSavingProfile] = useState(false);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [upgrading, setUpgrading] = useState(false);

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.replace("/auth/?next=/dashboard/");
    }
  }, [authLoading, isAuthenticated, router]);

  useEffect(() => {
    if (user) {
      setProfileForm({ name: user.name || "", bio: user.bio || "" });
    }
  }, [user]);

  const loadBookings = useCallback(async () => {
    if (!isAuthenticated) return;
    setBookingsLoading(true);
    try {
      const data = await apiRequest("/bookings/");
      setBookings(Array.isArray(data) ? data : []);
    } catch (err) {
      toast.error(err.message || "Could not load bookings.");
    } finally {
      setBookingsLoading(false);
    }
  }, [isAuthenticated, toast]);

  useEffect(() => {
    loadBookings();
  }, [loadBookings]);

  const activeBookings = bookings.filter((b) => b.is_active);
  const pastBookings = bookings.filter((b) => !b.is_active);

  const handleCancelBooking = async (bookingId) => {
    if (!confirm("Cancel this booking and release your seat?")) return;
    try {
      await apiRequest(`/bookings/${bookingId}/cancel/`, { method: "POST" });
      toast.success("Booking cancelled and seat released.");
      await loadBookings();
    } catch (err) {
      toast.error(err.message || "Could not cancel booking.");
    }
  };

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      await apiRequest("/profile/", {
        method: "PATCH",
        body: { name: profileForm.name.trim(), bio: profileForm.bio.trim() },
      });
      await refreshProfile();
      toast.success("Profile updated.");
    } catch (err) {
      toast.error(err.message || "Could not update profile.");
    } finally {
      setSavingProfile(false);
    }
  };

  const handleAvatarUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      toast.error("Avatar image must be under 5 MB.");
      return;
    }
    setUploadingAvatar(true);
    try {
      const fd = new FormData();
      fd.append("avatar", file);
      await apiRequest("/profile/avatar/", { method: "POST", body: fd });
      await refreshProfile();
      toast.success("Avatar uploaded to MinIO storage.");
    } catch (err) {
      toast.error(err.message || "Avatar upload failed.");
    } finally {
      setUploadingAvatar(false);
    }
  };

  const handleUpgradeToCreator = async () => {
    setUpgrading(true);
    try {
      const res = await apiRequest("/profile/upgrade-role/", { method: "POST" });
      applyAuthSession(res.access, res.user);
      toast.success("You are now a Creator! Opening Creator Studio...");
      router.push("/creator/");
    } catch (err) {
      toast.error(err.message || "Could not upgrade role.");
    } finally {
      setUpgrading(false);
    }
  };

  if (authLoading || !isAuthenticated) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-16 text-center text-sm text-ink-muted">
        Loading your dashboard...
      </div>
    );
  }

  const renderBookingRow = (b) => (
    <div key={b.id} className="card flex flex-col gap-4 p-5 sm:flex-row sm:items-center">
      <Link
        href={`/sessions/detail/?id=${encodeURIComponent(b.session.id)}`}
        className="h-24 w-full shrink-0 overflow-hidden rounded-xl bg-sage-50 sm:w-36"
      >
        <img
          src={b.session.cover_image || FALLBACK_COVER}
          alt={b.session.title}
          className="h-full w-full object-cover"
        />
      </Link>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <StatusBadge status={b.status} />
          <StatusBadge status={b.payment_status} />
        </div>
        <Link
          href={`/sessions/detail/?id=${encodeURIComponent(b.session.id)}`}
          className="mt-1.5 block font-serif text-2xl font-semibold text-ink hover:text-sage-700"
        >
          {b.session.title}
        </Link>
        <p className="mt-1 inline-flex items-center gap-1.5 text-xs text-ink-muted">
          <Calendar className="h-3.5 w-3.5 text-clay-500" />
          {formatDateTime(b.session.start_time)} · {b.session.creator?.name}
        </p>
      </div>
      <div className="flex shrink-0 flex-wrap items-center gap-2 sm:flex-col sm:items-end">
        <span className="text-base font-semibold text-sage-800">{formatINR(b.amount_inr)}</span>
        {b.status === "CONFIRMED" && b.meeting_link && b.is_active && (
          <a
            href={b.meeting_link}
            target="_blank"
            rel="noreferrer"
            className="btn-primary px-4 py-1.5 text-xs"
          >
            Join Live
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        )}
        {b.status === "PENDING_PAYMENT" && b.is_active && (
          <Link
            href={`/sessions/detail/?id=${encodeURIComponent(b.session.id)}`}
            className="btn-primary px-4 py-1.5 text-xs"
          >
            Complete Payment
          </Link>
        )}
        {b.is_active && (
          <button
            type="button"
            onClick={() => handleCancelBooking(b.id)}
            className="text-xs font-medium text-red-700 hover:underline"
          >
            Cancel booking
          </button>
        )}
      </div>
    </div>
  );

  return (
    <div className="mx-auto max-w-5xl px-4 pb-16 pt-10 sm:px-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-clay-500">
            Seeker Dashboard
          </p>
          <h1 className="mt-1 font-serif text-4xl font-semibold text-ink">
            Namaste, {user?.name || "Seeker"}
          </h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link href="/" className="btn-secondary text-xs">
            Explore Sessions
          </Link>
          {isCreator ? (
            <Link href="/creator/" className="btn-primary text-xs">
              <Sparkles className="h-3.5 w-3.5" />
              Creator Studio
            </Link>
          ) : (
            <button
              type="button"
              disabled={upgrading}
              onClick={handleUpgradeToCreator}
              className="btn-primary text-xs"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {upgrading ? "Upgrading..." : "Become a Creator"}
            </button>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div className="mt-8 flex gap-2 border-b border-sand pb-3">
        {[
          { key: "active", label: `Active Bookings (${activeBookings.length})` },
          { key: "past", label: `Past & Cancelled (${pastBookings.length})` },
          { key: "profile", label: "Profile & Avatar" },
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

      {/* Tab Content */}
      <div className="mt-6">
        {tab === "active" && (
          <div className="space-y-4">
            {bookingsLoading ? (
              <div className="card h-32 animate-pulse bg-sand/50" />
            ) : activeBookings.length ? (
              activeBookings.map(renderBookingRow)
            ) : (
              <EmptyState
                title="No active bookings yet"
                description="Explore upcoming meditation, breathwork, and coaching sessions to reserve your first seat."
                action={
                  <Link href="/" className="btn-primary">
                    Browse Sessions
                  </Link>
                }
              />
            )}
          </div>
        )}

        {tab === "past" && (
          <div className="space-y-4">
            {bookingsLoading ? (
              <div className="card h-32 animate-pulse bg-sand/50" />
            ) : pastBookings.length ? (
              pastBookings.map(renderBookingRow)
            ) : (
              <EmptyState
                title="No past bookings"
                description="Completed, cancelled, or expired bookings will appear here."
              />
            )}
          </div>
        )}

        {tab === "profile" && (
          <div className="grid gap-6 md:grid-cols-3">
            <div className="card flex flex-col items-center p-6 text-center">
              <div className="relative">
                {user?.avatar ? (
                  <img
                    src={user.avatar}
                    alt={user.name}
                    className="h-28 w-28 rounded-full border border-sand object-cover"
                  />
                ) : (
                  <span className="flex h-28 w-28 items-center justify-center rounded-full bg-sage-100 text-2xl font-semibold text-sage-800">
                    {getInitials(user?.name, user?.email)}
                  </span>
                )}
                <label className="absolute bottom-0 right-0 flex h-9 w-9 cursor-pointer items-center justify-center rounded-full border border-white bg-sage-700 text-ivory shadow transition hover:bg-sage-800">
                  <Camera className="h-4 w-4" />
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={handleAvatarUpload}
                    className="hidden"
                    disabled={uploadingAvatar}
                  />
                </label>
              </div>
              <p className="mt-4 font-serif text-2xl font-semibold text-ink">
                {user?.name || "Unnamed User"}
              </p>
              <p className="text-xs text-ink-muted">{user?.email}</p>
              <span className="mt-3 inline-flex items-center gap-1 rounded-full bg-clay-50 px-3 py-1 text-xs font-semibold text-clay-600">
                <UserCheck className="h-3.5 w-3.5" />
                {user?.role === "CREATOR" ? "Creator" : "Seeker"}
              </span>
              {uploadingAvatar && (
                <p className="mt-2 text-xs text-sage-700">Uploading avatar...</p>
              )}
            </div>

            <form onSubmit={handleProfileSave} className="card space-y-4 p-6 md:col-span-2">
              <h2 className="font-serif text-2xl font-semibold text-ink">Account Details</h2>
              <div>
                <label className="mb-1 block text-xs font-semibold text-ink-muted">
                  Display Name
                </label>
                <input
                  required
                  value={profileForm.name}
                  onChange={(e) => setProfileForm({ ...profileForm, name: e.target.value })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-ink-muted">Email</label>
                <input disabled value={user?.email || ""} className="input-field bg-ivory text-ink-muted" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-ink-muted">Short Bio</label>
                <textarea
                  rows={4}
                  value={profileForm.bio}
                  onChange={(e) => setProfileForm({ ...profileForm, bio: e.target.value })}
                  placeholder="Share a little about your wellness journey..."
                  className="input-field resize-y"
                />
              </div>
              <div className="flex justify-end">
                <button type="submit" disabled={savingProfile} className="btn-primary">
                  {savingProfile ? "Saving..." : "Save Profile"}
                </button>
              </div>
            </form>
          </div>
        )}
      </div>
    </div>
  );
}

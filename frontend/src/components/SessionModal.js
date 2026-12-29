"use client";

import { useEffect, useState } from "react";
import { ImagePlus, X } from "lucide-react";
import { CATEGORY_LABELS, toDatetimeLocalValue } from "@/lib/format";

const DEFAULT_START = () => {
  const d = new Date(Date.now() + 2 * 24 * 60 * 60 * 1000);
  d.setMinutes(0, 0, 0);
  return toDatetimeLocalValue(d.toISOString());
};

const DEFAULT_END = () => {
  const d = new Date(Date.now() + 2 * 24 * 60 * 60 * 1000 + 60 * 60 * 1000);
  d.setMinutes(0, 0, 0);
  return toDatetimeLocalValue(d.toISOString());
};

export default function SessionModal({ open, initialSession, onClose, onSave }) {
  const isEditing = Boolean(initialSession);
  const [form, setForm] = useState({
    title: "",
    subtitle: "",
    description: "",
    category: "MEDITATION",
    price_inr: "499",
    capacity: "12",
    start_time: DEFAULT_START(),
    end_time: DEFAULT_END(),
    language: "English",
    format_type: "Live Online",
    meeting_link: "",
    cover_image_url: "",
    highlights_text: "",
    status: "PUBLISHED",
  });
  const [coverFile, setCoverFile] = useState(null);
  const [coverPreview, setCoverPreview] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!open) return;
    setError("");
    setCoverFile(null);
    if (initialSession) {
      setForm({
        title: initialSession.title || "",
        subtitle: initialSession.subtitle || "",
        description: initialSession.description || "",
        category: initialSession.category || "MEDITATION",
        price_inr: String(initialSession.price_inr ?? 0),
        capacity: String(initialSession.capacity ?? 12),
        start_time: toDatetimeLocalValue(initialSession.start_time),
        end_time: toDatetimeLocalValue(initialSession.end_time),
        language: initialSession.language || "English",
        format_type: initialSession.format_type || "Live Online",
        meeting_link: initialSession.meeting_link || "",
        cover_image_url: initialSession.cover_image_url || "",
        highlights_text: (initialSession.highlights || []).join("\n"),
        status: initialSession.status || "PUBLISHED",
      });
      setCoverPreview(initialSession.cover_image || "");
    } else {
      setForm({
        title: "",
        subtitle: "",
        description: "",
        category: "MEDITATION",
        price_inr: "499",
        capacity: "12",
        start_time: DEFAULT_START(),
        end_time: DEFAULT_END(),
        language: "English",
        format_type: "Live Online",
        meeting_link: "",
        cover_image_url: "",
        highlights_text: "",
        status: "PUBLISHED",
      });
      setCoverPreview("");
    }
  }, [open, initialSession]);

  if (!open) return null;

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      setError("Cover image must be under 5 MB.");
      return;
    }
    setError("");
    setCoverFile(file);
    setCoverPreview(URL.createObjectURL(file));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    const start = new Date(form.start_time);
    const end = new Date(form.end_time);
    if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
      setError("Please select valid start and end times.");
      return;
    }
    if (end <= start) {
      setError("End time must be after start time.");
      return;
    }

    setSaving(true);
    try {
      const payload = {
        title: form.title.trim(),
        subtitle: form.subtitle.trim(),
        description: form.description.trim(),
        category: form.category,
        price_inr: Number(form.price_inr || 0),
        capacity: Number(form.capacity || 1),
        start_time: start.toISOString(),
        end_time: end.toISOString(),
        language: form.language.trim() || "English",
        format_type: form.format_type.trim() || "Live Online",
        meeting_link: form.meeting_link.trim(),
        highlights: form.highlights_text
          .split("\n")
          .map((line) => line.trim())
          .filter(Boolean),
        status: form.status,
      };
      if (form.cover_image_url.trim()) {
        payload.cover_image_url = form.cover_image_url.trim();
      }
      await onSave(payload, coverFile, initialSession?.id || null);
      onClose();
    } catch (err) {
      setError(err.message || "Could not save session.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4 backdrop-blur-sm">
      <div className="relative flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-3xl border border-sand bg-ivory shadow-2xl">
        <div className="flex items-center justify-between border-b border-sand bg-white px-6 py-4">
          <div>
            <h2 className="font-serif text-2xl font-semibold text-ink">
              {isEditing ? "Edit Session" : "Create New Session"}
            </h2>
            <p className="text-xs text-ink-muted">
              Cover images upload securely to MinIO / S3 object storage.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full p-2 text-ink-muted transition hover:bg-sand/50 hover:text-ink"
            aria-label="Close modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="overflow-y-auto px-6 py-5 space-y-4">
          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
              {error}
            </div>
          )}

          {/* Cover Upload */}
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-ink-muted">
              Cover Image (optional — uploads to MinIO/S3)
            </label>
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
              <div className="h-24 w-40 shrink-0 overflow-hidden rounded-xl border border-dashed border-sand bg-white">
                {coverPreview ? (
                  <img src={coverPreview} alt="Cover preview" className="h-full w-full object-cover" />
                ) : (
                  <div className="flex h-full w-full items-center justify-center text-ink-subtle">
                    <ImagePlus className="h-6 w-6" />
                  </div>
                )}
              </div>
              <div className="flex-1 space-y-2">
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={handleFileChange}
                  className="block w-full text-xs text-ink-muted file:mr-3 file:rounded-full file:border-0 file:bg-sage-50 file:px-4 file:py-2 file:text-xs file:font-semibold file:text-sage-800 hover:file:bg-sage-100"
                />
                <input
                  type="url"
                  placeholder="Or paste an image URL (https://...)"
                  value={form.cover_image_url}
                  onChange={(e) => {
                    setForm({ ...form, cover_image_url: e.target.value });
                    if (!coverFile) setCoverPreview(e.target.value);
                  }}
                  className="input-field py-2 text-xs"
                />
              </div>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-semibold text-ink-muted">Title *</label>
              <input
                required
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                placeholder="e.g., Sunset Breathwork & Stillness"
                className="input-field"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-semibold text-ink-muted">Subtitle</label>
              <input
                value={form.subtitle}
                onChange={(e) => setForm({ ...form, subtitle: e.target.value })}
                placeholder="Short one-line promise for seekers"
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-ink-muted">Category</label>
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="input-field"
              >
                {Object.entries(CATEGORY_LABELS).map(([val, label]) => (
                  <option key={val} value={val}>
                    {label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-ink-muted">Status</label>
              <select
                value={form.status}
                onChange={(e) => setForm({ ...form, status: e.target.value })}
                className="input-field"
              >
                <option value="PUBLISHED">Published (visible in catalog)</option>
                <option value="DRAFT">Draft (hidden)</option>
                <option value="CANCELLED">Cancelled</option>
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-ink-muted">
                Price (INR — 0 for Free) *
              </label>
              <input
                required
                type="number"
                min="0"
                step="1"
                value={form.price_inr}
                onChange={(e) => setForm({ ...form, price_inr: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-ink-muted">Seat Capacity *</label>
              <input
                required
                type="number"
                min="1"
                max="500"
                value={form.capacity}
                onChange={(e) => setForm({ ...form, capacity: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-ink-muted">Start Time *</label>
              <input
                required
                type="datetime-local"
                value={form.start_time}
                onChange={(e) => setForm({ ...form, start_time: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-ink-muted">End Time *</label>
              <input
                required
                type="datetime-local"
                value={form.end_time}
                onChange={(e) => setForm({ ...form, end_time: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-ink-muted">Language</label>
              <input
                value={form.language}
                onChange={(e) => setForm({ ...form, language: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-ink-muted">Format</label>
              <input
                value={form.format_type}
                onChange={(e) => setForm({ ...form, format_type: e.target.value })}
                placeholder="Live Online / Private 1:1"
                className="input-field"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-semibold text-ink-muted">
                Meeting Link (shown only to confirmed attendees)
              </label>
              <input
                type="url"
                value={form.meeting_link}
                onChange={(e) => setForm({ ...form, meeting_link: e.target.value })}
                placeholder="https://meet.google.com/..."
                className="input-field"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-semibold text-ink-muted">Description *</label>
              <textarea
                required
                rows={4}
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                placeholder="Describe what seekers will experience and how to prepare..."
                className="input-field resize-y"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-semibold text-ink-muted">
                Highlights (one per line)
              </label>
              <textarea
                rows={3}
                value={form.highlights_text}
                onChange={(e) => setForm({ ...form, highlights_text: e.target.value })}
                placeholder={"Guided somatic breathing\nLive reflective Q&A\nTake-home audio notes"}
                className="input-field resize-y"
              />
            </div>
          </div>

          <div className="flex items-center justify-end gap-3 border-t border-sand pt-4">
            <button type="button" onClick={onClose} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? "Saving..." : isEditing ? "Save Changes" : "Publish Session"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

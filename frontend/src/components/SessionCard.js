import Link from "next/link";
import { Calendar, Clock, Users } from "lucide-react";
import {
  CATEGORY_LABELS,
  FALLBACK_COVER,
  formatINR,
  formatShortDate,
  formatTimeRange,
  getInitials,
} from "@/lib/format";

export default function SessionCard({ session }) {
  const soldOut = session.seats_left <= 0;
  const lowSeats = session.seats_left > 0 && session.seats_left <= 3;

  return (
    <Link
      href={`/sessions/detail/?id=${encodeURIComponent(session.id)}`}
      className="group card flex flex-col overflow-hidden transition-all duration-300 hover:-translate-y-0.5 hover:border-sage-500/50 hover:shadow-soft"
    >
      <div className="relative h-48 w-full overflow-hidden bg-sage-50">
        <img
          src={session.cover_image || FALLBACK_COVER}
          alt={session.title}
          className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-black/45 via-transparent to-transparent" />
        <span className="absolute left-3.5 top-3.5 rounded-full bg-ivory/95 px-3 py-1 text-[11px] font-semibold text-sage-800 shadow-sm">
          {session.category_label || CATEGORY_LABELS[session.category] || session.category}
        </span>
        <span
          className={`absolute right-3.5 top-3.5 rounded-full px-2.5 py-1 text-[11px] font-semibold shadow-sm ${
            soldOut
              ? "bg-stone-900/90 text-white"
              : lowSeats
              ? "bg-clay-500 text-white"
              : "bg-sage-900/80 text-ivory"
          }`}
        >
          {soldOut ? "Sold Out" : `${session.seats_left} left`}
        </span>
      </div>

      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-center gap-3 text-xs text-ink-muted">
          <span className="inline-flex items-center gap-1">
            <Calendar className="h-3.5 w-3.5 text-clay-500" />
            {formatShortDate(session.start_time)}
          </span>
          <span className="inline-flex items-center gap-1">
            <Clock className="h-3.5 w-3.5 text-sage-500" />
            {formatTimeRange(session.start_time, session.end_time)}
          </span>
        </div>

        <h3 className="mt-2.5 line-clamp-2 font-serif text-2xl font-semibold leading-snug text-ink transition-colors group-hover:text-sage-700">
          {session.title}
        </h3>
        {session.subtitle && (
          <p className="mt-1.5 line-clamp-2 text-sm leading-relaxed text-ink-muted">
            {session.subtitle}
          </p>
        )}

        <div className="mt-auto flex items-center justify-between border-t border-sand/70 pt-4">
          <div className="flex items-center gap-2 min-w-0">
            {session.creator?.avatar ? (
              <img
                src={session.creator.avatar}
                alt={session.creator.name}
                className="h-7 w-7 rounded-full object-cover"
              />
            ) : (
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-sage-100 text-[10px] font-semibold text-sage-800">
                {getInitials(session.creator?.name)}
              </span>
            )}
            <div className="min-w-0">
              <p className="truncate text-xs font-medium text-ink">
                {session.creator?.name || "Ahoum Guide"}
              </p>
              <p className="inline-flex items-center gap-1 text-[11px] text-ink-subtle">
                <Users className="h-3 w-3" />
                {session.seats_taken}/{session.capacity} booked
              </p>
            </div>
          </div>

          <span className="shrink-0 text-base font-semibold text-sage-800">
            {formatINR(session.price_inr)}
          </span>
        </div>
      </div>
    </Link>
  );
}

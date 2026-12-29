"use client";

import { formatCurrencyValue } from "@/lib/format";

export default function AnalyticsChart({ sessions = [] }) {
  if (!sessions.length) {
    return (
      <p className="py-8 text-center text-sm text-ink-muted">
        Publish sessions to see revenue and occupancy insights here.
      </p>
    );
  }

  const maxRevenue = Math.max(...sessions.map((s) => Number(s.revenue_inr || 0)), 1);

  return (
    <div className="space-y-4">
      {sessions.slice(0, 6).map((s) => {
        const revPct = Math.max(2, Math.round((Number(s.revenue_inr || 0) / maxRevenue) * 100));
        return (
          <div key={s.id} className="space-y-1.5">
            <div className="flex items-baseline justify-between gap-4 text-sm">
              <p className="truncate font-medium text-ink">{s.title}</p>
              <div className="flex shrink-0 items-center gap-3 text-xs text-ink-muted">
                <span>
                  {s.confirmed_bookings}/{s.capacity} seats ({s.occupancy_pct}%)
                </span>
                <span className="font-semibold text-sage-800">
                  {formatCurrencyValue(s.revenue_inr)}
                </span>
              </div>
            </div>
            <div className="relative h-2.5 w-full overflow-hidden rounded-full bg-sage-50">
              <div
                className="h-full rounded-full bg-gradient-to-r from-sage-700 to-clay-500 transition-all duration-500"
                style={{ width: `${s.revenue_inr > 0 ? revPct : Math.max(2, s.occupancy_pct)}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

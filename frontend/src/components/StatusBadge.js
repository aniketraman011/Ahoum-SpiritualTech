export default function StatusBadge({ status }) {
  const map = {
    CONFIRMED: { label: "Confirmed", cls: "bg-emerald-50 text-emerald-800 border-emerald-200" },
    PAID: { label: "Paid", cls: "bg-emerald-50 text-emerald-800 border-emerald-200" },
    NOT_REQUIRED: { label: "Free", cls: "bg-sage-50 text-sage-800 border-sage-100" },
    PENDING_PAYMENT: { label: "Payment Pending", cls: "bg-amber-50 text-amber-800 border-amber-200" },
    PENDING: { label: "Pending", cls: "bg-amber-50 text-amber-800 border-amber-200" },
    CANCELLED: { label: "Cancelled", cls: "bg-stone-100 text-stone-600 border-stone-200" },
    EXPIRED: { label: "Expired", cls: "bg-stone-100 text-stone-600 border-stone-200" },
    FAILED: { label: "Failed", cls: "bg-red-50 text-red-700 border-red-200" },
    REFUNDED: { label: "Refunded", cls: "bg-blue-50 text-blue-700 border-blue-200" },
    PUBLISHED: { label: "Published", cls: "bg-emerald-50 text-emerald-800 border-emerald-200" },
    DRAFT: { label: "Draft", cls: "bg-stone-100 text-stone-600 border-stone-200" },
  };
  const entry = map[status] || {
    label: status || "Unknown",
    cls: "bg-stone-100 text-stone-700 border-stone-200",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide ${entry.cls}`}
    >
      {entry.label}
    </span>
  );
}

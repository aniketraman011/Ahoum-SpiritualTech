import { Compass } from "lucide-react";

export default function EmptyState({ icon: Icon = Compass, title, description, action = null }) {
  return (
    <div className="card flex flex-col items-center justify-center px-6 py-14 text-center">
      <span className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-sage-50 text-sage-700">
        <Icon className="h-6 w-6" />
      </span>
      <h3 className="font-serif text-2xl font-semibold text-ink">{title}</h3>
      {description && (
        <p className="mt-2 max-w-md text-sm leading-relaxed text-ink-muted">{description}</p>
      )}
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}

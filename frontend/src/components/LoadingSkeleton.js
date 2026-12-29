export function SessionCardSkeleton() {
  return (
    <div className="card overflow-hidden animate-pulse">
      <div className="h-48 w-full bg-sand/60" />
      <div className="space-y-3 p-5">
        <div className="h-4 w-24 rounded-full bg-sand/70" />
        <div className="h-6 w-3/4 rounded bg-sand/70" />
        <div className="h-4 w-full rounded bg-sand/50" />
        <div className="flex items-center justify-between pt-3">
          <div className="h-4 w-28 rounded bg-sand/60" />
          <div className="h-5 w-16 rounded-full bg-sand/70" />
        </div>
      </div>
    </div>
  );
}

import Link from "next/link";
import { Sparkles } from "lucide-react";
import { API_BASE } from "@/lib/api";

export default function Footer() {
  return (
    <footer className="mt-20 border-t border-sand bg-white/60">
      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-10 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div className="flex items-center gap-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-full bg-sage-700 text-ivory">
            <Sparkles className="h-3.5 w-3.5" />
          </span>
          <div>
            <p className="font-serif text-lg font-semibold text-ink">
              Ahoum SpiritualTech
            </p>
            <p className="text-xs text-ink-muted">
              Grounded sessions uniting mindfulness, psychology & contemplative wisdom.
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-5 text-xs font-medium text-ink-muted">
          <Link href="/" className="transition hover:text-sage-700">
            Catalog
          </Link>
          <Link href="/dashboard/" className="transition hover:text-sage-700">
            Dashboard
          </Link>
          <Link href="/creator/" className="transition hover:text-sage-700">
            Creator Studio
          </Link>
          <a
            href={`${API_BASE}/docs/`}
            target="_blank"
            rel="noreferrer"
            className="transition hover:text-sage-700"
          >
            API Docs
          </a>
        </div>
      </div>
    </footer>
  );
}

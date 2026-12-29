"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowRight, RefreshCw, Search, SlidersHorizontal, Sparkles, X } from "lucide-react";
import EmptyState from "@/components/EmptyState";
import { SessionCardSkeleton } from "@/components/LoadingSkeleton";
import SessionCard from "@/components/SessionCard";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { CATEGORY_LABELS } from "@/lib/format";

export default function HomePage() {
  const { isAuthenticated, isCreator } = useAuth();
  const [sessions, setSessions] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showFilters, setShowFilters] = useState(false);

  const [searchInput, setSearchInput] = useState("");
  const [minPriceInput, setMinPriceInput] = useState("");
  const [maxPriceInput, setMaxPriceInput] = useState("");
  const [filters, setFilters] = useState({
    search: "",
    category: "",
    min_price: "",
    max_price: "",
    date_from: "",
    available_only: false,
    ordering: "start_time",
  });
  const abortControllerRef = useRef(null);
  const requestSeqRef = useRef(0);

  // Debounce free-text & numeric inputs and avoid redundant state updates on mount
  useEffect(() => {
    const trimmedSearch = searchInput.trim();
    if (
      trimmedSearch === filters.search &&
      minPriceInput === filters.min_price &&
      maxPriceInput === filters.max_price
    ) {
      return;
    }
    const timer = setTimeout(() => {
      setFilters((prev) => ({
        ...prev,
        search: trimmedSearch,
        min_price: minPriceInput,
        max_price: maxPriceInput,
      }));
      setPage(1);
    }, 300);
    return () => clearTimeout(timer);
  }, [searchInput, minPriceInput, maxPriceInput, filters.search, filters.min_price, filters.max_price]);

  const fetchSessions = useCallback(async () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    const controller = new AbortController();
    abortControllerRef.current = controller;
    const reqId = ++requestSeqRef.current;

    setLoading(true);
    setError("");
    const params = new URLSearchParams();
    params.set("page", String(page));
    if (filters.search) params.set("search", filters.search);
    if (filters.category) params.set("category", filters.category);
    if (filters.min_price !== "") params.set("min_price", filters.min_price);
    if (filters.max_price !== "") params.set("max_price", filters.max_price);
    if (filters.date_from) params.set("date_from", filters.date_from);
    if (filters.available_only) params.set("available_only", "true");
    if (filters.ordering) params.set("ordering", filters.ordering);

    try {
      const data = await apiRequest(
        `/sessions/?${params.toString()}`,
        { auth: false, signal: controller.signal },
        false
      );
      if (reqId !== requestSeqRef.current) return;
      setSessions(data?.results || []);
      setCount(data?.count || 0);
    } catch (err) {
      if (err?.name === "AbortError" || reqId !== requestSeqRef.current) return;
      setError(err.message || "Unable to load sessions right now.");
    } finally {
      if (reqId === requestSeqRef.current) {
        setLoading(false);
      }
    }
  }, [filters, page]);

  useEffect(() => {
    fetchSessions();
    return () => {
      if (abortControllerRef.current) abortControllerRef.current.abort();
    };
  }, [fetchSessions]);

  const updateFilter = (key, value) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setPage(1);
  };

  const resetFilters = () => {
    setSearchInput("");
    setMinPriceInput("");
    setMaxPriceInput("");
    setFilters({
      search: "",
      category: "",
      min_price: "",
      max_price: "",
      date_from: "",
      available_only: false,
      ordering: "start_time",
    });
    setPage(1);
  };

  const totalPages = Math.max(1, Math.ceil(count / 12));
  const hasActiveFilters = Boolean(
    searchInput.trim() ||
      filters.search ||
      filters.category ||
      minPriceInput !== "" ||
      filters.min_price !== "" ||
      maxPriceInput !== "" ||
      filters.max_price !== "" ||
      filters.date_from ||
      filters.available_only
  );

  return (
    <div className="mx-auto max-w-6xl px-4 pb-12 pt-8 sm:px-6 sm:pt-12">
      {/* Editorial Hero */}
      <section className="relative overflow-hidden rounded-[2rem] border border-sand bg-gradient-to-br from-sage-900 via-sage-700 to-[#294B3E] px-6 py-12 text-ivory shadow-soft sm:px-12 sm:py-16">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-clay-500/20 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-24 left-12 h-72 w-72 rounded-full bg-ivory/10 blur-3xl"
        />

        <div className="relative max-w-2xl">
          <span className="inline-flex items-center gap-2 rounded-full border border-ivory/25 bg-ivory/10 px-3.5 py-1 text-xs font-medium tracking-wide text-ivory/95 backdrop-blur-sm">
            <Sparkles className="h-3.5 w-3.5 text-clay-100" />
            Curated Live Wellness & Inner Growth
          </span>
          <h1 className="mt-5 font-serif text-4xl font-semibold leading-[1.08] tracking-tight sm:text-6xl">
            Stillness, clarity, and guidance—booked effortlessly.
          </h1>
          <p className="mt-4 max-w-xl text-sm leading-relaxed text-ivory/80 sm:text-base">
            Join psychology-backed facilitators for breathwork, sound baths, meditation circles,
            and private 1:1 sessions designed for calm presence in a noisy world.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-3">
            <a
              href="#catalog"
              className="inline-flex items-center gap-2 rounded-full bg-ivory px-6 py-3 text-sm font-semibold text-sage-900 transition hover:bg-clay-50"
            >
              Browse Sessions
              <ArrowRight className="h-4 w-4" />
            </a>
            {!isAuthenticated ? (
              <Link
                href="/auth/"
                className="inline-flex items-center gap-2 rounded-full border border-ivory/35 bg-ivory/10 px-6 py-3 text-sm font-medium text-ivory transition hover:bg-ivory/20"
              >
                Sign in with Google
              </Link>
            ) : isCreator ? (
              <Link
                href="/creator/"
                className="inline-flex items-center gap-2 rounded-full border border-ivory/35 bg-ivory/10 px-6 py-3 text-sm font-medium text-ivory transition hover:bg-ivory/20"
              >
                Open Creator Studio
              </Link>
            ) : (
              <Link
                href="/dashboard/"
                className="inline-flex items-center gap-2 rounded-full border border-ivory/35 bg-ivory/10 px-6 py-3 text-sm font-medium text-ivory transition hover:bg-ivory/20"
              >
                View My Bookings
              </Link>
            )}
          </div>
        </div>
      </section>

      {/* Catalog Controls */}
      <section id="catalog" className="mt-12 scroll-mt-24">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="font-serif text-3xl font-semibold text-ink sm:text-4xl">
              Upcoming Sessions
            </h2>
            <p className="mt-1 text-sm text-ink-muted">
              {loading ? "Loading live availability..." : `${count} upcoming session${count === 1 ? "" : "s"} available`}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="relative flex-1 sm:w-64 sm:flex-none">
              <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-subtle" />
              <label htmlFor="catalog-search" className="sr-only">
                Search sessions or guides
              </label>
              <input
                id="catalog-search"
                name="search"
                type="search"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search sessions or guides..."
                className="input-field pl-10 pr-4"
              />
            </div>
            <button
              type="button"
              onClick={() => setShowFilters((v) => !v)}
              className={`btn-secondary px-4 ${showFilters ? "border-sage-700 bg-sage-50 text-sage-800" : ""}`}
            >
              <SlidersHorizontal className="h-4 w-4" />
              Filters
            </button>
          </div>
        </div>

        {/* Category Pills */}
        <div className="mt-5 flex gap-2 overflow-x-auto pb-2 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
          <button
            type="button"
            onClick={() => updateFilter("category", "")}
            className={`shrink-0 rounded-full border px-4 py-1.5 text-xs font-medium transition ${
              filters.category === ""
                ? "border-sage-700 bg-sage-700 text-ivory"
                : "border-sand bg-white text-ink-muted hover:border-sage-500 hover:text-ink"
            }`}
          >
            All Categories
          </button>
          {Object.entries(CATEGORY_LABELS).map(([val, label]) => (
            <button
              key={val}
              type="button"
              onClick={() => updateFilter("category", val)}
              className={`shrink-0 rounded-full border px-4 py-1.5 text-xs font-medium transition ${
                filters.category === val
                  ? "border-sage-700 bg-sage-700 text-ivory"
                  : "border-sand bg-white text-ink-muted hover:border-sage-500 hover:text-ink"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {/* Expandable Advanced Filters */}
        {showFilters && (
          <div className="card mt-3 grid gap-4 p-5 sm:grid-cols-2 lg:grid-cols-5">
            <div>
              <label htmlFor="filter-min-price" className="mb-1 block text-xs font-semibold text-ink-muted">
                Min Price (₹)
              </label>
              <input
                id="filter-min-price"
                name="min_price"
                type="number"
                min="0"
                placeholder="0"
                value={minPriceInput}
                onChange={(e) => setMinPriceInput(e.target.value)}
                className="input-field py-2"
              />
            </div>
            <div>
              <label htmlFor="filter-max-price" className="mb-1 block text-xs font-semibold text-ink-muted">
                Max Price (₹)
              </label>
              <input
                id="filter-max-price"
                name="max_price"
                type="number"
                min="0"
                placeholder="5000"
                value={maxPriceInput}
                onChange={(e) => setMaxPriceInput(e.target.value)}
                className="input-field py-2"
              />
            </div>
            <div>
              <label htmlFor="filter-date-from" className="mb-1 block text-xs font-semibold text-ink-muted">
                From Date
              </label>
              <input
                id="filter-date-from"
                name="date_from"
                type="date"
                value={filters.date_from}
                onChange={(e) => updateFilter("date_from", e.target.value)}
                className="input-field py-2"
              />
            </div>
            <div>
              <label htmlFor="filter-sort" className="mb-1 block text-xs font-semibold text-ink-muted">
                Sort By
              </label>
              <select
                id="filter-sort"
                name="ordering"
                value={filters.ordering}
                onChange={(e) => updateFilter("ordering", e.target.value)}
                className="input-field py-2"
              >
                <option value="start_time">Soonest first</option>
                <option value="price_inr">Price: Low to High</option>
                <option value="-price_inr">Price: High to Low</option>
                <option value="-created_at">Newly added</option>
              </select>
            </div>
            <div className="flex flex-col justify-end gap-2">
              <label htmlFor="filter-available" className="flex cursor-pointer items-center gap-2 text-sm text-ink">
                <input
                  id="filter-available"
                  name="available_only"
                  type="checkbox"
                  checked={filters.available_only}
                  onChange={(e) => updateFilter("available_only", e.target.checked)}
                  className="h-4 w-4 rounded border-sand accent-sage-700 focus:ring-sage-500"
                />
                Available seats only
              </label>
              {hasActiveFilters && (
                <button
                  type="button"
                  onClick={resetFilters}
                  className="inline-flex items-center gap-1 self-start text-xs font-semibold text-clay-600 hover:underline"
                >
                  <X className="h-3.5 w-3.5" />
                  Clear all filters
                </button>
              )}
            </div>
          </div>
        )}

        {/* Error State */}
        {error && (
          <div className="mt-6 flex flex-col items-start justify-between gap-3 rounded-2xl border border-red-200 bg-red-50 px-5 py-4 text-sm text-red-800 sm:flex-row sm:items-center">
            <p>{error}</p>
            <button type="button" onClick={fetchSessions} className="btn-danger px-4 py-1.5 text-xs">
              <RefreshCw className="h-3.5 w-3.5" />
              Retry
            </button>
          </div>
        )}

        {/* Grid */}
        <div className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {loading ? (
            Array.from({ length: 6 }).map((_, idx) => <SessionCardSkeleton key={idx} />)
          ) : sessions.length > 0 ? (
            sessions.map((session) => <SessionCard key={session.id} session={session} />)
          ) : (
            <div className="sm:col-span-2 lg:col-span-3">
              <EmptyState
                title="No sessions match your filters"
                description="Try widening your price range, clearing the date filter, or exploring another wellness category."
                action={
                  hasActiveFilters ? (
                    <button type="button" onClick={resetFilters} className="btn-primary">
                      Reset Filters
                    </button>
                  ) : null
                }
              />
            </div>
          )}
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="mt-10 flex items-center justify-center gap-3">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="btn-secondary px-4 py-2 text-xs"
            >
              Previous
            </button>
            <span className="text-xs font-medium text-ink-muted">
              Page {page} of {totalPages}
            </span>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="btn-secondary px-4 py-2 text-xs"
            >
              Next
            </button>
          </div>
        )}
      </section>
    </div>
  );
}

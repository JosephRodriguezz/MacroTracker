import { Link } from "react-router-dom";

export function HomePage() {
  return (
    <section className="grid gap-8 md:grid-cols-[1.2fr_0.8fr] md:items-center">
      <div>
        <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
          Phase 1 foundation
        </p>
        <h1 className="mt-3 max-w-3xl text-4xl font-bold tracking-tight text-slate-950 md:text-5xl">
          Reliable restaurant nutrition tracking for San Antonio.
        </h1>
        <p className="mt-5 max-w-2xl text-lg leading-8 text-slate-700">
          Search seeded San Antonio restaurants, view locations, and inspect source confidence
          metadata. Menu nutrition and logging features come in later phases.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            className="inline-flex rounded-md bg-emerald-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-800"
            to="/restaurants"
          >
            Search restaurants
          </Link>
          <Link
            className="inline-flex rounded-md border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-white"
            to="/food-log"
          >
            Open food log
          </Link>
        </div>
      </div>
      <div className="rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-slate-950">Phase 1 scope</h2>
        <ul className="mt-4 space-y-3 text-sm leading-6 text-slate-700">
          <li>React/Vite frontend with routing</li>
          <li>FastAPI backend with health check</li>
          <li>PostgreSQL service in Docker Compose</li>
          <li>Restaurant search API and pages</li>
        </ul>
      </div>
    </section>
  );
}

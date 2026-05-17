import { useQuery } from "@tanstack/react-query";

import { apiClient } from "../lib/api";

export function StatusPage() {
  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: apiClient.getHealth,
  });

  return (
    <section className="max-w-2xl">
      <h1 className="text-3xl font-bold tracking-tight text-slate-950">System status</h1>
      <p className="mt-3 text-slate-700">
        The health check verifies that the backend is responding and can reach the database.
      </p>

      <div className="mt-8 rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
        {healthQuery.isLoading && <p className="text-slate-700">Checking backend status...</p>}

        {healthQuery.isError && (
          <div role="alert">
            <h2 className="text-lg font-semibold text-red-700">Health check failed</h2>
            <p className="mt-2 text-sm text-slate-700">
              Confirm the backend is running at the configured API URL.
            </p>
          </div>
        )}

        {healthQuery.data && (
          <div className="grid gap-4 sm:grid-cols-2">
            <StatusCard label="API" value={healthQuery.data.status} />
            <StatusCard label="Database" value={healthQuery.data.database} />
          </div>
        )}
      </div>
    </section>
  );
}

function StatusCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-emerald-200 bg-emerald-50 p-4">
      <p className="text-sm font-medium text-emerald-800">{label}</p>
      <p className="mt-2 text-2xl font-bold uppercase tracking-wide text-emerald-900">{value}</p>
    </div>
  );
}

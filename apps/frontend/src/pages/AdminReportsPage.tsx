import type { FormEvent } from "react";
import { useState } from "react";

import type { UserReport, UserReportStatus } from "@satx-calorie/shared";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { apiClient } from "../lib/api";
import { formatAmount, formatCalories, formatSourceType, sourceBadgeClass } from "../lib/format";

const statuses: UserReportStatus[] = ["open", "reviewed", "resolved", "dismissed"];

export function AdminReportsPage() {
  const [statusFilter, setStatusFilter] = useState<UserReportStatus | "all">("open");
  const queryClient = useQueryClient();
  const reportsQuery = useQuery({
    queryKey: ["admin-user-reports", statusFilter],
    queryFn: () => apiClient.getAdminUserReports(statusFilter === "all" ? undefined : statusFilter),
  });
  const updateMutation = useMutation({
    mutationFn: ({
      id,
      notes,
      status,
    }: {
      id: string;
      notes: string | null;
      status: UserReportStatus;
    }) => apiClient.updateAdminUserReport(id, status, notes),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-user-reports"] }),
  });

  return (
    <section className="space-y-6">
      <div>
        <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
          Admin reports
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">
          Review user nutrition reports
        </h1>
        <p className="mt-3 max-w-3xl text-slate-700">
          User reports flag potentially incorrect nutrition data. Status updates do not change
          public nutrition values.
        </p>
      </div>

      <label className="grid max-w-xs gap-1 text-sm font-medium text-slate-700">
        Status filter
        <select
          className="h-10 rounded-md border border-slate-300 bg-white px-3 text-sm text-slate-950"
          onChange={(event) => setStatusFilter(event.currentTarget.value as UserReportStatus | "all")}
          value={statusFilter}
        >
          <option value="all">All reports</option>
          {statuses.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </label>

      {reportsQuery.isLoading && (
        <StateBlock title="Loading reports" body="Fetching user-submitted nutrition reports." />
      )}
      {reportsQuery.isError && (
        <StateBlock
          tone="error"
          title="Could not load reports"
          body="Confirm the backend is running and migrations are current."
        />
      )}
      {reportsQuery.data?.items.length === 0 && (
        <StateBlock title="No reports found" body="There are no reports for this status filter." />
      )}
      {reportsQuery.data && reportsQuery.data.items.length > 0 && (
        <div className="space-y-4">
          <p className="text-sm text-slate-700">
            Showing {reportsQuery.data.items.length} of {reportsQuery.data.total} reports.
          </p>
          {reportsQuery.data.items.map((report) => (
            <ReportCard
              key={report.id}
              onUpdate={(status, notes) =>
                updateMutation.mutate({ id: report.id, status, notes })
              }
              pending={updateMutation.isPending}
              report={report}
            />
          ))}
        </div>
      )}
    </section>
  );
}

function ReportCard({
  onUpdate,
  pending,
  report,
}: {
  onUpdate: (status: UserReportStatus, notes: string | null) => void;
  pending: boolean;
  report: UserReport;
}) {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const status = String(formData.get("status") ?? report.status) as UserReportStatus;
    const notes = String(formData.get("notes") ?? "").trim();
    onUpdate(status, notes || report.notes);
  }

  return (
    <article className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
      <div className="grid gap-4 lg:grid-cols-[1fr_auto]">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Link
              className="text-xl font-semibold text-emerald-800 hover:text-emerald-900"
              to={`/menu-items/${report.menu_item_id}`}
            >
              {report.menu_item_name}
            </Link>
            <span
              className={`rounded-full border px-2.5 py-1 text-xs font-semibold ${sourceBadgeClass(
                report.source_type,
                report.source_type === "estimated",
              )}`}
            >
              {formatSourceType(report.source_type)}
            </span>
          </div>
          <p className="mt-1 text-sm text-slate-700">
            {report.restaurant_name ?? "Unknown restaurant"} · {report.report_type} · {report.status}
          </p>
          {report.notes && (
            <p className="mt-3 rounded-md border border-slate-200 bg-slate-50 p-3 text-sm text-slate-800">
              {report.notes}
            </p>
          )}
          <div className="mt-3 grid gap-2 text-sm sm:grid-cols-4">
            <Value label="Calories" value={formatCalories(report.current_calories)} />
            <Value label="Protein" value={formatAmount(report.current_protein_g, "g")} />
            <Value label="Carbs" value={formatAmount(report.current_carbs_g, "g")} />
            <Value label="Fat" value={formatAmount(report.current_fat_g, "g")} />
          </div>
        </div>

        <form className="grid min-w-56 gap-2" onSubmit={handleSubmit}>
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Status
            <select
              className="h-10 rounded-md border border-slate-300 bg-white px-3 text-sm text-slate-950"
              defaultValue={report.status}
              name="status"
            >
              {statuses.map((status) => (
                <option key={status} value={status}>
                  {status}
                </option>
              ))}
            </select>
          </label>
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Admin note
            <textarea
              className="min-h-20 rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-950"
              defaultValue={report.notes ?? ""}
              maxLength={1000}
              name="notes"
            />
          </label>
          <button
            className="rounded-md bg-emerald-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:opacity-60"
            disabled={pending}
          >
            Update report
          </button>
        </form>
      </div>
    </article>
  );
}

function Value({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-slate-200 bg-slate-50 p-2">
      <p className="font-medium text-slate-600">{label}</p>
      <p className="text-slate-950">{value}</p>
    </div>
  );
}

function StateBlock({
  body,
  title,
  tone = "neutral",
}: {
  body: string;
  title: string;
  tone?: "neutral" | "error";
}) {
  const toneClass =
    tone === "error" ? "border-red-200 bg-red-50 text-red-900" : "border-slate-200 bg-white";

  return (
    <div
      className={`rounded-lg border p-6 shadow-sm ${toneClass}`}
      role={tone === "error" ? "alert" : undefined}
    >
      <h2 className="text-lg font-semibold">{title}</h2>
      <p className="mt-2 text-sm text-slate-700">{body}</p>
    </div>
  );
}

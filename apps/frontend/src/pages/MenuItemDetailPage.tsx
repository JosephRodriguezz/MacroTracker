import type { FormEvent } from "react";
import { useState } from "react";

import type { UserReportType } from "@satx-calorie/shared";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";

import { apiClient } from "../lib/api";
import { todayDateString } from "../lib/date";
import { formatAmount, formatCalories, sourceBadgeClass } from "../lib/format";

export function MenuItemDetailPage() {
  const { menuItemId } = useParams();
  const queryClient = useQueryClient();
  const today = todayDateString();
  const [showReportForm, setShowReportForm] = useState(false);

  const menuItemQuery = useQuery({
    queryKey: ["menu-item", menuItemId],
    queryFn: () => apiClient.getMenuItem(menuItemId ?? ""),
    enabled: Boolean(menuItemId),
  });
  const nutritionQuery = useQuery({
    queryKey: ["menu-item-nutrition", menuItemId],
    queryFn: () => apiClient.getMenuItemNutrition(menuItemId ?? ""),
    enabled: Boolean(menuItemId),
    retry: false,
  });
  const addFoodLogItemMutation = useMutation({
    mutationFn: () => apiClient.addFoodLogItem(today, menuItemId ?? "", "1"),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["food-log", today] }),
  });
  const reportMutation = useMutation({
    mutationFn: ({
      notes,
      reportType,
    }: {
      notes: string | null;
      reportType: UserReportType;
    }) =>
      apiClient.createUserReport(menuItemId ?? "", {
        notes,
        report_type: reportType,
      }),
    onSuccess: () => setShowReportForm(false),
  });

  function handleReportSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const reportType = String(formData.get("report_type") ?? "incorrect_macros") as UserReportType;
    const rawNotes = String(formData.get("notes") ?? "").trim();
    reportMutation.mutate({ reportType, notes: rawNotes || null });
  }

  if (menuItemQuery.isLoading) {
    return <StateBlock title="Loading menu item" body="Fetching menu item details." />;
  }

  if (menuItemQuery.isError || !menuItemQuery.data) {
    return (
      <StateBlock
        tone="error"
        title="Could not load menu item"
        body="The menu item may not exist, or the backend may be unavailable."
      />
    );
  }

  const menuItem = menuItemQuery.data;
  const nutrition = nutritionQuery.data;

  return (
    <section className="space-y-6">
      <Link
        className="text-sm font-medium text-emerald-800 hover:text-emerald-900"
        to={`/restaurants/${menuItem.restaurant_id}`}
      >
        Back to restaurant
      </Link>

      <div className="rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
          Menu item
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">{menuItem.name}</h1>
        <p className="mt-2 text-slate-700">
          {menuItem.restaurant_name ?? "Restaurant"} · {menuItem.category ?? "Uncategorized"}
        </p>
        {menuItem.description && <p className="mt-4 text-slate-700">{menuItem.description}</p>}
        <button
          className="mt-5 rounded-md bg-emerald-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:cursor-not-allowed disabled:opacity-60"
          disabled={!menuItemId || addFoodLogItemMutation.isPending}
          onClick={() => addFoodLogItemMutation.mutate()}
          type="button"
        >
          Add to today's log
        </button>
        {addFoodLogItemMutation.isSuccess && (
          <p className="mt-3 text-sm font-medium text-emerald-800">Added to today's food log.</p>
        )}
      </div>

      {nutritionQuery.isLoading && (
        <StateBlock title="Loading nutrition" body="Checking available nutrition facts." />
      )}

      {nutritionQuery.isError && (
        <StateBlock
          title="Nutrition not available"
          body="Seed data does not include nutrition facts for this item. No values are shown until sourced data exists."
        />
      )}

      {nutrition && (
        <div className="rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
            <div>
              <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
                Nutrition
              </p>
              <h2 className="mt-2 text-2xl font-bold text-slate-950">
                {formatCalories(nutrition.calories)}
              </h2>
              {nutrition.serving_size && (
                <p className="mt-1 text-sm text-slate-700">Serving size: {nutrition.serving_size}</p>
              )}
            </div>
            <span
              className={`inline-flex w-fit rounded-full border px-3 py-1 text-sm font-semibold ${sourceBadgeClass(
                nutrition.metadata.source_type,
                nutrition.metadata.is_estimated,
              )}`}
            >
              {nutrition.metadata.label}
            </span>
          </div>

          {nutrition.metadata.warning && (
            <p className="mt-4 rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
              {nutrition.metadata.warning}
            </p>
          )}

          <div className="mt-6 grid gap-3 sm:grid-cols-3">
            <MacroCard label="Protein" value={formatAmount(nutrition.protein_g, "g")} />
            <MacroCard label="Carbs" value={formatAmount(nutrition.carbs_g, "g")} />
            <MacroCard label="Fat" value={formatAmount(nutrition.fat_g, "g")} />
          </div>

          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <MacroCard label="Fiber" value={formatAmount(nutrition.fiber_g, "g")} />
            <MacroCard label="Sugar" value={formatAmount(nutrition.sugar_g, "g")} />
            <MacroCard label="Sodium" value={formatAmount(nutrition.sodium_mg, "mg")} />
            <MacroCard label="Cholesterol" value={formatAmount(nutrition.cholesterol_mg, "mg")} />
          </div>

          {nutrition.metadata.source_url && (
            <a
              className="mt-6 inline-flex text-sm font-medium text-emerald-800 hover:text-emerald-900"
              href={nutrition.metadata.source_url}
              rel="noreferrer"
              target="_blank"
            >
              View nutrition source
            </a>
          )}

          <div className="mt-6 border-t border-slate-200 pt-5">
            <button
              className="rounded-md border border-amber-300 bg-amber-50 px-4 py-2 text-sm font-semibold text-amber-900 transition hover:bg-amber-100"
              onClick={() => setShowReportForm((isOpen) => !isOpen)}
              type="button"
            >
              Report incorrect nutrition
            </button>
            {reportMutation.isSuccess && (
              <p className="mt-3 text-sm font-medium text-emerald-800">
                Report submitted for admin review.
              </p>
            )}
            {reportMutation.isError && (
              <p className="mt-3 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-900">
                Could not submit report. A matching open report may already exist.
              </p>
            )}
            {showReportForm && (
              <form
                className="mt-4 grid gap-3 rounded-md border border-slate-200 bg-slate-50 p-4"
                onSubmit={handleReportSubmit}
              >
                <label className="grid gap-1 text-sm font-medium text-slate-700">
                  What looks wrong?
                  <select
                    className="h-10 rounded-md border border-slate-300 bg-white px-3 text-sm text-slate-950"
                    name="report_type"
                  >
                    <option value="incorrect_calories">Calories are incorrect</option>
                    <option value="incorrect_macros">Macros are incorrect</option>
                    <option value="other">Other nutrition issue</option>
                  </select>
                </label>
                <label className="grid gap-1 text-sm font-medium text-slate-700">
                  Optional note
                  <textarea
                    className="min-h-24 rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-950"
                    maxLength={1000}
                    name="notes"
                    placeholder="Add source details or what should be corrected."
                  />
                </label>
                <button
                  className="w-fit rounded-md bg-emerald-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:opacity-60"
                  disabled={reportMutation.isPending}
                >
                  Submit report
                </button>
              </form>
            )}
          </div>
        </div>
      )}
    </section>
  );
}

function MacroCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-slate-200 bg-slate-50 p-4">
      <p className="text-sm font-medium text-slate-600">{label}</p>
      <p className="mt-1 text-lg font-semibold text-slate-950">{value}</p>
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
      <h1 className="text-lg font-semibold">{title}</h1>
      <p className="mt-2 text-sm text-slate-700">{body}</p>
    </div>
  );
}

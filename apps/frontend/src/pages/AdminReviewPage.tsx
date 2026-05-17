import type { FormEvent } from "react";
import { useState } from "react";

import type { AdminReviewDecisionPayload, AdminReviewItem, SourceType } from "@satx-calorie/shared";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiClient } from "../lib/api";
import { formatConfidence, formatSourceType, sourceBadgeClass } from "../lib/format";

const sourceTypes: SourceType[] = [
  "verified_official",
  "scraped_official",
  "estimated",
  "user_submitted",
  "unknown",
];

export function AdminReviewPage() {
  const queryClient = useQueryClient();
  const [rejectingId, setRejectingId] = useState<string | null>(null);
  const reviewQueueQuery = useQuery({
    queryKey: ["admin-review-queue"],
    queryFn: apiClient.getAdminReviewQueue,
  });

  const invalidateReviewQueue = () =>
    queryClient.invalidateQueries({ queryKey: ["admin-review-queue"] });

  const editMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: AdminReviewDecisionPayload }) =>
      apiClient.editAdminReviewItem(id, payload),
    onSuccess: invalidateReviewQueue,
  });
  const approveMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: AdminReviewDecisionPayload }) =>
      apiClient.approveAdminReviewItem(id, payload),
    onSuccess: invalidateReviewQueue,
  });
  const rejectMutation = useMutation({
    mutationFn: ({ id, decisionNotes }: { id: string; decisionNotes: string }) =>
      apiClient.rejectAdminReviewItem(id, decisionNotes),
    onSuccess: () => {
      setRejectingId(null);
      invalidateReviewQueue();
    },
  });

  return (
    <section className="space-y-6">
      <div>
        <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
          Admin review
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">
          Review pending nutrition data
        </h1>
        <p className="mt-3 max-w-3xl text-slate-700">
          Compare extracted values against the stored source page. Approving publishes data;
          editing or rejecting logs an admin action.
        </p>
      </div>

      {reviewQueueQuery.isLoading && (
        <StateBlock title="Loading review queue" body="Fetching pending scraped and submitted items." />
      )}

      {reviewQueueQuery.isError && (
        <StateBlock
          tone="error"
          title="Could not load review queue"
          body="Confirm the backend is running and migrations are current."
        />
      )}

      {reviewQueueQuery.data?.items.length === 0 && (
        <StateBlock title="No pending items" body="There are no nutrition items waiting for review." />
      )}

      {reviewQueueQuery.data && reviewQueueQuery.data.items.length > 0 && (
        <div className="space-y-5">
          <p className="text-sm text-slate-700">
            Showing {reviewQueueQuery.data.items.length} of {reviewQueueQuery.data.total} pending
            items.
          </p>
          {reviewQueueQuery.data.items.map((item) => (
            <ReviewItemCard
              editPending={editMutation.isPending}
              item={item}
              key={item.id}
              onApprove={(payload) => approveMutation.mutate({ id: item.id, payload })}
              onEdit={(payload) => editMutation.mutate({ id: item.id, payload })}
              onReject={(decisionNotes) =>
                rejectMutation.mutate({ id: item.id, decisionNotes })
              }
              rejectPending={rejectMutation.isPending && rejectingId === item.id}
              rejecting={rejectingId === item.id}
              setRejecting={(isRejecting) => setRejectingId(isRejecting ? item.id : null)}
              submitPending={approveMutation.isPending}
            />
          ))}
        </div>
      )}
    </section>
  );
}

function ReviewItemCard({
  editPending,
  item,
  onApprove,
  onEdit,
  onReject,
  rejectPending,
  rejecting,
  setRejecting,
  submitPending,
}: {
  editPending: boolean;
  item: AdminReviewItem;
  onApprove: (payload: AdminReviewDecisionPayload) => void;
  onEdit: (payload: AdminReviewDecisionPayload) => void;
  onReject: (decisionNotes: string) => void;
  rejectPending: boolean;
  rejecting: boolean;
  setRejecting: (isRejecting: boolean) => void;
  submitPending: boolean;
}) {
  function buildPayload(form: HTMLFormElement): AdminReviewDecisionPayload {
    const formData = new FormData(form);
    const sourceType = String(formData.get("source_type") ?? "unknown") as SourceType;
    return {
      proposed_name: String(formData.get("proposed_name") ?? "").trim(),
      category: nullableString(formData.get("category")),
      description: nullableString(formData.get("description")),
      price_cents: nullableNumber(formData.get("price_cents")),
      source_type: sourceType,
      confidence_score: nullableString(formData.get("confidence_score")),
      decision_notes: nullableString(formData.get("decision_notes")),
      proposed_nutrition: {
        serving_size: nullableString(formData.get("serving_size")),
        calories: nullableNumber(formData.get("calories")),
        protein_g: nullableString(formData.get("protein_g")),
        carbs_g: nullableString(formData.get("carbs_g")),
        fat_g: nullableString(formData.get("fat_g")),
        saturated_fat_g: nullableString(formData.get("saturated_fat_g")),
        trans_fat_g: nullableString(formData.get("trans_fat_g")),
        fiber_g: nullableString(formData.get("fiber_g")),
        sugar_g: nullableString(formData.get("sugar_g")),
        sodium_mg: nullableString(formData.get("sodium_mg")),
        cholesterol_mg: nullableString(formData.get("cholesterol_mg")),
        is_estimated: sourceType === "estimated" || formData.get("is_estimated") === "on",
        source_url: nullableString(formData.get("source_url")),
      },
    };
  }

  function handleEdit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onEdit(buildPayload(event.currentTarget));
  }

  function handleApprove(event: FormEvent<HTMLButtonElement>) {
    const form = event.currentTarget.form;
    if (form) {
      onApprove(buildPayload(form));
    }
  }

  return (
    <article className="overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
      <div className="grid gap-5 p-5 lg:grid-cols-[1fr_1fr]">
        <div className="space-y-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-xl font-semibold text-slate-950">
                {item.proposed_name ?? "Unnamed item"}
              </h2>
              <span
                className={`rounded-full border px-2.5 py-1 text-xs font-semibold ${sourceBadgeClass(
                  item.source_type,
                  item.source_type === "estimated",
                )}`}
              >
                {formatSourceType(item.source_type)}
              </span>
            </div>
            <p className="mt-2 text-sm text-slate-700">
              {item.restaurant_name ?? "No restaurant linked"} · Confidence{" "}
              {item.extraction_confidence === null
                ? "Unknown"
                : formatConfidence(item.extraction_confidence)}
            </p>
          </div>

          <MetadataList item={item} />
          <ExtractedValues item={item} />
        </div>

        <div className="space-y-4">
          <div>
            <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
              Source page
            </h3>
            {item.source_url ? (
              <a
                className="mt-2 block break-all text-sm font-medium text-emerald-800 hover:text-emerald-900"
                href={item.source_url}
                rel="noreferrer"
                target="_blank"
              >
                {item.source_url}
              </a>
            ) : (
              <p className="mt-2 text-sm text-slate-700">No source URL available.</p>
            )}
          </div>
          <pre className="max-h-80 overflow-auto whitespace-pre-wrap rounded-md bg-slate-950 p-4 text-xs leading-5 text-slate-100">
            {item.raw_source_text ?? "No raw source text stored."}
          </pre>
        </div>
      </div>

      <form className="border-t border-slate-200 bg-slate-50 p-5" onSubmit={handleEdit}>
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
          <TextField defaultValue={item.proposed_name ?? ""} label="Name" name="proposed_name" />
          <TextField
            defaultValue={reviewEditValue(item, "category")}
            label="Category"
            name="category"
          />
          <TextField
            defaultValue={reviewEditValue(item, "price_cents")}
            label="Price cents"
            name="price_cents"
            type="number"
          />
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Source type
            <select
              className="h-10 rounded-md border border-slate-300 bg-white px-3 text-sm text-slate-950"
              defaultValue={item.source_type}
              name="source_type"
            >
              {sourceTypes.map((sourceType) => (
                <option key={sourceType} value={sourceType}>
                  {formatSourceType(sourceType)}
                </option>
              ))}
            </select>
          </label>
          <TextField
            defaultValue={String(item.extraction_confidence ?? "")}
            label="Confidence"
            max="1"
            min="0"
            name="confidence_score"
            step="0.01"
            type="number"
          />
          <TextField
            defaultValue={nutritionValue(item, "serving_size")}
            label="Serving size"
            name="serving_size"
          />
          <TextField
            defaultValue={nutritionValue(item, "calories")}
            label="Calories"
            name="calories"
            type="number"
          />
          <TextField
            defaultValue={nutritionValue(item, "protein_g")}
            label="Protein g"
            name="protein_g"
            step="0.01"
            type="number"
          />
          <TextField
            defaultValue={nutritionValue(item, "carbs_g")}
            label="Carbs g"
            name="carbs_g"
            step="0.01"
            type="number"
          />
          <TextField
            defaultValue={nutritionValue(item, "fat_g")}
            label="Fat g"
            name="fat_g"
            step="0.01"
            type="number"
          />
          <TextField
            defaultValue={nutritionValue(item, "sodium_mg")}
            label="Sodium mg"
            name="sodium_mg"
            step="0.01"
            type="number"
          />
          <TextField
            defaultValue={nutritionValue(item, "fiber_g")}
            label="Fiber g"
            name="fiber_g"
            step="0.01"
            type="number"
          />
          <TextField
            defaultValue={nutritionValue(item, "saturated_fat_g")}
            label="Sat fat g"
            name="saturated_fat_g"
            step="0.01"
            type="number"
          />
          <TextField
            defaultValue={nutritionValue(item, "trans_fat_g")}
            label="Trans fat g"
            name="trans_fat_g"
            step="0.01"
            type="number"
          />
          <TextField
            defaultValue={nutritionValue(item, "sugar_g")}
            label="Sugar g"
            name="sugar_g"
            step="0.01"
            type="number"
          />
          <TextField
            defaultValue={nutritionValue(item, "cholesterol_mg")}
            label="Cholesterol mg"
            name="cholesterol_mg"
            step="0.01"
            type="number"
          />
          <TextField
            defaultValue={nutritionValue(item, "source_url") || item.source_url || ""}
            label="Nutrition source URL"
            name="source_url"
          />
          <label className="flex items-center gap-2 self-end text-sm font-medium text-amber-900">
            <input
              defaultChecked={Boolean(item.proposed_nutrition_json?.is_estimated)}
              name="is_estimated"
              type="checkbox"
            />
            Estimated
          </label>
        </div>
        <label className="mt-3 grid gap-1 text-sm font-medium text-slate-700">
          Description
          <textarea
            className="min-h-20 rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-950"
            defaultValue={reviewEditValue(item, "description")}
            name="description"
          />
        </label>
        <label className="mt-3 grid gap-1 text-sm font-medium text-slate-700">
          Decision notes
          <textarea
            className="min-h-20 rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-950"
            defaultValue={item.decision_notes ?? ""}
            name="decision_notes"
          />
        </label>
        <div className="mt-4 flex flex-wrap gap-2">
          <button
            className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-100"
            disabled={editPending}
          >
            Save edits
          </button>
          <button
            className="rounded-md bg-emerald-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:opacity-60"
            disabled={submitPending}
            onClick={handleApprove}
            type="button"
          >
            Approve and publish
          </button>
          <button
            className="rounded-md border border-red-200 bg-white px-4 py-2 text-sm font-semibold text-red-700 transition hover:bg-red-50"
            onClick={() => setRejecting(!rejecting)}
            type="button"
          >
            {rejecting ? "Cancel reject" : "Reject"}
          </button>
        </div>
      </form>

      {rejecting && (
        <RejectBox
          onReject={onReject}
          pending={rejectPending}
        />
      )}
    </article>
  );
}

function MetadataList({ item }: { item: AdminReviewItem }) {
  return (
    <dl className="grid gap-2 rounded-md border border-slate-200 bg-slate-50 p-3 text-sm">
      <div>
        <dt className="font-semibold text-slate-600">Status</dt>
        <dd className="text-slate-900">{item.status}</dd>
      </div>
      <div>
        <dt className="font-semibold text-slate-600">Raw extracted text</dt>
        <dd className="text-slate-900">{rawText(item)}</dd>
      </div>
      {item.source_type === "estimated" && (
        <div className="rounded-md border border-amber-200 bg-amber-50 p-2 text-amber-900">
          Estimated data must remain visibly labeled after approval.
        </div>
      )}
    </dl>
  );
}

function ExtractedValues({ item }: { item: AdminReviewItem }) {
  const nutrition = item.proposed_nutrition_json ?? {};
  return (
    <div>
      <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
        Extracted values
      </h3>
      <div className="mt-2 grid gap-2 text-sm sm:grid-cols-2">
        {Object.entries(nutrition).map(([key, value]) => (
          <div className="rounded-md border border-slate-200 bg-white p-2" key={key}>
            <span className="font-medium text-slate-600">{key}</span>:{" "}
            <span className="text-slate-950">{value === null ? "Missing" : String(value)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function RejectBox({
  onReject,
  pending,
}: {
  onReject: (decisionNotes: string) => void;
  pending: boolean;
}) {
  const [notes, setNotes] = useState("");
  return (
    <div className="border-t border-red-100 bg-red-50 p-5">
      <label className="grid gap-1 text-sm font-medium text-red-900">
        Rejection reason
        <textarea
          className="min-h-20 rounded-md border border-red-200 px-3 py-2 text-sm text-slate-950"
          onChange={(event) => setNotes(event.currentTarget.value)}
          value={notes}
        />
      </label>
      <button
        className="mt-3 rounded-md bg-red-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-red-800 disabled:opacity-60"
        disabled={pending || !notes.trim()}
        onClick={() => onReject(notes)}
        type="button"
      >
        Confirm rejection
      </button>
    </div>
  );
}

function TextField({
  defaultValue,
  label,
  name,
  type = "text",
  ...inputProps
}: {
  defaultValue: string;
  label: string;
  name: string;
  type?: string;
  max?: string;
  min?: string;
  step?: string;
}) {
  return (
    <label className="grid gap-1 text-sm font-medium text-slate-700">
      {label}
      <input
        className="h-10 rounded-md border border-slate-300 px-3 text-sm text-slate-950"
        defaultValue={defaultValue}
        name={name}
        type={type}
        {...inputProps}
      />
    </label>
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
    <div className={`rounded-lg border p-6 shadow-sm ${toneClass}`} role={tone === "error" ? "alert" : undefined}>
      <h2 className="text-lg font-semibold">{title}</h2>
      <p className="mt-2 text-sm text-slate-700">{body}</p>
    </div>
  );
}

function nullableString(value: FormDataEntryValue | null): string | null {
  if (typeof value !== "string") {
    return null;
  }
  const trimmed = value.trim();
  return trimmed ? trimmed : null;
}

function nullableNumber(value: FormDataEntryValue | null): number | null {
  const text = nullableString(value);
  if (text === null) {
    return null;
  }
  const numericValue = Number(text);
  return Number.isNaN(numericValue) ? null : numericValue;
}

function nutritionValue(item: AdminReviewItem, key: keyof NonNullable<AdminReviewItem["proposed_nutrition_json"]>) {
  const value = item.proposed_nutrition_json?.[key];
  return value === null || value === undefined ? "" : String(value);
}

function reviewEditValue(item: AdminReviewItem, key: string): string {
  const reviewEdit = item.raw_payload?.review_edit;
  if (!reviewEdit || typeof reviewEdit !== "object") {
    return "";
  }
  const value = (reviewEdit as Record<string, unknown>)[key];
  return value === null || value === undefined ? "" : String(value);
}

function rawText(item: AdminReviewItem): string {
  const rawValue = item.raw_payload?.raw_text;
  return typeof rawValue === "string" ? rawValue : "No extracted text available.";
}

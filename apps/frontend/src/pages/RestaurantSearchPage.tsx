import type { FormEvent } from "react";

import type { RestaurantSummary } from "@satx-calorie/shared";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";

import { apiClient, type RestaurantSearchParams } from "../lib/api";
import { formatConfidence, formatSourceType } from "../lib/format";

const pageSize = 10;

export function RestaurantSearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const search = searchParams.get("search") ?? "";
  const cuisineType = searchParams.get("cuisine_type") ?? "";
  const category = searchParams.get("category") ?? "";
  const sort = searchParams.get("sort") === "-name" ? "-name" : "name";
  const page = Number(searchParams.get("page") ?? "1");

  const queryParams: RestaurantSearchParams = {
    search: search || undefined,
    cuisineType: cuisineType || undefined,
    category: category || undefined,
    page: Number.isFinite(page) && page > 0 ? page : 1,
    pageSize,
    sort,
  };

  const restaurantsQuery = useQuery({
    queryKey: ["restaurants", queryParams],
    queryFn: () => apiClient.searchRestaurants(queryParams),
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const nextParams = new URLSearchParams();
    setParam(nextParams, "search", formData.get("search"));
    setParam(nextParams, "cuisine_type", formData.get("cuisine_type"));
    setParam(nextParams, "category", formData.get("category"));
    setParam(nextParams, "sort", formData.get("sort"));
    nextParams.set("page", "1");
    setSearchParams(nextParams);
  }

  function setPage(nextPage: number) {
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set("page", String(nextPage));
    setSearchParams(nextParams);
  }

  return (
    <section className="space-y-6">
      <div>
        <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
          Restaurant search
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">
          Find San Antonio restaurants
        </h1>
        <p className="mt-3 max-w-2xl text-slate-700">
          Search seeded restaurant data by name, cuisine, or menu category. Nutrition and logging
          features are intentionally reserved for later phases.
        </p>
      </div>

      <form
        className="grid gap-3 rounded-lg border border-slate-200 bg-white p-4 shadow-sm md:grid-cols-[1fr_0.8fr_0.8fr_auto_auto]"
        onSubmit={handleSubmit}
      >
        <SearchInput defaultValue={search} label="Name" name="search" placeholder="Mi Tierra" />
        <SearchInput
          defaultValue={cuisineType}
          label="Cuisine"
          name="cuisine_type"
          placeholder="Mexican"
        />
        <SearchInput defaultValue={category} label="Category" name="category" placeholder="Tacos" />
        <label className="grid gap-1 text-sm font-medium text-slate-700">
          Sort
          <select
            className="h-10 rounded-md border border-slate-300 bg-white px-3 text-sm text-slate-950"
            defaultValue={sort}
            name="sort"
          >
            <option value="name">Name A-Z</option>
            <option value="-name">Name Z-A</option>
          </select>
        </label>
        <button className="h-10 self-end rounded-md bg-emerald-700 px-4 text-sm font-semibold text-white transition hover:bg-emerald-800">
          Search
        </button>
      </form>

      {restaurantsQuery.isLoading && (
        <StateMessage title="Loading restaurants" body="Checking the seeded restaurant list." />
      )}

      {restaurantsQuery.isError && (
        <StateMessage
          tone="error"
          title="Could not load restaurants"
          body="Confirm the backend is running and the database has been migrated."
        />
      )}

      {restaurantsQuery.data?.items.length === 0 && (
        <StateMessage
          title="No restaurants found"
          body="Try a broader restaurant name, cuisine, or category filter."
        />
      )}

      {restaurantsQuery.data && restaurantsQuery.data.items.length > 0 && (
        <div className="space-y-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-sm text-slate-700">
              Showing {restaurantsQuery.data.items.length} of {restaurantsQuery.data.total}
              restaurants
            </p>
            <Pagination
              page={restaurantsQuery.data.page}
              pages={restaurantsQuery.data.pages}
              onPageChange={setPage}
            />
          </div>
          <div className="grid gap-4">
            {restaurantsQuery.data.items.map((restaurant) => (
              <RestaurantResult key={restaurant.id} restaurant={restaurant} />
            ))}
          </div>
        </div>
      )}
    </section>
  );
}

function SearchInput({
  defaultValue,
  label,
  name,
  placeholder,
}: {
  defaultValue: string;
  label: string;
  name: string;
  placeholder: string;
}) {
  return (
    <label className="grid gap-1 text-sm font-medium text-slate-700">
      {label}
      <input
        className="h-10 rounded-md border border-slate-300 px-3 text-sm text-slate-950 placeholder:text-slate-400"
        defaultValue={defaultValue}
        name={name}
        placeholder={placeholder}
        type="search"
      />
    </label>
  );
}

function RestaurantResult({ restaurant }: { restaurant: RestaurantSummary }) {
  return (
    <article className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <Link
            className="text-xl font-semibold text-emerald-800 hover:text-emerald-900"
            to={`/restaurants/${restaurant.id}`}
          >
            {restaurant.name}
          </Link>
          <p className="mt-1 text-sm text-slate-700">
            {restaurant.cuisine_type ?? "Cuisine not listed"} · {restaurant.location_count}
            {restaurant.location_count === 1 ? " location" : " locations"}
          </p>
        </div>
        <div className="text-sm text-slate-700 sm:text-right">
          <p>Confidence {formatConfidence(restaurant.metadata.confidence_score)}</p>
          <p>{restaurant.metadata.source_types.map(formatSourceType).join(", ")}</p>
        </div>
      </div>
    </article>
  );
}

function Pagination({
  page,
  pages,
  onPageChange,
}: {
  page: number;
  pages: number;
  onPageChange: (page: number) => void;
}) {
  return (
    <div className="flex items-center gap-2">
      <button
        className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
        type="button"
      >
        Previous
      </button>
      <span className="text-sm text-slate-700">
        Page {page} of {pages}
      </span>
      <button
        className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
        disabled={page >= pages}
        onClick={() => onPageChange(page + 1)}
        type="button"
      >
        Next
      </button>
    </div>
  );
}

function StateMessage({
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

function setParam(params: URLSearchParams, key: string, value: FormDataEntryValue | null) {
  if (typeof value === "string" && value.trim()) {
    params.set(key, value.trim());
  }
}

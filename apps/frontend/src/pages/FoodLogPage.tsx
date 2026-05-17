import type { FormEvent } from "react";
import { useState } from "react";

import type { FoodLogItem, FoodLogTotals } from "@satx-calorie/shared";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";

import { apiClient } from "../lib/api";
import { todayDateString } from "../lib/date";
import { formatAmount, formatCalories } from "../lib/format";

export function FoodLogPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedDate = searchParams.get("date") ?? todayDateString();
  const [selectedRestaurantId, setSelectedRestaurantId] = useState("");
  const queryClient = useQueryClient();

  const restaurantsQuery = useQuery({
    queryKey: ["restaurants", "food-log-picker"],
    queryFn: () => apiClient.searchRestaurants({ pageSize: 100, sort: "name" }),
  });
  const menuItemsQuery = useQuery({
    queryKey: ["restaurant-menu-items", selectedRestaurantId],
    queryFn: () => apiClient.getRestaurantMenuItems(selectedRestaurantId),
    enabled: Boolean(selectedRestaurantId),
  });
  const foodLogQuery = useQuery({
    queryKey: ["food-log", selectedDate],
    queryFn: () => apiClient.getFoodLog(selectedDate),
  });

  const addMutation = useMutation({
    mutationFn: ({ menuItemId, quantity }: { menuItemId: string; quantity: string }) =>
      apiClient.addFoodLogItem(selectedDate, menuItemId, quantity),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["food-log", selectedDate] }),
  });
  const updateMutation = useMutation({
    mutationFn: ({ itemId, quantity }: { itemId: string; quantity: string }) =>
      apiClient.updateFoodLogItem(itemId, quantity),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["food-log", selectedDate] }),
  });
  const deleteMutation = useMutation({
    mutationFn: apiClient.deleteFoodLogItem,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["food-log", selectedDate] }),
  });

  function handleDateChange(event: FormEvent<HTMLInputElement>) {
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set("date", event.currentTarget.value);
    setSearchParams(nextParams);
  }

  function handleAddSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const menuItemId = String(formData.get("menu_item_id") ?? "").trim();
    const quantity = String(formData.get("quantity") ?? "1").trim();
    if (menuItemId && quantity) {
      addMutation.mutate({ menuItemId, quantity });
      event.currentTarget.reset();
    }
  }

  return (
    <section className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
            Daily food log
          </p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">
            Track daily intake
          </h1>
          <p className="mt-3 max-w-2xl text-slate-700">
            Add menu items from restaurant menus. Totals use available nutrition facts and update
            by quantity.
          </p>
        </div>
        <label className="grid gap-1 text-sm font-medium text-slate-700">
          Date
          <input
            className="h-10 rounded-md border border-slate-300 px-3 text-sm text-slate-950"
            onChange={handleDateChange}
            type="date"
            value={selectedDate}
          />
        </label>
      </div>

      <form
        className="grid gap-3 rounded-lg border border-slate-200 bg-white p-4 shadow-sm md:grid-cols-[1fr_1fr_140px_auto]"
        onSubmit={handleAddSubmit}
      >
        <label className="grid gap-1 text-sm font-medium text-slate-700">
          Restaurant
          <select
            className="h-10 rounded-md border border-slate-300 bg-white px-3 text-sm text-slate-950"
            onChange={(event) => setSelectedRestaurantId(event.currentTarget.value)}
            value={selectedRestaurantId}
          >
            <option value="">Choose a restaurant</option>
            {restaurantsQuery.data?.items.map((restaurant) => (
              <option key={restaurant.id} value={restaurant.id}>
                {restaurant.name}
              </option>
            ))}
          </select>
        </label>
        <label className="grid gap-1 text-sm font-medium text-slate-700">
          Menu item
          <select
            className="h-10 rounded-md border border-slate-300 bg-white px-3 text-sm text-slate-950 disabled:opacity-60"
            disabled={!selectedRestaurantId || menuItemsQuery.isLoading}
            name="menu_item_id"
          >
            <option value="">Choose an item</option>
            {menuItemsQuery.data?.map((menuItem) => (
              <option key={menuItem.id} value={menuItem.id}>
                {menuItem.name}
              </option>
            ))}
          </select>
        </label>
        <label className="grid gap-1 text-sm font-medium text-slate-700">
          Quantity
          <input
            className="h-10 rounded-md border border-slate-300 px-3 text-sm text-slate-950"
            defaultValue="1"
            min="0.01"
            name="quantity"
            step="0.01"
            type="number"
          />
        </label>
        <button className="h-10 self-end rounded-md bg-emerald-700 px-4 text-sm font-semibold text-white transition hover:bg-emerald-800">
          Add item
        </button>
      </form>
      {addMutation.isError && (
        <p className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-900">
          Could not add that menu item. Confirm the ID exists.
        </p>
      )}

      {foodLogQuery.isLoading && (
        <StateBlock title="Loading food log" body="Fetching this day's logged items." />
      )}

      {foodLogQuery.isError && (
        <StateBlock
          tone="error"
          title="Could not load food log"
          body="Confirm the backend is running and the database is migrated."
        />
      )}

      {foodLogQuery.data && (
        <>
          <TotalsGrid totals={foodLogQuery.data.totals} />

          {foodLogQuery.data.items.length === 0 ? (
            <StateBlock
              title="No items logged"
              body="Add a menu item to start tracking totals for this date."
            />
          ) : (
            <div className="space-y-3">
              {foodLogQuery.data.items.map((item) => (
                <FoodLogItemRow
                  item={item}
                  key={item.id}
                  onDelete={() => deleteMutation.mutate(item.id)}
                  onUpdate={(quantity) => updateMutation.mutate({ itemId: item.id, quantity })}
                />
              ))}
            </div>
          )}
        </>
      )}
    </section>
  );
}

function TotalsGrid({ totals }: { totals: FoodLogTotals }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      <TotalCard label="Calories" value={formatCalories(Number(totals.calories))} />
      <TotalCard label="Protein" value={formatAmount(totals.protein_g, "g")} />
      <TotalCard label="Carbs" value={formatAmount(totals.carbs_g, "g")} />
      <TotalCard label="Fat" value={formatAmount(totals.fat_g, "g")} />
      <TotalCard label="Sodium" value={formatAmount(totals.sodium_mg, "mg")} />
      <TotalCard label="Fiber" value={formatAmount(totals.fiber_g, "g")} />
    </div>
  );
}

function TotalCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <p className="text-sm font-medium text-slate-600">{label}</p>
      <p className="mt-1 text-2xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

function FoodLogItemRow({
  item,
  onDelete,
  onUpdate,
}: {
  item: FoodLogItem;
  onDelete: () => void;
  onUpdate: (quantity: string) => void;
}) {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    onUpdate(String(formData.get("quantity") ?? "1"));
  }

  return (
    <article className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
      <div className="grid gap-4 lg:grid-cols-[1fr_auto] lg:items-center">
        <div>
          <Link
            className="text-lg font-semibold text-emerald-800 hover:text-emerald-900"
            to={`/menu-items/${item.menu_item_id}`}
          >
            {item.menu_item_name}
          </Link>
          <p className="mt-1 text-sm text-slate-700">
            {item.category ?? "Uncategorized"} ·{" "}
            {item.has_nutrition ? formatCalories(Number(item.totals.calories)) : "No nutrition facts"}
          </p>
        </div>
        <form className="flex flex-wrap items-end gap-2" onSubmit={handleSubmit}>
          <label className="grid gap-1 text-sm font-medium text-slate-700">
            Quantity
            <input
              className="h-10 w-28 rounded-md border border-slate-300 px-3 text-sm text-slate-950"
              defaultValue={String(item.quantity)}
              min="0.01"
              name="quantity"
              step="0.01"
              type="number"
            />
          </label>
          <button className="h-10 rounded-md border border-slate-300 px-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50">
            Update
          </button>
          <button
            className="h-10 rounded-md border border-red-200 px-3 text-sm font-semibold text-red-700 transition hover:bg-red-50"
            onClick={onDelete}
            type="button"
          >
            Remove
          </button>
        </form>
      </div>
    </article>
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

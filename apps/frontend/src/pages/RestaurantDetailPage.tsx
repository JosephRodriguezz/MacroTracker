import type { MenuItem } from "@satx-calorie/shared";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";

import { apiClient } from "../lib/api";
import { todayDateString } from "../lib/date";
import { formatCalories, formatConfidence, formatSourceType, sourceBadgeClass } from "../lib/format";

export function RestaurantDetailPage() {
  const { restaurantId } = useParams();
  const queryClient = useQueryClient();
  const today = todayDateString();

  const restaurantQuery = useQuery({
    queryKey: ["restaurant", restaurantId],
    queryFn: () => apiClient.getRestaurant(restaurantId ?? ""),
    enabled: Boolean(restaurantId),
  });
  const locationsQuery = useQuery({
    queryKey: ["restaurant-locations", restaurantId],
    queryFn: () => apiClient.getRestaurantLocations(restaurantId ?? ""),
    enabled: Boolean(restaurantId),
  });
  const menuItemsQuery = useQuery({
    queryKey: ["restaurant-menu-items", restaurantId],
    queryFn: () => apiClient.getRestaurantMenuItems(restaurantId ?? ""),
    enabled: Boolean(restaurantId),
  });
  const addFoodLogItemMutation = useMutation({
    mutationFn: (menuItemId: string) => apiClient.addFoodLogItem(today, menuItemId, "1"),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["food-log", today] }),
  });

  if (restaurantQuery.isLoading || locationsQuery.isLoading || menuItemsQuery.isLoading) {
    return <StateBlock title="Loading restaurant" body="Fetching details and locations." />;
  }

  if (restaurantQuery.isError || locationsQuery.isError || menuItemsQuery.isError || !restaurantQuery.data) {
    return (
      <StateBlock
        tone="error"
        title="Could not load restaurant"
        body="The restaurant may not exist, or the backend may be unavailable."
      />
    );
  }

  const restaurant = restaurantQuery.data;
  const locations = locationsQuery.data ?? [];
  const groupedMenuItems = groupMenuItemsByCategory(menuItemsQuery.data ?? []);

  return (
    <section className="space-y-6">
      <Link className="text-sm font-medium text-emerald-800 hover:text-emerald-900" to="/restaurants">
        Back to restaurants
      </Link>

      <div className="rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
              Restaurant detail
            </p>
            <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">
              {restaurant.name}
            </h1>
            <p className="mt-2 text-slate-700">
              {restaurant.cuisine_type ?? "Cuisine not listed"} · {restaurant.location_count}
              {restaurant.location_count === 1 ? " location" : " locations"}
            </p>
          </div>
          <div className="rounded-md border border-slate-200 bg-slate-50 p-4 text-sm text-slate-700">
            <p className="font-medium text-slate-950">Source status</p>
            <p className="mt-1">
              {restaurant.metadata.source_types.map(formatSourceType).join(", ")}
            </p>
            <p className="mt-1">
              Confidence {formatConfidence(restaurant.metadata.confidence_score)}
            </p>
          </div>
        </div>

        {restaurant.website_url && (
          <a
            className="mt-5 inline-flex text-sm font-medium text-emerald-800 hover:text-emerald-900"
            href={restaurant.website_url}
            rel="noreferrer"
            target="_blank"
          >
            Visit restaurant website
          </a>
        )}
      </div>

      <div>
        <h2 className="text-xl font-semibold text-slate-950">Menu items</h2>
        {groupedMenuItems.length === 0 ? (
          <StateBlock
            title="No menu items listed"
            body="Seed data does not include menu items for this restaurant yet."
          />
        ) : (
          <div className="mt-4 space-y-5">
            {groupedMenuItems.map(([category, items]) => (
              <section key={category}>
                <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
                  {category}
                </h3>
                <div className="mt-3 grid gap-3">
                  {items.map((item) => (
                    <MenuItemRow
                      item={item}
                      key={item.id}
                      onAdd={() => addFoodLogItemMutation.mutate(item.id)}
                    />
                  ))}
                </div>
              </section>
            ))}
          </div>
        )}
      </div>

      <div>
        <h2 className="text-xl font-semibold text-slate-950">Locations</h2>
        {locations.length === 0 ? (
          <StateBlock title="No locations listed" body="Seed data does not include locations yet." />
        ) : (
          <div className="mt-4 grid gap-4 md:grid-cols-2">
            {locations.map((location) => (
              <article
                className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm"
                key={location.id}
              >
                <h3 className="font-semibold text-slate-950">{location.address}</h3>
                <p className="mt-1 text-sm text-slate-700">
                  {location.city}, {location.state} {location.zip_code}
                </p>
                {location.phone && <p className="mt-2 text-sm text-slate-700">{location.phone}</p>}
              </article>
            ))}
          </div>
        )}
      </div>

      {restaurant.metadata.source_urls.length > 0 && (
        <div>
          <h2 className="text-xl font-semibold text-slate-950">Sources</h2>
          <ul className="mt-3 space-y-2 text-sm">
            {restaurant.metadata.source_urls.map((sourceUrl) => (
              <li key={sourceUrl}>
                <a
                  className="text-emerald-800 hover:text-emerald-900"
                  href={sourceUrl}
                  rel="noreferrer"
                  target="_blank"
                >
                  {sourceUrl}
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

function groupMenuItemsByCategory(menuItems: MenuItem[]): Array<[string, MenuItem[]]> {
  const groups = new Map<string, MenuItem[]>();
  for (const item of menuItems) {
    const category = item.category ?? "Uncategorized";
    groups.set(category, [...(groups.get(category) ?? []), item]);
  }
  return Array.from(groups.entries());
}

function MenuItemRow({ item, onAdd }: { item: MenuItem; onAdd: () => void }) {
  const badgeClass = sourceBadgeClass(
    item.nutrition_summary.source_type,
    item.nutrition_summary.is_estimated,
  );
  const badgeLabel = item.nutrition_summary.is_estimated
    ? "Estimated nutrition"
    : item.nutrition_summary.source_type === "verified_official"
      ? "Verified official"
      : "Nutrition not verified";

  return (
    <article className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <Link
            className="text-lg font-semibold text-emerald-800 hover:text-emerald-900"
            to={`/menu-items/${item.id}`}
          >
            {item.name}
          </Link>
          {item.description && <p className="mt-1 text-sm text-slate-700">{item.description}</p>}
        </div>
        <div className="flex flex-col gap-2 sm:items-end">
          <span className={`inline-flex w-fit rounded-full border px-3 py-1 text-xs font-semibold ${badgeClass}`}>
            {badgeLabel}
          </span>
          <p className="text-sm text-slate-700">
            {item.nutrition_summary.has_nutrition
              ? formatCalories(item.nutrition_summary.calories)
              : "Nutrition unavailable"}
          </p>
          <button
            className="rounded-md bg-emerald-700 px-3 py-1.5 text-sm font-semibold text-white transition hover:bg-emerald-800"
            onClick={onAdd}
            type="button"
          >
            Add today
          </button>
        </div>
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
    <div className={`rounded-lg border p-6 shadow-sm ${toneClass}`} role={tone === "error" ? "alert" : undefined}>
      <h1 className="text-lg font-semibold">{title}</h1>
      <p className="mt-2 text-sm text-slate-700">{body}</p>
    </div>
  );
}

import type {
  AdminReviewDecisionPayload,
  AdminReviewItem,
  AdminReviewQueueResponse,
  FoodLogDay,
  HealthResponse,
  MenuItem,
  NutritionFact,
  RestaurantDetail,
  RestaurantLocation,
  RestaurantSearchResponse,
  UserReport,
  UserReportCreatePayload,
  UserReportListResponse,
  UserReportStatus,
} from "@satx-calorie/shared";

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

interface RequestOptions {
  body?: unknown;
  method?: "GET" | "POST" | "PATCH" | "DELETE";
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    body: options.body ? JSON.stringify(options.body) : undefined,
    headers: {
      Accept: "application/json",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
    },
    method: options.method ?? "GET",
  });

  if (!response.ok) {
    throw new Error(`API request failed with status ${response.status}`);
  }

  return response.json() as Promise<T>;
}

async function requestNoContent(path: string, options: RequestOptions = {}): Promise<void> {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    body: options.body ? JSON.stringify(options.body) : undefined,
    headers: {
      Accept: "application/json",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
    },
    method: options.method ?? "GET",
  });

  if (!response.ok) {
    throw new Error(`API request failed with status ${response.status}`);
  }
}

export interface RestaurantSearchParams {
  search?: string;
  cuisineType?: string;
  category?: string;
  page?: number;
  pageSize?: number;
  sort?: "name" | "-name";
}

function buildRestaurantSearchPath(params: RestaurantSearchParams): string {
  const searchParams = new URLSearchParams();

  if (params.search) {
    searchParams.set("search", params.search);
  }
  if (params.cuisineType) {
    searchParams.set("cuisine_type", params.cuisineType);
  }
  if (params.category) {
    searchParams.set("category", params.category);
  }
  if (params.page) {
    searchParams.set("page", String(params.page));
  }
  if (params.pageSize) {
    searchParams.set("page_size", String(params.pageSize));
  }
  if (params.sort) {
    searchParams.set("sort", params.sort);
  }

  const query = searchParams.toString();
  return query ? `/restaurants?${query}` : "/restaurants";
}

export const apiClient = {
  addFoodLogItem: (date: string, menuItemId: string, quantity: string) =>
    request<FoodLogDay>(`/food-logs/${date}/items`, {
      body: { menu_item_id: menuItemId, quantity },
      method: "POST",
    }),
  deleteFoodLogItem: (id: string) =>
    requestNoContent(`/food-log-items/${id}`, { method: "DELETE" }),
  getFoodLog: (date: string) => request<FoodLogDay>(`/food-logs/${date}`),
  getHealth: () => request<HealthResponse>("/health"),
  getMenuItem: (id: string) => request<MenuItem>(`/menu-items/${id}`),
  getMenuItemNutrition: (id: string) => request<NutritionFact>(`/menu-items/${id}/nutrition`),
  getRestaurant: (id: string) => request<RestaurantDetail>(`/restaurants/${id}`),
  getRestaurantLocations: (id: string) =>
    request<RestaurantLocation[]>(`/restaurants/${id}/locations`),
  getRestaurantMenuItems: (id: string) => request<MenuItem[]>(`/restaurants/${id}/menu-items`),
  searchRestaurants: (params: RestaurantSearchParams) =>
    request<RestaurantSearchResponse>(buildRestaurantSearchPath(params)),
  updateFoodLogItem: (id: string, quantity: string) =>
    request(`/food-log-items/${id}`, {
      body: { quantity },
      method: "PATCH",
    }),
  getAdminReviewQueue: () => request<AdminReviewQueueResponse>("/admin/review-queue"),
  editAdminReviewItem: (id: string, payload: AdminReviewDecisionPayload) =>
    request<AdminReviewItem>(`/admin/review-queue/${id}`, {
      body: payload,
      method: "PATCH",
    }),
  approveAdminReviewItem: (id: string, payload: AdminReviewDecisionPayload) =>
    request<AdminReviewItem>(`/admin/review-queue/${id}/approve`, {
      body: payload,
      method: "POST",
    }),
  rejectAdminReviewItem: (id: string, decisionNotes: string) =>
    request<AdminReviewItem>(`/admin/review-queue/${id}/reject`, {
      body: { decision_notes: decisionNotes },
      method: "POST",
    }),
  createUserReport: (menuItemId: string, payload: UserReportCreatePayload) =>
    request<UserReport>(`/menu-items/${menuItemId}/reports`, {
      body: payload,
      method: "POST",
    }),
  getAdminUserReports: (status?: UserReportStatus) => {
    const query = status ? `?status=${encodeURIComponent(status)}` : "";
    return request<UserReportListResponse>(`/admin/user-reports${query}`);
  },
  updateAdminUserReport: (id: string, status: UserReportStatus, notes: string | null) =>
    request<UserReport>(`/admin/user-reports/${id}`, {
      body: { status, notes },
      method: "PATCH",
    }),
};

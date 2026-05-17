import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

import { App } from "./App";

function renderApp(route = "/") {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter
        future={{ v7_relativeSplatPath: true, v7_startTransition: true }}
        initialEntries={[route]}
      >
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

test("renders the home page", () => {
  renderApp();

  expect(screen.getByRole("heading", { name: /reliable restaurant nutrition tracking/i })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: /open food log/i })).toHaveAttribute("href", "/food-log");
});

test("renders the status page loading state", () => {
  renderApp("/status");

  expect(screen.getByRole("heading", { name: /system status/i })).toBeInTheDocument();
  expect(screen.getByText(/checking backend status/i)).toBeInTheDocument();
});

test("renders the restaurant search page controls", () => {
  renderApp("/restaurants");

  expect(screen.getByRole("heading", { name: /find san antonio restaurants/i })).toBeInTheDocument();
  expect(screen.getByRole("searchbox", { name: /name/i })).toBeInTheDocument();
  expect(screen.getByRole("searchbox", { name: /cuisine/i })).toBeInTheDocument();
  expect(screen.getByRole("searchbox", { name: /category/i })).toBeInTheDocument();
});

test("renders the restaurant detail loading state", () => {
  renderApp("/restaurants/00000000-0000-0000-0000-000000000000");

  expect(screen.getByRole("heading", { name: /loading restaurant/i })).toBeInTheDocument();
});

test("renders the menu item detail loading state", () => {
  renderApp("/menu-items/00000000-0000-0000-0000-000000000000");

  expect(screen.getByRole("heading", { name: /loading menu item/i })).toBeInTheDocument();
});

test("renders the food log page", () => {
  renderApp("/food-log");

  expect(screen.getByRole("heading", { name: /track daily intake/i })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /add item/i })).toBeInTheDocument();
});

test("renders the admin reports page loading state", () => {
  renderApp("/admin/reports");

  expect(screen.getByRole("heading", { name: /review user nutrition reports/i })).toBeInTheDocument();
  expect(screen.getByText(/fetching user-submitted nutrition reports/i)).toBeInTheDocument();
});

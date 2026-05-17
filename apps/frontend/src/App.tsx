import { Link, NavLink, Route, Routes } from "react-router-dom";

import { AdminReviewPage } from "./pages/AdminReviewPage";
import { AdminReportsPage } from "./pages/AdminReportsPage";
import { HomePage } from "./pages/HomePage";
import { FoodLogPage } from "./pages/FoodLogPage";
import { MenuItemDetailPage } from "./pages/MenuItemDetailPage";
import { RestaurantDetailPage } from "./pages/RestaurantDetailPage";
import { RestaurantSearchPage } from "./pages/RestaurantSearchPage";
import { StatusPage } from "./pages/StatusPage";

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  [
    "rounded-md px-3 py-2 text-sm font-medium transition",
    isActive ? "bg-emerald-700 text-white" : "text-slate-700 hover:bg-slate-100",
  ].join(" ");

export function App() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-950">
      <header className="border-b border-slate-200 bg-white">
        <nav className="mx-auto flex max-w-5xl items-center justify-between px-4 py-4">
          <Link className="text-base font-semibold text-emerald-800" to="/">
            San Antonio Calorie Tracker
          </Link>
          <div className="flex items-center gap-2">
            <NavLink className={navLinkClass} to="/">
              Home
            </NavLink>
            <NavLink className={navLinkClass} to="/restaurants">
              Restaurants
            </NavLink>
            <NavLink className={navLinkClass} to="/food-log">
              Food Log
            </NavLink>
            <NavLink className={navLinkClass} to="/admin/review">
              Review
            </NavLink>
            <NavLink className={navLinkClass} to="/admin/reports">
              Reports
            </NavLink>
            <NavLink className={navLinkClass} to="/status">
              Status
            </NavLink>
          </div>
        </nav>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-10">
        <Routes>
          <Route element={<HomePage />} path="/" />
          <Route element={<FoodLogPage />} path="/food-log" />
          <Route element={<AdminReviewPage />} path="/admin/review" />
          <Route element={<AdminReportsPage />} path="/admin/reports" />
          <Route element={<MenuItemDetailPage />} path="/menu-items/:menuItemId" />
          <Route element={<RestaurantSearchPage />} path="/restaurants" />
          <Route element={<RestaurantDetailPage />} path="/restaurants/:restaurantId" />
          <Route element={<StatusPage />} path="/status" />
        </Routes>
      </main>
    </div>
  );
}

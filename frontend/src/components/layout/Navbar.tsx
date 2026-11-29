"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Wind,
  LogOut,
  LayoutDashboard,
  CalendarDays,
  Camera,
  Home,
  Wrench,
  Shield,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const NAV_LINKS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/plan", label: "Daily Plan", icon: CalendarDays },
  { href: "/home-scan", label: "Home Scan", icon: Camera },
  { href: "/masks", label: "Mask Guide", icon: Shield },
  { href: "/wellness", label: "Wellness", icon: Wrench },
  { href: "/household", label: "My Home", icon: Home },
];

export function Navbar() {
  const { user, isAuthenticated, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  const handleLogout = async () => {
    await logout();
    router.push("/login");
  };

  return (
    <header className="border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-3 py-3 sm:px-6">
        <Link
          href="/"
          aria-label="Airvana home"
          className="flex shrink-0 items-center gap-2 text-base font-semibold tracking-tight text-slate-900 sm:text-lg"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500 text-white">
            <Wind aria-hidden="true" className="h-4 w-4" />
          </span>
          <span className="hidden sm:inline">Airvana</span>
        </Link>

        <nav
          aria-label="Primary"
          className="flex min-w-0 flex-1 items-center gap-1 overflow-x-auto rounded-xl border border-slate-200 bg-slate-50 p-1 sm:flex-none sm:border-0 sm:bg-transparent sm:p-0"
        >
          {isAuthenticated ? (
            <>
              {NAV_LINKS.map((item) => {
                const Icon = item.icon;
                const active =
                  pathname === item.href ||
                  pathname.startsWith(`${item.href}/`);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={`inline-flex shrink-0 items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium transition sm:px-3 sm:text-sm ${
                      active
                        ? "bg-white text-emerald-700 shadow-sm ring-1 ring-emerald-100 sm:bg-emerald-50 sm:ring-emerald-100"
                        : "text-slate-700 hover:bg-white hover:shadow-sm sm:hover:bg-slate-100"
                    }`}
                  >
                    <Icon aria-hidden="true" className="h-4 w-4" />
                    {item.label}
                  </Link>
                );
              })}
              <span className="hidden shrink-0 pl-1 text-sm text-slate-500 lg:inline">
                {user?.full_name || user?.email}
              </span>
              <button
                type="button"
                onClick={handleLogout}
                aria-label="Sign out"
                className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 sm:px-3 sm:text-sm"
              >
                <LogOut aria-hidden="true" className="h-4 w-4" />
                <span className="hidden sm:inline">Sign out</span>
              </button>
            </>
          ) : (
            <>
              <Link
                href="/login"
                className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100"
              >
                Log in
              </Link>
              <Link
                href="/signup"
                className="rounded-lg bg-emerald-600 px-3.5 py-1.5 text-sm font-medium text-white hover:bg-emerald-700"
              >
                Sign up
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}

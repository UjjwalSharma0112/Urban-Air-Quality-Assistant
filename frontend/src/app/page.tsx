import type { Metadata } from "next";
import { LandingPage } from "@/components/landing/LandingPage";

export const metadata: Metadata = {
  title: "Airvana — A daily air-quality plan for your home",
  description:
    "Save your rooms, routines, and appliances once. Airvana turns local air quality into a clear daily plan for your household.",
};

export default function HomePage() {
  return <LandingPage />;
}

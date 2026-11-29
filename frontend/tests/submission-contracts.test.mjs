import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), "utf8");

test("submission links are concrete", () => {
  const readme = read("../README.md");
  assert.match(readme, /https:\/\/air-quality-assistant-pi\.vercel\.app/);
  assert.match(readme, /https:\/\/youtu\.be\/Hh05AJ8PkS4/);
  assert.ok(!readme.includes("<DEPLOYED_URL>"));
});

test("layout exposes a skip link and main landmark", () => {
  const layout = read("src/app/layout.tsx");
  assert.match(layout, /Skip to content/);
  assert.match(layout, /id="main-content" tabIndex=\{-1\}/);
});

test("global focus styles are present", () => {
  const styles = read("src/app/globals.css");
  assert.match(styles, /:focus-visible/);
  assert.match(styles, /outline: 3px solid #059669/);
});

test("dashboard reads cached AQI on initial load", () => {
  const dashboard = read("src/app/dashboard/page.tsx");
  assert.match(dashboard, /const cached = await airvanaService\.getLatestAqi\(\)/);
  assert.match(dashboard, /cached\.configured && !cached\.snapshot/);
  assert.match(dashboard, /refreshAqi\(false\)/);
  assert.match(dashboard, /if \(aqi\.configured\)/);
});

test("mask activity buttons expose selected state", () => {
  const masks = read("src/app/masks/page.tsx");
  assert.match(masks, /aria-pressed=\{activity === key\}/);
});

test("household placeholder-only fields have accessible names", () => {
  const household = read("src/app/household/page.tsx");
  assert.match(household, /aria-label="City or location"/);
  assert.match(household, /aria-label="Room name"/);
  assert.match(household, /aria-label="Appliance type"/);
  assert.match(household, /htmlFor="aqi-standard"/);
  assert.match(household, /htmlFor="household-size"/);
  assert.match(household, /htmlFor="outdoor-hours"/);
  assert.match(household, /htmlFor="improvement-budget"/);
  assert.match(household, /aria-label="Window direction"/);
  assert.match(household, /aria-label=\{searchingCities \? "Searching cities" : "Find city"\}/);
});

test("wellness custom task fields have associated labels", () => {
  const wellness = read("src/app/wellness/page.tsx");
  assert.match(wellness, /htmlFor="task-name"/);
  assert.match(wellness, /id="task-name"/);
  assert.match(wellness, /htmlFor="task-notes"/);
  assert.match(wellness, /id="task-notes"/);
  assert.match(wellness, /aria-pressed=\{filter === key\}/);
  assert.match(wellness, /aria-label=\{`Mark \$\{task\.title\} done`\}/);
  assert.match(wellness, /htmlFor="task-type"/);
  assert.match(wellness, /htmlFor="task-room"/);
  assert.match(wellness, /htmlFor="task-appliance"/);
  assert.match(wellness, /aria-label=\{`Edit interval for \$\{task\.title\}`\}/);
});

test("protected routes start a public demo session", () => {
  const middleware = read("src/middleware.ts");
  const demoRoute = read("src/app/api/demo-session/route.ts");
  const landing = read("src/components/landing/LandingPage.tsx");

  assert.match(middleware, /\/api\/demo-session/);
  assert.match(demoRoute, /\/api\/auth\/demo-session/);
  assert.match(demoRoute, /requested\.includes\("\\\\"\)/);
  assert.match(demoRoute, /parsed\.origin !== request\.nextUrl\.origin/);
  assert.match(landing, /\/api\/demo-session\?redirect=\/dashboard/);
});

test("home scan and plant records are discoverable", () => {
  const nav = read("src/components/layout/Navbar.tsx");
  const middleware = read("src/middleware.ts");
  const scan = read("src/app/home-scan/page.tsx");
  const plants = read("src/components/plants/PlantRecords.tsx");
  const apiClient = read("src/services/apiClient.ts");

  assert.match(nav, /href: "\/home-scan"/);
  assert.match(middleware, /"\/home-scan"/);
  assert.match(middleware, /"\/home-scan\/:path\*"/);
  assert.match(scan, /Photo not retained/);
  assert.match(plants, /Mark watered/);
  assert.match(plants, /aria-label=\{`Mark \$\{record\.name\} watered`\}/);
  assert.match(apiClient, /!\(rest\.body instanceof FormData\)/);
});

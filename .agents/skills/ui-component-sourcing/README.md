# ui-design-sourcing

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Audit date](https://img.shields.io/badge/audit-2026--08-important)

**An AI-agent skill for sourcing UI components & animations *legally*, building complete polished
interfaces, and QA-ing them like a design reviewer.**

Stop guessing whether a copy-paste component library is free to use. This skill packages a
verified, **dated** audit of 20+ UI component/animation sources — what you can legally copy, what
you should only take inspiration from, and what's behind a paywall — plus the full craft workflow
(component taxonomy, motion spec, icon strategy, design QA checklists, transformation workflows)
that turns sourced pieces into a finished, production-grade UI.

Works with any coding harness that loads markdown-based skills — Hermes Agent, Claude Code,
Cursor, Codex, OpenCode, and similar. The skill uses Hermes Agent tool conventions
(`browser_navigate`, `browser_console`, `write_file`, …); on other harnesses, substitute your
equivalents — the workflow is the artifact, not the tool names.

---

## Why this exists

The UI component ecosystem is a licensing minefield: "free" can mean MIT, or a custom site
contract, or MIT + Commons Clause, or "free to view but paid to use". Free tiers and prices move.
This project keeps a single, verifiable, dated record of what's actually safe to copy into a
commercial project — and what isn't.

## Features

1. **License-tier sourcing matrix** — 20+ sources in 4 tiers (MIT copy-safe / free-but-restricted /
   paid / reference-only), each verdict traced to the source's own repo or site FAQ.
2. **10-step design-angles build workflow** — inventory → base layer → layout → typography →
   color → motion → icons → states → QA gates.
3. **Transformation workflows** — markup-from-image, Tailwind canonicalization, dark-mode image
   adaptation, responsive passes, design directions, refactor-to-components.
4. **QA gates that catch what eyeballing misses** — measured geometry, dual-theme verification,
   complete component states, reduced-motion compliance.
5. **AI-native component category** — streaming text, thinking states, tool-call chips, approval
   cards, agent task rows: the components agent products actually need.
6. **Production build playbook** — orchestrates the whole design-skill stack phase by phase
   (taste → craft → verify).

## Quick start

### Install as a skill

**Hermes Agent:**

```bash
# from a registry identifier or direct URL
hermes skills install <identifier-or-url>
# or clone this repo and copy the skill tree into your skills dir:
#   <skills-root>/<category>/ui-design-sourcing/{SKILL.md, references/}
```

Start a **new session** (the skill loader caches at session start), then ask for UI work.

**Claude Code / Cursor / Codex / OpenCode:**

```bash
npx skills add unfoldingdimensions/ui-design-sourcing   # skills.sh ecosystem
# or manually: copy SKILL.md + references/ into your harness's skills directory
```

### Use it

The agent loads the skill automatically when the task matches ("build a landing page", "is
Aceternity free?", "make this UI consistent", …) and applies it: source components legally, build
every design angle, run the QA gates. For the full multi-skill orchestration (which design skill
to load per phase), see `references/playbook.md`.

## The sourcing matrix (audited 2026-08 — prices & free tiers move, re-verify)

| Tier | Sources | Verdict |
|---|---|---|
| **A — MIT, copy & adapt** | Watermelon UI, Fancy Components, Number Flow, Motion Primitives core, Shadcn Studio repo, Uiverse, **Magic UI** ⭐, Cult UI, SmoothUI, Origin UI | Free for personal & commercial use. Keep copyright notices. |
| **B — free, restricted / reimplement** | React Bits (MIT + Commons Clause), Aceternity free tier (custom terms), Beautiful UI (unlicensed copy-paste), Great UI (MIT claimed, LICENSE missing), Animate UI (Commons Clause + dormant) | Free inside your app; reimplement patterns rather than redistribute component code as a product. |
| **C — paid, inspiration only** | Aceternity All-Access, Motion Primitives Pro ($149 lifetime), Shadcn Studio Pro ($249+), UI Layouts Pro ($169–549), Appllama ($144/yr) | Never copy code. Reference the interaction, buy the license, or rebuild it. |
| **D — reference only** | Component Gallery, Happy Hues, Checklist Design, free-icon-resources, 60fps.design, Refero Styles, ui.sh (invite-gated) | No code to copy — feed design decisions, taxonomy, palettes, motion, and QA. |
| **npm library** | HeroUI (Apache-2.0, ex-NextUI), Number Flow | Permissive but a runtime dependency — you don't own the files like Tier A copy-paste. |
| **Integration** | Paper MCP (design-file access), 21st.dev Magic MCP (component search/install for agents) | Wire when the stack uses those tools; 21st.dev items are licensed per-listing. |
| **⚠️ Avoid in closed source** | coss ui (Cal.com's design system, AGPL-3.0 — viral copyleft) | Do not paste into commercial/closed apps. |

Full per-source detail (URLs, licenses, stars, consumption method, caveats, audit recipes)
lives in `references/free-ui-libraries-audit.md`.

## When to use

- Building an app/website UI and need components, animated effects, sections, or icon sets
  without writing them from scratch.
- Someone names a UI source and asks "is it free?" / "can we use it commercially?"
- Deciding whether to copy a component from a demo site or reimplement it in your own style.
- Running a quality pass before shipping — the QA gates catch what eyeballing misses.
- Building an agent product that needs AI-native interface components (streaming, thinking,
  approvals, task states).

## What the agent does with it (build workflow)

1. **Inventory** — every page/section + required components, cross-checked against the taxonomy
   (incl. the AI-native category for agent products).
2. **Base layer = shadcn/ui** — never reimplement base components from a copy-paste library.
3. **Flair from the tiers** — Tier A: copy & adapt (keep notices); Tier B: reimplement patterns;
   Tier C: never copy. Transform tasks use `references/workflows.md`.
4. **Layout & grid** — 4/8px spacing scale, 12-col grid, equal-height card rows, no dead space.
5. **Typography** — 1.2–1.25 modular scale, 40–60ch measure, `clamp()` display sizes.
6. **Color as variables** — role tokens per theme, WCAG contrast (4.5:1 body / 3:1 UI).
7. **Motion** — purpose-driven, timed (100–700ms by use), reduced-motion safe.
8. **Icons** — MIT sets first, bundled SVGs, never hotlinked, accessible names.
9. **States** — default/hover/active/focus-visible/disabled/loading/empty/error on every
   interactive component.
10. **QA gates** — measured geometry, dual-theme flip, design checklists, slop check, a11y spot
    check. Iterate until every gate passes.

## Repository structure

```
ui-design-sourcing/
├── SKILL.md                      # Skill frontmatter + sourcing matrix + workflow + pitfalls
├── LICENSE                       # MIT
├── CONTRIBUTING.md               # How to add sources / fix the audit (please do!)
└── references/
    ├── free-ui-libraries-audit.md  # 20+ source license/pricing audit (dated) + audit recipes
    ├── components.md               # Component taxonomy + required state sets + AI-native category
    ├── motion.md                   # Motion spec: durations, easing, reduced-motion rules
    ├── design-qa.md                # QA checklists: website, web app, mobile, design system, flows
    ├── icons.md                    # Icon strategy: MIT sets vs attribution-required sets
    ├── workflows.md                # Transformation workflows (markup-from-image, Tailwind
    │                               # cleanup, dark-mode images, responsive, refactor, …)
    └── playbook.md                 # Multi-skill orchestration: which design skill per phase
```

## Contributing

The audit is only as good as its freshness. Contributions welcome: new sources, license
corrections, price changes, workflow improvements. See [CONTRIBUTING.md](CONTRIBUTING.md) for the
audit format and rules.

## License

MIT — see [LICENSE](LICENSE).

The **audit data is dated** (2026-08): free tiers and prices change, so re-verify a source before
relying on it in a commercial project. The referenced libraries have their own licenses; the
matrix tells you which ones you can legally copy from. This project is documentation and
procedures — it ships no third-party component code.

## Credits

- Sourcing audit & workflows authored with AI assistance.
- Reference galleries and checklists distilled from public sources: Component Gallery, Happy
  Hues, Checklist Design, free-icon-resources, 60fps.design, Refero Styles.
- Workflow concepts informed by ui.sh (Adam Wathan & Steve Schoger) — implemented independently,
  not copied.
- Verdicts for each library come from its own GitHub repo and site FAQ — see
  `references/free-ui-libraries-audit.md` for per-source citations.

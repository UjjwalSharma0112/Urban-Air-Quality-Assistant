# Contributing to ui-design-sourcing

Thanks for helping! This project is a living audit + workflow reference for AI agents building UI.
Contributions that keep it honest and current are very welcome.

## What we accept

1. **New sources** — a UI component/animation/icon library, reference gallery, or agent tool/MCP
   that isn't in `references/free-ui-libraries-audit.md` yet.
2. **Audit corrections** — a license changed, a free tier revoked, a price moved. This is the
   most valuable contribution: the whole point of the project is *dated, verified* claims.
3. **Workflow improvements** — new or better procedures in `references/workflows.md`,
   sharper QA checklists in `references/design-qa.md`, corrections to the playbook.
4. **Docs fixes** — typos, broken links, unclear sections.

## How to add a source (audit format)

Keep the entry factual and verifiable:

```
### <Name> — <url> — Tier <A/B/C/D>
- What it is (one line), who makes it, scale (components/screens/stars).
- License verdict + where it was verified (GitHub repo license field, LICENSE file, site FAQ).
- Consumption method (copy-paste / CLI / npm / reference-only).
- Audit date.
```

Rules of the audit:

- **Tier A** — MIT (or permissive OSS) with a real license file. README badge ≠ license file.
- **Tier B** — free to use but restricted (custom terms, Commons Clause) or formally unlicensed
  copy-paste sites. Reimplement patterns; don't redistribute.
- **Tier C** — paid. Price + what you get, dated.
- **Tier D** — reference-only (no code): galleries, checklists, palettes, research.
- Every claim traces to a fetched page or API response. If you can't fetch it, say so — never
  reconstruct from memory.
- Date every entry. Prices and free tiers move.

## Process

1. Fork, make your change on a branch.
2. Follow the audit format above; add or update entries in
   `references/free-ui-libraries-audit.md`.
3. If you changed SKILL.md or added a reference, update the References list in SKILL.md and the
   repo-structure tree in README.md to match.
4. Open a PR with a clear description of what you verified and when (include the audit date in
   the PR title or body).

## Code of conduct

Be factual, be kind. No marketing language in entries — verdicts, not vibes.

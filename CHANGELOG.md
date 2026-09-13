# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `project-scaffolding/assets/versions.json` — single source of truth for every dependency
  version, replacing 170 literals previously scattered through `scaffold.py`.
- `v()` and `req()` manifest lookups in `scaffold.py`. Both raise a named `KeyError` on an unknown
  package rather than emitting an unconstrained dependency.
- `scripts/refresh_versions.py` — queries the npm and PyPI registries for current versions.
  Dry-run by default. Its policy auto-applies only within-major bumps that have settled for
  14 days, and routes to human review: majors, pre-1.0 minors (`0.x`, where a minor is the
  breaking one), and `0.0.x` patches. Prereleases are never adopted, even when a registry's
  `latest` tag points at one.
- `scaffold.py --version-status` — reports manifest age so the wizard can warn when its version
  data is stale before recommending frameworks.
- `project-scaffolding/assets/observations.md` — append-only log of what real scaffolding
  sessions revealed.
- **`scaffolding-maintainer` skill** — maintains the scaffolder along two separate paths: fact
  refresh from registries, and procedure improvement from recorded observations.
- `scaffolding-maintainer/scripts/verify_scaffold.py` — generates all 19 project configurations,
  validates the output, and diffs it against a golden baseline.
- `tests/golden/` — committed baseline of generated output, so any change to what users receive
  shows up as a reviewable diff.

### Changed

- Refreshed 44 dependency versions from the npm and PyPI registries — all within-major floor
  raises (`zustand ^5.0.0→^5.0.15`, `@tanstack/react-query ^5.0.0→^5.102.8`,
  `tailwindcss ^4.1.0→^4.3.3`, `pydantic >=2.10.0→>=2.13.5`, and others). Golden baseline
  re-snapshotted; 18 generated files changed, no template changes required.
- 63 updates are held for review as major or pre-1.0 breaking bumps, including `typescript` 5→7,
  `vite` 7→8, `vitest` 3→5, `django` 5→6, `zod` 3→4, `fastapi` 0.115→0.141. These need the
  template-drift check before being applied.
- `ProjectConfig` runtime defaults (`node_version`, `python_version`) now read from the manifest
  instead of being hardcoded.
- SKILL.md's Default Recommendations table no longer lists runtime versions; they are read from
  the manifest so the table cannot drift from what the scaffolder generates.
- Packaging now includes `assets/` — without it the skill fails at import.
- README installation instructions now cover both skills, document the `assets/` requirement, and
  add a "Keeping It Current" section explaining the refresh workflow and its `->` / `!!` markers.
  Corrected badge links that pointed at pre-restructure paths.

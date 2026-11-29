# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `--install` mode in `verify_scaffold.py`: installs every generated JS project and runs its
  build, lint and test scripts. Generation checks cannot catch a template that imports a package
  nobody declared; this mode found 13 such defects that had been shipping silently.
- In-series fallback in `refresh_versions.py`: a package whose major is held for review now still
  advances within the series it already pins, so a deferred major no longer freezes its patches.
- Example tests for react, nextjs, express and nestjs, so `npm test` passes on a fresh project.
- `packageManager` field and an example workspace package for monorepos (turbo 2.x requires both).
- `--install` now covers Python projects. Each gets a fresh virtualenv on the manifest's target
  Python (`--python` overrides), installs its requirements, then runs a Django system check or an
  entry-point import, plus `ruff check` and `pytest` when installed. It found two FastAPI template
  defects, logged in `observations.md`.
- `==` lines in the `refresh_versions.py` report list held packages with the latest available
  version and the recorded reason, so holds can actually be revisited.
- "Start Here" step in the maintainer skill: shows manifest age and open observations, so the
  path with work is chosen first.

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

### Fixed

Thirteen pre-existing defects in generated projects, all found by install-based verification:

- **react / nextjs** — `@types/react` and `@types/react-dom` were never declared; `tsc` failed
  with TS7016 on every import.
- **react** — `vitest.config.ts` set the jsdom environment without declaring `jsdom`.
- **nextjs** — `src/lib/utils.ts` imported `clsx` and `tailwind-merge`, neither declared.
- **nextjs** — `next lint` was removed in Next.js 16; the lint script now runs ESLint against
  eslint-config-next's flat config directly, dropping `FlatCompat` and `@eslint/eslintrc`.
- **express / typescript library** — declared a lint script and ESLint dependency but never wrote
  an `eslint.config.js`; express also never declared `eslint` itself.
- **react (JavaScript variant)** — flat config declared no `files` patterns, so ESLint ignored
  `.jsx` entirely; adding them exposed missing JSX parser options, browser globals, and
  `react/jsx-uses-vars`.
- **express** — the error handler's required 4th parameter tripped `no-unused-vars`.
- **nestjs** — `moduleResolution: bundler` with `module: CommonJS` was invalid (TS5095); jest had
  no ts-jest transform; TypeScript 6 no longer resolves `@types/jest` implicitly.
- **electron** — TypeScript sources were never compiled and `main` pointed at a `.js` file that
  never existed, so `electron-builder` failed.
- **monorepo** — declared both npm `workspaces` and `pnpm-workspace.yaml` over empty directories.
- **all vite-based projects** — no `"type": "module"` despite ESM configs; `__dirname` in Vite
  configs replaced with `import.meta.url` resolution.
- **tsconfig** — `baseUrl` is deprecated in TypeScript 6 (TS5101); removed.

- **fastapi** — pytest was a dev dependency but no test existed, so `pytest` exited 5 on a fresh
  project. Projects with pytest now get a health-check test, `tests/__init__.py` so plain
  `pytest` can import `app`, and an explicit `asyncio_default_fixture_loop_scope`.
- **fastapi (SQLAlchemy)** — `alembic/env.py` failed the project's own `ruff check` (I001).
  Imports are sorted, and `ruff.toml` declares `alembic` third-party, since ruff counts the
  project's `alembic/` folder as first-party.
- **fastapi** — Starlette 1.10 deprecates `httpx` in its test client in favour of `httpx2`. The
  dev requirements now declare `httpx2`, and the manifest replaces `httpx` with
  `httpx2 >=2.16.0`, the newest release past the 14-day settling window.
- **fastapi** — `app/core/config.py` used Pydantic's class-based `Config`, deprecated since 2.0;
  it now sets `model_config = SettingsConfigDict(env_file=".env")`.

13 of 14 JS project types now install, build, lint and test cleanly. Angular installs but its CLI
requires Node >=24.15.0, which is above the Node 24.9 used for verification.

Maintainer tooling:

- **`verify_scaffold.py --install`** ran in the tree that `--compare` and `--snapshot` read, so
  `node_modules` and lockfiles showed up as diffs and could be snapshotted into `tests/golden`.
  Installs now run in a copy.
- **`verify_scaffold.py`** failure summaries now keep `file:line:col:` diagnostics, which tools
  like ruff print without any error keyword.
- **Maintainer SKILL.md** — Path A called `scripts/verify_scaffold.py` from `project-scaffolding/`,
  where it does not exist; every command now runs from the repository root. The baseline staging
  check counted changed files instead of all tracked files.
- **Repackaging** used `zip -r`, which never removes deleted files from an existing package; it
  now uses `zip -r -FS`.
- **`template-drift.md`** said the refresher does not flag `0.x` minor bumps; it does.

### Changed

- **TypeScript pinned to 6.0.x.** TypeScript 7 is unusable: typescript-eslint peers
  `typescript <6.1.0`. Angular 22 peers `>=6.0 <6.1`, so 6.0.x is the only version satisfying
  both, and adopting it required moving Angular 19 -> 22 in the same change.
- **Angular 19 -> 22**, forced by the TypeScript constraint above.
- **Adopted after empirical verification**: vite 8, @vitejs/plugin-react 6 (which peers vite ^8
  and must move with it), @vitejs/plugin-vue 6, vitest 5, @testing-library/jest-dom 7,
  @sveltejs/adapter-auto 7, vue-tsc 3.
- **ESLint held at 9.x.** eslint-config-next 16 crashes on ESLint 10
  (`scopeManager.addGlobals is not a function`).
- 56 held packages advanced within their existing series.

- Refreshed 44 dependency versions from the npm and PyPI registries — all within-major floor
  raises (`zustand ^5.0.0→^5.0.15`, `@tanstack/react-query ^5.0.0→^5.102.8`,
  `tailwindcss ^4.1.0→^4.3.3`, `pydantic >=2.10.0→>=2.13.5`, and others). Golden baseline
  re-snapshotted; 18 generated files changed, no template changes required.
- `ProjectConfig` runtime defaults (`node_version`, `python_version`) now read from the manifest
  instead of being hardcoded.
- SKILL.md's Default Recommendations table no longer lists runtime versions; they are read from
  the manifest so the table cannot drift from what the scaffolder generates.
- Packaging now includes `assets/` — without it the skill fails at import.
- README installation instructions now cover both skills, document the `assets/` requirement, and
  add a "Keeping It Current" section explaining the refresh workflow and its `->` / `!!` markers.
  Corrected badge links that pointed at pre-restructure paths.

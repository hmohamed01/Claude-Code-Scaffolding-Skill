# Scaffolding Observations

Append-only log of what real scaffolding sessions revealed. The `scaffolding-maintainer` skill
reads this file to decide what to change.

Format: `DATE | TAG | project-type | one-line factual description`

Tags: `default-rejected` · `missing-option` · `broken-output` · `template-drift`

Record only what actually happened. Do not log routine successes — they carry no signal.
Do not delete entries when acting on them; the maintainer marks them resolved instead.

---

<!-- entries below, newest last -->
2026-09-12 | broken-output | react | TS project omits @types/react and @types/react-dom; `tsc --noEmit` fails with TS7016 on every import -> RESOLVED 2026-09-13: added @types/react and @types/react-dom to React and Next.js TypeScript projects
2026-09-12 | broken-output | nextjs | same missing @types/react and @types/react-dom -> RESOLVED 2026-09-13: added @types/react and @types/react-dom to React and Next.js TypeScript projects
2026-09-12 | broken-output | react | vitest.config.ts sets environment 'jsdom' but jsdom is not a devDependency; `vitest run` aborts with MISSING DEPENDENCY -> RESOLVED 2026-09-13: added jsdom wherever the vitest environment is jsdom
2026-09-12 | broken-output | react | scaffold creates tests/unit and tests/e2e but no test file, so `npm test` exits 1 on a fresh project (also express, nestjs, nextjs, angular, monorepo) -> RESOLVED 2026-09-13: example tests added for react, nextjs, express and nestjs
2026-09-12 | broken-output | react | package.json lacks "type": "module" while eslint.config.js and vitest.config.ts are ESM; Node warns MODULE_TYPELESS_PACKAGE_JSON and Vite warns the native config loader will reject it -> RESOLVED 2026-09-13: vite-based projects now set type: module; vite configs use import.meta URL instead of __dirname
2026-09-12 | template-drift | react | typescript-eslint 8.70.0 peers typescript "<6.1.0", so TypeScript 7 cannot be adopted while ESLint support is enabled -> RESOLVED 2026-09-13: TypeScript pinned to 6.0.x, which satisfies typescript-eslint (<6.1.0) and Angular 22 (>=6.0 <6.1)
2026-09-12 | broken-output | nextjs | src/lib/utils.ts imports clsx and tailwind-merge but neither is a dependency; `npm run build` fails type checking with TS2307 -> RESOLVED 2026-09-13: both added to the Next.js dependencies
2026-09-12 | broken-output | nextjs | lint script ran `next lint`, removed in Next.js 16; it parses "lint" as a directory and errors -> RESOLVED 2026-09-13: lint script now runs eslint directly against the generated flat config
2026-09-12 | broken-output | react | lint script hardcoded `--ext .ts,.tsx`, so the --javascript variant (.jsx files) matched no files and ESLint errored -> RESOLVED 2026-09-13: flat config now declares files patterns; --ext dropped
2026-09-12 | broken-output | nextjs | eslint.config.js imports FlatCompat from @eslint/eslintrc but the package was never declared -> RESOLVED 2026-09-13: Next.js now imports eslint-config-next's flat config directly; FlatCompat and @eslint/eslintrc removed
2026-09-12 | broken-output | nextjs | vitest and @testing-library/react declared but no vitest.config, setup file, jsdom, or test existed, so `npm test` always failed -> RESOLVED 2026-09-13: vitest config, setup and an example test added
2026-09-12 | broken-output | express | declares an eslint lint script and dependency but never writes eslint.config.js; `npm run lint` aborts -> RESOLVED 2026-09-13: express now writes a flat config and declares eslint deps
2026-09-12 | broken-output | typescript | same missing eslint.config.js for the library template -> RESOLVED 2026-09-13: typescript library now writes a flat config
2026-09-12 | broken-output | react | generated flat config declared no files patterns, so ESLint 10 ignored .jsx/.tsx entirely and errored that all files were ignored -> RESOLVED 2026-09-13: flat config declares files patterns for the project's extensions
2026-09-12 | broken-output | express | lint script present but eslint, @eslint/js and typescript-eslint were never devDependencies; `npm run lint` fails with "eslint: command not found" -> RESOLVED 2026-09-13: express now declares them
2026-09-12 | broken-output | react | JavaScript variant's flat config lacked parserOptions.ecmaFeatures.jsx, so ESLint failed to parse .jsx with "Unexpected token <" -> RESOLVED 2026-09-13: JSX parser option, browser globals and react/jsx-uses-vars added for the JavaScript variant
2026-09-12 | template-drift | typescript | tsconfig set "baseUrl", deprecated in TypeScript 6 (TS5101); removed since "paths" resolves relative to tsconfig without it -> RESOLVED 2026-09-13: baseUrl removed; library build sets ignoreDeprecations for tsup's dts pass
2026-09-12 | broken-output | react | JavaScript variant's flat config declared no browser globals, so no-undef flagged document/window -> RESOLVED 2026-09-13: globals.browser wired into the JavaScript variant config
2026-09-12 | template-drift | angular | Angular 19 peers typescript >=5.5 <5.9 and Angular 22 peers >=6.0 <6.1; the in-series TypeScript 5.9 bump broke Angular 19 until both moved together -> RESOLVED 2026-09-13: TypeScript 6.0.x and Angular 22 adopted together
2026-09-12 | template-drift | express | tsconfig used moduleResolution "node" (node10), deprecated in TypeScript 6 (TS5107); moved to node16 for express and nestjs -> RESOLVED 2026-09-13: express and nestjs moved to node16
2026-09-12 | broken-output | express | error-handler template tripped no-unused-vars on the required 4th arity parameter; renamed to _next and configured argsIgnorePattern -> RESOLVED 2026-09-13: renamed to _next with argsIgnorePattern configured
2026-09-12 | broken-output | express | no example test, so `npm test` failed on a fresh project -> RESOLVED 2026-09-13: supertest-based health test added
2026-09-12 | template-drift | nextjs | eslint-config-next 16.x is incompatible with ESLint 10 (TypeError: scopeManager.addGlobals is not a function); ESLint held at 9.x across all templates -> RESOLVED 2026-09-13: ESLint held at 9.x in the manifest with a recorded reason
2026-09-12 | broken-output | electron | TypeScript sources were never compiled and "main" pointed at src/main/index.js, so electron-builder failed with a missing entry file -> RESOLVED 2026-09-13: tsconfig, compile step and dist-based main/build files added
2026-09-12 | broken-output | monorepo | turbo 2.x requires a packageManager field, and the root declared both npm workspaces and pnpm-workspace.yaml over empty directories -> RESOLVED 2026-09-13: packageManager field, an example package, and a single workspace declaration added
2026-09-12 | broken-output | nestjs | jest had no ts-jest transform and TypeScript 6 no longer picks up @types/jest implicitly; added a jest config, explicit types, and an example spec -> RESOLVED 2026-09-13: jest config, explicit types and an example spec added
2026-09-13 | broken-output | angular | Angular CLI 22 requires Node >=24.15.0; builds fail on older Node 24 releases -> WONTFIX 2026-09-13: environment requirement, not a template defect; noted in the manifest
2026-11-28 | broken-output | fastapi | pytest and pytest-asyncio are dev dependencies but no test file exists, so `pytest` exits 5 ("no tests ran") on a fresh project, in both the sqlalchemy and sqlmodel variants; pytest-asyncio also warns that asyncio_default_fixture_loop_scope is unset -> RESOLVED 2026-11-28: example health test and tests/__init__.py written whenever pytest is enabled; pyproject sets asyncio_default_fixture_loop_scope
2026-11-28 | broken-output | fastapi | alembic/env.py template imports are unsorted, so the project's own `ruff check` fails with I001 on a fresh project (sqlalchemy variant) -> RESOLVED 2026-11-28: imports sorted, and ruff.toml declares alembic third-party, since ruff counts the project's alembic/ folder as first-party
2026-11-28 | template-drift | fastapi | Starlette 1.10 warns "Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead" whenever fastapi.testclient is imported; the dev requirements declare httpx -> RESOLVED 2026-11-29: dev requirements declare httpx2 (>=2.16.0, newest release past the settling window); httpx removed from the manifest
2026-11-28 | template-drift | fastapi | app/core/config.py gives BaseSettings a class-based `Config`, which Pydantic 2.14 flags as PydanticDeprecatedSince20 (removed in V3) on every import -> RESOLVED 2026-11-29: Settings uses model_config = SettingsConfigDict(env_file=".env")

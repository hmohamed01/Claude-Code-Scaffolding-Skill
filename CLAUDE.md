# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **Claude Code skill** that provides IDE-grade project scaffolding functionality, comparable to WebStorm and PyCharm project wizards. It supports 70+ project types across web, mobile, desktop, and backend development.

### Architecture

This repository ships **two skills**: the scaffolder itself, and a maintainer that keeps it current.

```
project-scaffolding/             # BASE SKILL - creates projects
├── SKILL.md                     # Skill definition - user interface and wizard workflow
├── scripts/
│   ├── scaffold.py              # Core scaffolding engine (2900+ lines)
│   └── refresh_versions.py      # Queries npm/PyPI, proposes manifest updates
├── references/
│   ├── frameworks.md            # Framework-specific configuration guides
│   ├── wizard-options.md        # Per-framework configuration choices
│   └── best-practices.md        # Architecture patterns and conventions
└── assets/
    ├── versions.json            # SINGLE SOURCE OF TRUTH for every dependency version
    └── observations.md          # Append-only log of what real sessions revealed

scaffolding-maintainer/          # IMPROVER SKILL - keeps the base skill current
├── SKILL.md                     # Two paths: fact refresh, procedure improvement
├── references/
│   ├── template-drift.md        # Which templates a major bump invalidates
│   └── review-workflow.md       # Patching procedure, adding a project type
└── scripts/verify_scaffold.py   # Generates every type, validates, diffs vs baseline

tests/golden/                    # Golden baseline of generated output (committed)
```

**Key architectural principles:**
- **SKILL.md** is the contract - it defines what projects can be created and the interactive wizard flow
- **scaffold.py** is the implementation - a comprehensive Python engine that generates project structures
- **references/** contains deep knowledge - framework configurations, best practices, tooling options
- **`assets/versions.json` is the only place a version number may live.** `scaffold.py` resolves
  every dependency through `v()` (npm) or `req()` (PyPI); both raise on an unknown package rather
  than emitting an unconstrained dependency. Never hardcode a version anywhere else.
- **Version facts come from registries, never from recall.** Only `refresh_versions.py` may change
  version numbers, and it is dry-run by default.

## Self-Improvement Model

Two mechanisms write back into the base skill, and they must not be conflated:

| Path | Changes | Source of truth | Entry point |
|------|---------|-----------------|-------------|
| Fact refresh | version numbers | npm / PyPI registries | `refresh_versions.py` |
| Procedure improvement | SKILL.md, references, templates, wizard options | `assets/observations.md` | `scaffolding-maintainer` skill |

Model recall of package versions is unreliable, so a "self-improving" loop must never be allowed
to write version numbers from memory — that path is scripted and registry-backed on purpose.

## How the Skill Works

### Trigger Patterns
The skill activates when users request project creation:
- "Create a new [framework] project"
- "Create a simple website" / "Create HTML/CSS project"
- "Set up a [language] application"
- "Initialize a [mobile/desktop/web] app"
- "Build a Chrome extension"

### Wizard Flow (SKILL.md Lines 10-688)
1. **Project Category & Type Selection** - Present 70+ options organized by category
2. **Basic Configuration** - Name, description, author, license
3. **Language & SDK** - Version selection (Node.js, Python, Go, Rust, Java)
4. **Framework Options** - CSS frameworks, state management, routing, ORM
5. **Code Quality Tools** - Linting, formatting, testing
6. **DevOps Configuration** - Docker, CI/CD, deployment targets

### Project Type Categories
- **Static Websites**: HTML/CSS, HTML+Sass, HTML+Tailwind, landing pages
- **Frontend**: React, Next.js, Vue, Nuxt, Svelte, Angular, Astro, Remix, Solid, Qwik
- **Mobile/Desktop**: React Native, Expo, Flutter, Tauri, Electron, Ionic
- **Backend (JS/TS)**: Express, NestJS, Fastify, Hono, Elysia, tRPC, Koa
- **Backend (Python)**: FastAPI, Django, Flask, Litestar
- **Backend (Go)**: Gin, Fiber, Echo, Chi
- **Backend (Rust)**: Axum, Actix, Rocket
- **Backend (Java/Kotlin)**: Spring Boot, Quarkus, Ktor, Micronaut
- **Libraries**: TypeScript NPM, Python PyPI, Go Module, Rust Crate
- **CLI Tools**: Node.js CLI, Python CLI (Typer/Click), Go CLI (Cobra), Rust CLI (Clap)
- **Extensions**: Chrome Extension, Firefox Extension, VS Code Extension, Figma Plugin
- **Serverless**: AWS Lambda, Cloudflare Workers, Vercel Functions, Supabase Functions
- **Monorepos**: Turborepo, Nx Workspace, pnpm Workspace

## Working with scaffold.py

### Core Components

**ProjectConfig dataclass** (lines 64-101): Configuration object passed to all project creators
- SDK/runtime versions (Node, Python, Go, Rust, Java)
- Framework options (CSS, database, ORM)
- Tooling flags (ESLint, Prettier, testing, Docker, CI)

**ProjectScaffolder class** (lines 103-2834): Main scaffolding engine
- `create_project()` - Entry point, delegates to project-type-specific methods
- `_create_react()`, `_create_nextjs()`, `_create_fastapi()`, etc. - Project generators
- Helper methods for common files, configs, Docker, CI/CD

### Project Generator Pattern

Each `_create_[framework]()` method follows this pattern:
1. **Create directory structure** - Use `_create_dirs()` for nested folders
2. **Define dependencies** - Build `deps` and `dev_deps` dictionaries
3. **Generate package.json/pyproject.toml** - Use `_create_package_json()` or write directly
4. **Create config files** - TypeScript, ESLint, Prettier, Tailwind, etc.
5. **Write source files** - Entry points, app files, example components
6. **Add common files** - Use `_create_common_files()` for .gitignore, README, .env.example

### Important Methods

- **`_create_tsconfig(config, framework)`** (lines 1217-1301): TypeScript config generator
  - Framework-specific configs for: react, nextjs, vue, node, library, nestjs, angular
  - Handles strict mode, path aliases, module resolution

- **`_create_common_files(path, config, python=False)`** (lines 1303-1509):
  - Generates .gitignore (different for Python vs JS)
  - Creates .env.example with sensible defaults
  - Writes README.md with setup instructions
  - Configures VS Code settings for linting/formatting
  - Sets up GitHub Actions workflows
  - Adds Docker configuration

- **Template content methods** (lines 1706-2833): Generate file contents
  - Vite configs, React components, Next.js layouts
  - FastAPI/Django project structures
  - Express/NestJS boilerplate
  - Python/Node.js CLI templates

### Key Design Decisions

1. **Native CLI tools preferred**: The code recommends using official CLIs (create-next-app, create-vite) when available, scaffold.py provides fallback/augmentation

2. **Multi-stage Docker builds**: All Docker configs use multi-stage builds for optimization

3. **Type safety everywhere**: TypeScript strict mode by default, Python type hints encouraged

4. **Modern tooling defaults**: Vite over CRA, Ruff over Flake8+Black, pnpm over npm

## Modifying the Skill

### Adding a New Project Type

1. **Update SKILL.md**: Add to the project type list (lines 18-152) with clear description
2. **Add to wizard options**: Include in the formatted table in SKILL.md
3. **Implement creator method** in scaffold.py:
   ```python
   def _create_[framework](self, path: Path, config: ProjectConfig):
       # 1. Create directories
       self._create_dirs(path, ["src", "tests", ...])

       # 2. Define dependencies - versions resolve from assets/versions.json,
       #    never as literals. v() for npm, req() for PyPI.
       deps = {"framework": v("framework")}
       dev_deps = {"typescript": v("typescript")}

       # 3. Create package.json/pyproject.toml
       package_json = self._create_package_json(config, deps, dev_deps, scripts)

       # 4. Write config files
       # 5. Create source files
       # 6. Add common files
       self._create_common_files(path, config)
   ```
4. **Map in create_project()**: Add to the `creators` dict (line 118)
5. **Add template methods**: Create `_[framework]_[file]()` methods for file contents

### Adding Framework Options

To add a new CSS framework, ORM, or other option:
1. Add to the relevant Enum (lines 18-61): `CSSFramework`, `Database`, `ORM`, etc.
2. Update ProjectConfig dataclass if needed (lines 64-101)
3. Add conditional logic in project creators to handle the new option
4. Update SKILL.md to document the new option in the wizard workflow

### Updating Dependencies

Versions live only in `assets/versions.json`. There are no version literals in `scaffold.py` to
search for — a grep that finds one has found a bug.

- Run `scripts/refresh_versions.py` to propose updates from the registries
- Review `!!` major bumps against `scaffolding-maintainer/references/template-drift.md`
- Consider updating references/frameworks.md when a major changes documented patterns

## Testing Approach

The scaffold.py script is designed to be run standalone:
```bash
# Test the scaffolding engine directly
python scripts/scaffold.py react my-test-app --typescript --tailwind

# Or use through Claude Code
# Just ask: "Create a React app with TypeScript and Tailwind"
```

To verify changes:
1. Run scaffold.py with various project types
2. Check generated directory structure
3. Verify all config files are valid (no syntax errors)
4. Test that `npm install` / `pip install` succeeds
5. Confirm dev server starts: `npm run dev` / `uvicorn app.main:app`

## Common Tasks

### Update a Runtime Version (Node, Python, Go, Java)
Edit the `runtimes` map in `project-scaffolding/assets/versions.json`. `ProjectConfig` reads its
defaults from there, so no code change is needed. Dockerfile and GitHub Actions templates
interpolate `config.node_version` / `config.python_version`, so they follow automatically.
Verify with `verify_scaffold.py --compare` and inspect the diff.

### Update a Dependency Version
Never by hand. Run `python3 scripts/refresh_versions.py` from `project-scaffolding/`, review the
report, then `--apply`. Major bumps are reported as `!!` and need the template check in
`scaffolding-maintainer/references/template-drift.md` first.

### Add New Testing Framework
1. Add the packages to `assets/versions.json` (real versions from the registry)
2. Add to project creator conditionals (e.g., in `_create_react()`), resolving via `v()`
3. Create test config file (e.g., `_vitest_config()`, `_jest_config()`)
4. Update package.json scripts
5. Add a matrix entry in `verify_scaffold.py` so the new branch is covered

### Customize Project Templates
Template methods return strings with file contents. To customize:
1. Find the relevant method (e.g., `_react_app()` for React App.tsx)
2. Modify the returned string
3. Use f-strings to inject config values: `f"{config.name}"`

## Packaging

After any changes, repackage the affected `.skill` file at the repo root:

```bash
(cd project-scaffolding && zip -r -FS ../project-scaffolding.skill SKILL.md scripts/ references/ assets/ -x '*.DS_Store' '*/__pycache__/*')
(cd scaffolding-maintainer && zip -r -FS ../scaffolding-maintainer.skill SKILL.md scripts/ references/ -x '*.DS_Store' '*/__pycache__/*')
```

`-FS` syncs each archive with the files on disk, so deleted files leave the package too.

**`assets/` must be included** in the base skill package — `scaffold.py` reads
`assets/versions.json` at import and exits with a missing-manifest error without it.

Before repackaging, run the verification harness:

```bash
python3 scaffolding-maintainer/scripts/verify_scaffold.py --compare
```

A change that should not alter generated output must produce an empty diff. When the diff is
intended, re-baseline with `--snapshot` and commit `tests/golden/` alongside the change — staging
it with `git add -f`, because the generated projects carry their own `.gitignore` files that
would otherwise silently drop parts of the baseline.

## Important Notes

- **SKILL.md is the source of truth** for what the skill can do - always update it when adding features
- **Keep scaffold.py and SKILL.md in sync** - options in SKILL.md must be implemented in scaffold.py
- **Repackage the .skill file** after any changes to `project-scaffolding/` — see Packaging section above
- **Use type hints** - The codebase uses Python dataclasses and type hints throughout
- **Follow the pattern** - New project creators should match the structure of existing ones
- **Test locally first** - scaffold.py can be run directly without Claude Code for faster iteration
- **Version consistency** - Guaranteed by `assets/versions.json`; never reintroduce a version literal
- **Verify before packaging** - `verify_scaffold.py --compare` must pass; an unexplained diff means investigate, not re-snapshot

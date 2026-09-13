# Template Drift: Checking Majors Before Applying Them

A major version bump changes two things, and the refresher can only see one of them.

1. **The number** in `assets/versions.json` — mechanical, safe to update.
2. **The template source** in `scaffold.py` that the number implies — the `_react_app()`,
   `_fastapi_main()`, `_django_settings_base()` methods and friends write code *written against a
   specific major*. Bumping React from 19 to 20 while `_react_app()` still emits a removed API
   produces a project whose `package.json` and whose source code disagree.

This is why `refresh_versions.py` marks majors as `!!` review instead of applying them. Work
through this file before using `--include-review`.

## Procedure

For each package on a `!!` line:

1. **Find what the templates emit for it.** Use the map below, or grep for the package's public
   API surface in `scaffold.py`.
2. **Read the upstream migration notes** for that major — the package's own changelog or upgrade
   guide, fetched, not recalled.
3. **Decide**:
   - Templates unaffected → apply the bump, re-snapshot, done.
   - Templates affected → update the template methods *in the same change* as the version bump.
     Never land one without the other.
   - Ecosystem not ready (peer deps, plugin lag) → add to `hold` in the manifest with a reason.
4. **Re-run** `verify_scaffold.py --compare`, read the diff, then `--snapshot` to re-baseline.

## Package → Template Map

| Package | Template methods to check | What a major typically breaks |
|---------|---------------------------|-------------------------------|
| `react`, `react-dom` | `_react_main`, `_react_app`, `_react_index_html` | Root rendering API, hook semantics, ref handling, removed lifecycle shims |
| `next` | `_nextjs_config`, `_nextjs_layout`, `_nextjs_page` | Router conventions, metadata exports, async request APIs, config keys |
| `vue` | `_vue_main`, `_vue_app`, `_vue_vite_config` | App creation, reactivity transform availability, SFC compiler options |
| `svelte`, `@sveltejs/kit` | `_svelte_config`, `_svelte_page`, `_svelte_layout`, `_svelte_app_html` | Runes vs stores, load-function signatures, adapter interface |
| `@angular/*` | `_angular_config` | Builder names in angular.json, standalone bootstrap, control-flow syntax |
| `vite`, `@vitejs/plugin-*` | `_vue_vite_config`, `_svelte_vite_config`, `_generate_vite_config` | Config option renames, plugin peer ranges, default build target |
| `tailwindcss` | `_create_tailwind_config`, `_css_globals` | Config format vs CSS-first `@import`/`@theme`, directive names |
| `eslint`, `typescript-eslint`, `@eslint/js` | `_create_eslint_config` | Flat config shape, rule renames, plugin export style |
| `vitest`, `@testing-library/*` | `_vitest_config`, `_vitest_setup` | Config keys, environment names, matcher import paths |
| `express` | `_express_index`, `_express_app`, `_express_error_handler`, `_express_routes` | Error-handling signature, router behaviour, body parsing |
| `@nestjs/*` | `_nestjs_main`, `_nestjs_app_module`, `_nestjs_controller`, `_nestjs_service` | Decorator imports, module registration, lifecycle hooks |
| `electron` | `_create_electron` templates | Context isolation defaults, preload requirements, removed remote APIs |
| `fastapi`, `pydantic` | `_fastapi_main`, `_fastapi_config`, `_fastapi_db_session`, `_fastapi_db_base` | Lifespan vs startup events, settings/validator syntax, response models |
| `django` | `_django_settings_base`, `_django_settings_dev`, `_django_settings_prod`, `_django_urls`, `_django_wsgi`, `_django_asgi` | Settings keys, middleware paths, URL helpers, async entrypoints |
| `sqlalchemy` | `_fastapi_db_session`, `_fastapi_db_base` | Declarative base style, session construction, typing of mapped columns |
| `typescript` | `_create_tsconfig` | Compiler flag defaults, module resolution modes, removed options |

## The 0.x Trap

Semantic versioning treats `0.x` specially: for a pre-1.0 package, a **minor** bump is the
breaking one. `fastapi`, `sqlmodel`, `uvicorn`, `ruff`, and `asyncpg` are all `0.x` in the current
manifest.

`is_major_bump()` compares only the leading component, so it will **not** flag `0.115 -> 0.141` as
major even though that range can contain breaking changes. When reviewing a `0.x` package, treat a
minor bump with the same care as a major one, and check the template map above regardless of what
the refresher reported.

## Holds

A hold is a deliberate, documented decision not to track latest. Record the reason, because a bare
pin becomes unexplainable within months:

```json
"hold": {
  "react-native": "must match the Expo SDK version the wizard offers",
  "eslint": "waiting on typescript-eslint flat-config support for the next major"
}
```

Revisit holds whenever Path A runs — a hold whose reason has expired is just a stale pin.

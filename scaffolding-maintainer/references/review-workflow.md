# Review Workflow

Full procedure for Path B — patching the skill based on recorded observations.

## Reading the Log

`project-scaffolding/assets/observations.md` is append-only. Each line:

```
DATE | TAG | project-type | description
```

Group by tag first, then by project type. Count independent entries before concluding anything —
the log records what happened, not how often it matters.

### Evidence thresholds

| Change | Evidence needed |
|--------|-----------------|
| Fix broken generated output | One entry. A generator that emits broken code is a bug. |
| Fix a template that drifted from its pinned major | One entry. |
| Add a missing framework or option | One entry justifies investigating; implement if the framework is established, not if it is a niche request. |
| Change a recommended default | Two or three independent entries showing the same preference. One rejection is one user's taste. |
| Remove an option | Sustained non-use plus an upstream deprecation. Removal breaks existing users' expectations. |

State the evidence count when proposing a change: "three `default-rejected` entries across two
months all chose X over Y" is an argument; "users seem to prefer X" is not.

## Closing Entries

Never delete. Append the outcome to the line:

```
2026-09-12 | missing-option | backend | user asked for Encore.ts, not in wizard -> RESOLVED 2026-10-02: added to wizard-options.md and _create_encore()
2026-08-01 | default-rejected | react | user chose Jest over Vitest -> WONTFIX 2026-10-02: single occurrence, Vitest remains the better default
```

This keeps the log auditable and stops the same request being re-litigated every quarter.

## Adding a Project Type

Four files change together. Landing any subset leaves the skill inconsistent — SKILL.md is the
contract, so an option documented there but unimplemented is worse than one that is missing.

### 1. `references/wizard-options.md`

Add the configuration choices under the right category — build tool, CSS framework, state
management, testing, whatever applies to that ecosystem. Match the surrounding format.

### 2. `SKILL.md`

Add the type to the Step 1 project-type list. If a native CLI exists and is the better path, add
it to the CLI Integration table instead of implementing a generator — the skill prefers official
CLIs, and `scaffold.py` exists for cases they do not cover.

### 3. `scripts/scaffold.py`

Register the creator in the `creators` dict inside `create_project()`, then implement it
following the existing pattern:

```python
def _create_encore(self, path: Path, config: ProjectConfig):
    """Create an Encore.ts backend project."""
    self._create_dirs(path, ["src/services", "tests"])

    deps = {"encore.dev": v("encore.dev")}          # v() reads assets/versions.json
    dev_deps = {"typescript": v("typescript")}

    package_json = self._create_package_json(config, deps, dev_deps, {
        "dev": "encore run",
        "test": "encore test" if config.testing else None,
    })
    self._write_json(path / "package.json", package_json)
    self._write_file(path / "src/main.ts", self._encore_main(config))
    self._create_common_files(path, config)
```

**Every dependency goes through `v()` (npm) or `req()` (PyPI).** A hardcoded version defeats the
manifest and will be missed by every future refresh. Both raise a `KeyError` naming the missing
package, so add the entry to `assets/versions.json` first — with a real version from the registry,
not a guess.

For Python generators, requirement strings use `req()` and keep their extras:

```python
requirements = [req("fastapi"), req("uvicorn[standard]"), req("pydantic")]
```

### 4. `scaffolding-maintainer/scripts/verify_scaffold.py`

Add the new type to `MATRIX`, including a second entry if it has meaningful optional branches
(database, ORM, language toggle). A type absent from the matrix is a type nothing tests.

For a Python type whose entry point is not `app/main.py`, `run.py` or `manage.py`, add it to
`python_checks()` as well; otherwise `--install` installs the project but never imports it.

## Landing a Change

```bash
python3 scaffolding-maintainer/scripts/verify_scaffold.py --install --only <changed types>  # installs + checks
python3 scaffolding-maintainer/scripts/verify_scaffold.py --compare                         # what changed vs baseline
```

Read the `--compare` diff as the review artifact — it shows exactly what users will now receive.
When the diff is intended, re-baseline with `--snapshot` and commit the baseline alongside the
code change so the two stay in step.

Then repackage both skills and update `CHANGELOG.md`, as described in SKILL.md.

## What Not To Do

- Do not rewrite SKILL.md wholesale to "modernize" it. Change what the evidence supports.
- Do not add options nobody asked for. The wizard's value is curation; every added choice costs
  the user a decision.
- Do not update version numbers as part of Path B. That is Path A's job and its only safe source
  is the registry.
- Do not re-snapshot a failing `--compare` to make it pass. Understand the diff first.

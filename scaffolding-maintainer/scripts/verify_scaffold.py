#!/usr/bin/env python3
"""Generate every project type and verify the output is valid and unchanged.

Run after any edit to scaffold.py or versions.json.

    python3 verify_scaffold.py             # generate all types, validate configs
    python3 verify_scaffold.py --snapshot  # record current output as golden baseline
    python3 verify_scaffold.py --compare   # diff current output against the baseline
    python3 verify_scaffold.py --install   # also install every project and run its checks

--compare is the safety net for refactors: a change that should not alter generated
output must produce an empty diff. An unexplained diff means investigate, not re-snapshot.
"""

import argparse
import filecmp
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_SCAFFOLD = REPO_ROOT / "project-scaffolding" / "scripts" / "scaffold.py"
DEFAULT_GOLDEN = REPO_ROOT / "tests" / "golden"
MANIFEST = REPO_ROOT / "project-scaffolding" / "assets" / "versions.json"

# Representative flag combinations covering every implemented creator and the
# optional branches (database, orm, docker, ci, features) inside them.
MATRIX = [
    ("react", ["--typescript", "--tailwind", "--docker", "--github-actions",
               "--features", "zustand,tanstack-query,react-router"]),
    ("react", ["--javascript"]),
    ("nextjs", ["--typescript", "--tailwind", "--database", "postgresql", "--orm", "prisma"]),
    ("vue", ["--typescript"]),
    ("nuxt", ["--typescript"]),
    ("svelte", ["--typescript"]),
    ("angular", ["--typescript"]),
    ("express", ["--typescript", "--database", "postgresql"]),
    ("nestjs", ["--typescript"]),
    ("fastapi", ["--database", "postgresql", "--orm", "sqlalchemy"]),
    ("fastapi", ["--database", "sqlite", "--orm", "sqlmodel"]),
    ("django", ["--database", "postgresql"]),
    ("flask", []),
    ("python", []),
    ("typescript", ["--typescript"]),
    ("cli", ["--typescript"]),
    ("electron", ["--typescript"]),
    ("monorepo", ["--typescript"]),
    ("html", ["--tailwind"]),
]


def generate_all(scaffold: Path, destination: Path) -> list:
    """Run the scaffolder for every matrix entry. Returns a list of failure strings."""
    failures = []
    for index, (project_type, flags) in enumerate(MATRIX):
        name = f"{project_type}-{index}"
        result = subprocess.run(
            [sys.executable, str(scaffold), project_type, name, *flags],
            cwd=destination, capture_output=True, text=True,
        )
        if result.returncode != 0:
            failures.append(f"{project_type} {' '.join(flags)}\n{result.stdout}{result.stderr}")
    return failures


def validate_configs(root: Path) -> list:
    """Every generated JSON file must parse, and carry no unresolved version placeholder."""
    problems = []
    for path in root.rglob("*.json"):
        try:
            content = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            problems.append(f"invalid JSON: {path.relative_to(root)}: {error}")
            continue
        for section in ("dependencies", "devDependencies"):
            for package, constraint in (content.get(section) or {}).items():
                if not isinstance(constraint, str) or not constraint.strip():
                    problems.append(f"{path.relative_to(root)}: {package} has empty version")
                elif constraint in ("*", "latest", "None"):
                    problems.append(
                        f"{path.relative_to(root)}: {package} pinned to {constraint!r} "
                        f"- a manifest lookup probably failed"
                    )
    for path in root.rglob("requirements*.txt"):
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and not any(
                operator in stripped for operator in (">=", "==", "~=", "<", ">")
            ):
                problems.append(f"{path.relative_to(root)}: unconstrained requirement {stripped!r}")
    return problems


def _salient(output: str, limit: int = 8) -> list:
    """Pick the lines that explain a failure, not just the last lines printed.

    Stack traces and progress spinners crowd out the actual cause, so prefer
    lines that name an error or a file:line:col location, and fall back to the
    first lines only when none match.
    """
    lines = [l.rstrip() for l in output.splitlines() if l.strip()]
    markers = ("error", "Error:", "ERESOLVE", "peer ", "Could not resolve",
               "not found", "Cannot find", "failed", "✖")
    noise = ("    at ", "npm error A complete log", "npm error For a full report")
    location = re.compile(r"^\S+:\d+:\d+:")
    picked = [l for l in lines
              if (any(m in l for m in markers) or location.match(l))
              and not any(l.lstrip().startswith(n.strip()) for n in noise)]
    return (picked or lines)[:limit]


def target_python() -> str:
    """Find the interpreter for the Python version the manifest targets.

    Generated projects declare requires-python from the manifest, so an older
    interpreter fails installs that succeed for users on the target version.
    """
    version = json.loads(MANIFEST.read_text(encoding="utf-8"))["runtimes"]["python"]
    interpreter = shutil.which(f"python{version}")
    if not interpreter:
        raise SystemExit(f"FAIL: python{version}, the manifest's target, is not on PATH. "
                         "Install it or pass --python.")
    return interpreter


def run_checks(project: Path, checks: list) -> list:
    """Run (label, command) pairs in the project directory, reporting each."""
    problems = []
    for label, command in checks:
        run = subprocess.run(command, cwd=project, capture_output=True, text=True)
        print(f"    {label}: {'ok' if run.returncode == 0 else 'FAILED'}", flush=True)
        if run.returncode != 0:
            problems.append(f"{project.name}: {label} failed\n    "
                            + "\n    ".join(_salient(run.stdout + run.stderr)))
    return problems


def check_node_project(project: Path) -> list:
    """npm install, then run whichever of build/lint/test the project defines."""
    scripts = json.loads((project / "package.json").read_text()).get("scripts", {})
    print(f"  {project.name}: installing...", flush=True)
    result = subprocess.run(["npm", "install", "--no-fund", "--no-audit"],
                            cwd=project, capture_output=True, text=True)
    if result.returncode != 0:
        return [f"{project.name}: npm install failed\n    "
                + "\n    ".join(_salient(result.stdout + result.stderr))]
    checks = []
    for script in ("build", "lint", "test"):
        if script not in scripts:
            continue
        command = ["npm", "run", script]
        if script == "test" and "vitest" in scripts["test"]:
            command = ["npx", "--no-install", "vitest", "run"]
        checks.append((script, command))
    return run_checks(project, checks)


def python_checks(project: Path, venv_python: str) -> list:
    """Decide what an installed Python project must pass, as (label, command) pairs.

    Commands run in order from the project directory. Run installed tools through
    the project's own interpreter, e.g. ("lint", [venv_python, "-m", "ruff", "check", "."]),
    so they resolve from its virtualenv rather than whatever is on PATH.

    Each check is chosen by what the project contains, not by its type name. Importing
    the entry point catches the most common template defect, an import of a package
    nobody declared, even in projects that ship no tests.
    """
    venv_bin = Path(venv_python).parent
    checks = []
    if (project / "manage.py").is_file():
        checks.append(("django check", [venv_python, "manage.py", "check"]))
    for entry_file, module in (("app/main.py", "app.main"), ("run.py", "run")):
        if (project / entry_file).is_file():
            checks.append((f"import {module}", [venv_python, "-c", f"import {module}"]))
    if (venv_bin / "ruff").is_file():
        checks.append(("lint", [venv_python, "-m", "ruff", "check", "--output-format", "concise", "."]))
    if (venv_bin / "pytest").is_file():
        checks.append(("test", [str(venv_bin / "pytest"), "-q"]))
    return checks


def check_python_project(project: Path, interpreter: str) -> list:
    """Install into a fresh virtualenv, then run python_checks()."""
    print(f"  {project.name}: installing...", flush=True)
    venv_python = str(project / ".venv" / "bin" / "python")
    requirement_files = [name for name in ("requirements.txt", "requirements-dev.txt")
                         if (project / name).is_file()]
    install_target = ([argument for name in requirement_files for argument in ("-r", name)]
                      if requirement_files else ["-e", ".[dev]"])
    setup_steps = [
        ("venv", [interpreter, "-m", "venv", ".venv"]),
        ("pip install", [venv_python, "-m", "pip", "install", "--quiet",
                         "--disable-pip-version-check", *install_target]),
    ]
    for label, command in setup_steps:
        result = subprocess.run(command, cwd=project, capture_output=True, text=True)
        if result.returncode != 0:
            return [f"{project.name}: {label} failed\n    "
                    + "\n    ".join(_salient(result.stdout + result.stderr))]
    return run_checks(project, python_checks(project, venv_python))


def install_and_check(root: Path, only: Optional[list] = None,
                      python: Optional[str] = None) -> list:
    """Install each generated project and run its checks.

    Generation checks catch malformed files; they cannot catch a template that
    imports a package nobody declared. Only an install finds those, so this is
    the mode that verifies what a user actually receives.
    """
    projects = [project for project in sorted(root.iterdir())
                if not only or any(project.name.startswith(o) for o in only)]
    python_projects = [project for project in projects
                       if not (project / "package.json").is_file()
                       and any((project / name).is_file()
                               for name in ("requirements.txt", "pyproject.toml"))]
    interpreter = (python or target_python()) if python_projects else None
    if interpreter:
        print(f"  Python projects use {interpreter}", flush=True)
    problems = []
    for project in projects:
        if (project / "package.json").is_file():
            problems += check_node_project(project)
        elif project in python_projects:
            problems += check_python_project(project, interpreter)
    return problems


def diff_trees(golden: Path, current: Path) -> list:
    """Recursively compare two generated trees, reporting every difference."""
    differences = []

    def walk(comparison: filecmp.dircmp, prefix: str = ""):
        for name in comparison.left_only:
            differences.append(f"  removed: {prefix}{name}")
        for name in comparison.right_only:
            differences.append(f"  added:   {prefix}{name}")
        for name in comparison.diff_files:
            differences.append(f"  changed: {prefix}{name}")
        for name, sub in comparison.subdirs.items():
            walk(sub, f"{prefix}{name}/")

    walk(filecmp.dircmp(str(golden), str(current)))
    return differences


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--snapshot", action="store_true", help="Record output as golden baseline")
    parser.add_argument("--compare", action="store_true", help="Diff output against golden baseline")
    parser.add_argument("--scaffold", type=Path, default=DEFAULT_SCAFFOLD, help="Path to scaffold.py")
    parser.add_argument("--golden", type=Path, default=DEFAULT_GOLDEN, help="Golden baseline directory")
    parser.add_argument("--install", action="store_true",
                        help="Also install each JS and Python project and run its checks (slow)")
    parser.add_argument("--only", nargs="+", metavar="PREFIX",
                        help="With --install, limit to projects whose name starts with these prefixes")
    parser.add_argument("--python", metavar="PATH",
                        help="With --install, the interpreter for Python projects "
                             "(default: python<version> from the manifest's runtimes)")
    args = parser.parse_args()

    if not args.scaffold.exists():
        print(f"FAIL: scaffolder not found at {args.scaffold}")
        return 1

    with tempfile.TemporaryDirectory() as temporary:
        workspace = Path(temporary) / "generated"
        workspace.mkdir()
        print(f"Generating {len(MATRIX)} project configurations...")
        failures = generate_all(args.scaffold, workspace)
        if failures:
            print(f"\nFAIL: {len(failures)} generation failure(s):\n")
            print("\n".join(failures))
            return 1
        print("  all generated")

        problems = validate_configs(workspace)
        if problems:
            print(f"\nFAIL: {len(problems)} config problem(s):")
            print("\n".join(f"  {p}" for p in problems))
            return 1
        print("  all configs valid")

        if args.install:
            print("Deep verification (install + project checks)...")
            # Installs write node_modules, lockfiles and .venv; a copy keeps them
            # out of the tree that --compare and --snapshot read.
            install_root = Path(temporary) / "installed"
            shutil.copytree(workspace, install_root)
            deep = install_and_check(install_root, args.only, args.python)
            if deep:
                print(f"\nFAIL: {len(deep)} install/script problem(s):")
                print("\n".join(f"  {d}" for d in deep))
                return 1
            print("  all projects install and their scripts pass")

        if args.snapshot:
            if args.golden.exists():
                shutil.rmtree(args.golden)
            args.golden.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(workspace, args.golden)
            print(f"\nSnapshot written to {args.golden}")
            return 0

        if args.compare:
            if not args.golden.exists():
                print(f"\nFAIL: no baseline at {args.golden}. Run --snapshot first.")
                return 1
            differences = diff_trees(args.golden, workspace)
            if differences:
                print(f"\nFAIL: output differs from baseline ({len(differences)} difference(s)):")
                print("\n".join(differences))
                print("\nIf these changes are intended, re-run with --snapshot.")
                return 1
            print("  output identical to baseline")

    print("\nPASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

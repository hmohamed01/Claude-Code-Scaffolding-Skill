#!/usr/bin/env python3
"""Generate every project type and verify the output is valid and unchanged.

Run after any edit to scaffold.py or versions.json.

    python3 verify_scaffold.py             # generate all types, validate configs
    python3 verify_scaffold.py --snapshot  # record current output as golden baseline
    python3 verify_scaffold.py --compare   # diff current output against the baseline

--compare is the safety net for refactors: a change that should not alter generated
output must produce an empty diff. An unexplained diff means investigate, not re-snapshot.
"""

import argparse
import filecmp
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_SCAFFOLD = REPO_ROOT / "project-scaffolding" / "scripts" / "scaffold.py"
DEFAULT_GOLDEN = REPO_ROOT / "tests" / "golden"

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
    args = parser.parse_args()

    if not args.scaffold.exists():
        print(f"FAIL: scaffolder not found at {args.scaffold}")
        return 1

    with tempfile.TemporaryDirectory() as temporary:
        workspace = Path(temporary)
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

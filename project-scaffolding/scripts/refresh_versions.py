#!/usr/bin/env python3
"""Refresh assets/versions.json from the npm and PyPI registries.

Facts come from the registries, never from model recall. Dry-run by default:
review the report, then re-run with --apply to write the manifest.

Usage:
    python3 refresh_versions.py                 # report what would change
    python3 refresh_versions.py --apply         # write versions.json
    python3 refresh_versions.py --only react next tailwindcss
"""

import argparse
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, NamedTuple, Optional

MANIFEST_PATH = Path(__file__).resolve().parent.parent / "assets" / "versions.json"
USER_AGENT = "project-scaffolding-version-refresher"
TIMEOUT_SECONDS = 15

# A version must have been public this long before it is considered settled.
# Fresh releases get yanked, and .0 releases carry the most regressions.
SETTLING_DAYS = 14


class Candidate(NamedTuple):
    """What the registry currently offers for one package."""
    package: str
    ecosystem: str           # "npm" | "pypi"
    current_range: str       # e.g. "^19.2.0" or ">=0.115.0"
    latest_version: str      # e.g. "20.1.0"
    published_days_ago: int
    error: Optional[str] = None
    # Highest settled release still inside the series the manifest pins today.
    # For 1.0+ that is the current major; for 0.x it is the current minor,
    # since a 0.x minor is itself the breaking boundary.
    latest_in_series: str = ""


class Decision(NamedTuple):
    """What to do about a candidate."""
    action: str              # "bump" | "keep" | "review" | "hold"
    new_range: Optional[str] # replacement constraint when action == "bump"
    reason: str
    # For a held "review", the in-series update that is safe to take meanwhile,
    # so a deferred major does not also freeze the package's patches.
    safe_range: Optional[str] = None


# =============================================================================
# Registry fetching
# =============================================================================

def _fetch_json(url: str) -> Dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def _days_since(timestamp: str) -> int:
    cleaned = timestamp.replace("Z", "+00:00")
    published = datetime.fromisoformat(cleaned)
    if published.tzinfo is None:
        published = published.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - published).days


def fetch_npm(package: str, current_range: str) -> Candidate:
    try:
        data = _fetch_json(f"https://registry.npmjs.org/{urllib.parse.quote(package, safe='@')}")
        latest = data["dist-tags"]["latest"]
        published = _days_since(data["time"][latest])
        releases = [(v, _days_since(t)) for v, t in data["time"].items() if v in data["versions"]]
        return Candidate(package, "npm", current_range, latest, published,
                         latest_in_series=pick_in_series(releases, current_range))
    except (urllib.error.URLError, KeyError, ValueError) as error:
        return Candidate(package, "npm", current_range, "", -1, str(error))


def fetch_pypi(package: str, current_range: str) -> Candidate:
    try:
        data = _fetch_json(f"https://pypi.org/pypi/{package}/json")
        latest = data["info"]["version"]
        uploads = data["releases"].get(latest) or []
        published = _days_since(uploads[0]["upload_time_iso_8601"]) if uploads else 0
        releases = [(v, _days_since(files[0]["upload_time_iso_8601"]))
                    for v, files in data["releases"].items() if files]
        return Candidate(package, "pypi", current_range, latest, published,
                         latest_in_series=pick_in_series(releases, current_range))
    except (urllib.error.URLError, KeyError, ValueError, IndexError) as error:
        return Candidate(package, "pypi", current_range, "", -1, str(error))


# =============================================================================
# Version helpers
# =============================================================================

def parse_parts(version: str) -> list:
    """Numeric components of a version or constraint: '^19.2.0' -> [19, 2, 0]."""
    digits = re.sub(r"^[^\d]*", "", version)
    parts = []
    for chunk in digits.split(".")[:3]:
        match = re.match(r"\d+", chunk)
        parts.append(int(match.group()) if match else 0)
    while len(parts) < 3:
        parts.append(0)
    return parts


def is_major_bump(current_range: str, latest_version: str) -> bool:
    return parse_parts(latest_version)[0] > parse_parts(current_range)[0]


def is_prerelease(version: str) -> bool:
    """True for alpha/beta/rc builds, e.g. '8.0.0-rc.14' or '2.0.0b1'."""
    return bool(re.search(r"[-+]|(?<=\d)(a|b|rc|alpha|beta|dev)\d", version))


def pick_in_series(releases, current_range: str) -> str:
    """Highest settled, non-prerelease version still inside the pinned series.

    A held major should not also freeze a package's patches, so this finds the
    best update that stays within the boundary the manifest already accepted.
    For 1.0+ the series is the major; for 0.x it is the minor, because a 0.x
    minor is itself the breaking boundary.
    """
    current = parse_parts(current_range)
    # 0.0.x has no safe series: every patch is a potential breaking change, so
    # there is nothing to advance to without the same review a major needs.
    if current[0] == 0 and current[1] == 0:
        return ""
    in_series = []
    for version, days_ago in releases:
        if is_prerelease(version) or days_ago < SETTLING_DAYS:
            continue
        parts = parse_parts(version)
        if parts[0] != current[0]:
            continue
        if current[0] == 0 and parts[1] != current[1]:
            continue
        in_series.append((parts, version))
    if not in_series:
        return ""
    best_parts, best_version = max(in_series)
    return best_version if best_parts > current else ""


def rebuild_range(current_range: str, latest_version: str) -> str:
    """Keep the existing operator, swap in the new version: '^19.2.0' + '20.1.0' -> '^20.1.0'."""
    operator = re.match(r"^[\^~>=<!]*", current_range).group()
    return f"{operator}{latest_version}"


# =============================================================================
# Policy  <<< IMPLEMENT decide_bump BELOW >>>
# =============================================================================

def decide_bump(candidate: Candidate, holds: Dict[str, str]) -> Decision:
    """Decide what to do about one package's available update.

    Available inputs:
        candidate.package             package name
        candidate.current_range       what the manifest pins today, e.g. "^19.2.0"
        candidate.latest_version      what the registry offers, e.g. "20.1.0"
        candidate.published_days_ago  how long that version has been public
        holds                         {package: reason} the refresher must never bump

    Helpers available:
        is_major_bump(current_range, latest_version) -> bool
        rebuild_range(current_range, latest_version) -> str
        SETTLING_DAYS                                -> int

    Return Decision(action, new_range, reason) where action is one of:
        "bump"   - write new_range into the manifest automatically
        "keep"   - leave the manifest alone
        "review" - surface it to a human; a major bump may invalidate the
                   template source in scaffold.py, not just the version number
        "hold"   - leave the manifest alone, but report it so the hold is revisited
    """
    if candidate.package in holds:
        return Decision("hold", None, holds[candidate.package])

    new_range = rebuild_range(candidate.current_range, candidate.latest_version)
    if new_range == candidate.current_range:
        return Decision("keep", None, "already current")

    # A registry's "latest" tag can point at a prerelease. Never adopt one automatically.
    if is_prerelease(candidate.latest_version):
        return Decision("keep", None, f"{candidate.latest_version} is a prerelease")

    current = parse_parts(candidate.current_range)
    latest = parse_parts(candidate.latest_version)

    safe = (rebuild_range(candidate.current_range, candidate.latest_in_series)
            if candidate.latest_in_series else None)

    if is_major_bump(candidate.current_range, candidate.latest_version):
        return Decision("review", new_range, f"major {current[0]} -> {latest[0]}", safe)

    # Pre-1.0 packages break below the leading zero, so those bumps get the same
    # scrutiny as a major. is_major_bump() compares only the leading component.
    if current[0] == 0:
        if latest[1] > current[1]:
            return Decision(
                "review", new_range,
                f"0.x minor 0.{current[1]} -> 0.{latest[1]}, breaking for pre-1.0", safe,
            )
        # 0.0.x: every increment is potentially breaking under semver.
        if current[1] == 0 and latest[2] > current[2]:
            return Decision(
                "review", new_range,
                f"0.0.x patch 0.0.{current[2]} -> 0.0.{latest[2]}, unstable pre-release series", safe,
            )

    if candidate.published_days_ago < SETTLING_DAYS:
        return Decision("keep", None, f"published {candidate.published_days_ago}d ago, not settled")

    return Decision("bump", new_range, f"within major {current[0]}")


# =============================================================================
# Reporting and entry point
# =============================================================================

def build_report(decisions):
    lines, counts = [], {"bump": 0, "keep": 0, "review": 0, "hold": 0, "error": 0}
    for candidate, decision in decisions:
        if candidate.error:
            counts["error"] += 1
            lines.append(f"  ??  {candidate.package:<34} unreachable: {candidate.error[:40]}")
            continue
        counts[decision.action] += 1
        if decision.action == "bump":
            lines.append(
                f"  ->  {candidate.package:<34} {candidate.current_range:<14} => {decision.new_range}"
            )
        elif decision.action == "review":
            alternative = f"   [safe now: {decision.safe_range}]" if decision.safe_range else ""
            lines.append(
                f"  !!  {candidate.package:<34} {candidate.current_range:<14} => "
                f"{candidate.latest_version}  ({decision.reason}){alternative}"
            )
        elif decision.action == "hold":
            lines.append(
                f"  ==  {candidate.package:<34} {candidate.current_range:<14} "
                f"latest {candidate.latest_version}  (held: {decision.reason})"
            )
    return lines, counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="Write changes to versions.json")
    parser.add_argument("--only", nargs="+", metavar="PKG", help="Check just these packages")
    parser.add_argument("--include-review", action="store_true",
                        help="Also apply entries marked 'review' (use after checking templates)")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    holds = manifest.get("hold", {})

    targets = []
    for ecosystem, fetcher in (("npm", fetch_npm), ("pypi", fetch_pypi)):
        for package, current_range in manifest[ecosystem].items():
            if args.only and package not in args.only:
                continue
            targets.append((fetcher, package, current_range))

    print(f"Querying {len(targets)} packages...")
    with ThreadPoolExecutor(max_workers=12) as pool:
        candidates = list(pool.map(lambda t: t[0](t[1], t[2]), targets))

    decisions = [(c, decide_bump(c, holds)) if not c.error else (c, Decision("keep", None, "error"))
                 for c in candidates]

    lines, counts = build_report(decisions)
    print("\n".join(lines) if lines else "  (no changes)")
    print(f"\nbump={counts['bump']}  review={counts['review']}  hold={counts['hold']}  "
          f"keep={counts['keep']}  unreachable={counts['error']}")

    if not args.apply:
        print("\nDry run. Re-run with --apply to write versions.json.")
        return 0

    applied = held_advanced = 0
    for candidate, decision in decisions:
        if decision.action == "bump" and decision.new_range:
            manifest[candidate.ecosystem][candidate.package] = decision.new_range
            applied += 1
        elif decision.action == "review":
            if args.include_review and decision.new_range:
                manifest[candidate.ecosystem][candidate.package] = decision.new_range
                applied += 1
            elif decision.safe_range:
                # The major stays held, but the package still gets its in-series fixes.
                manifest[candidate.ecosystem][candidate.package] = decision.safe_range
                held_advanced += 1

    manifest["last_checked"] = date.today().isoformat()
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote {MANIFEST_PATH.name}: {applied} version(s) updated"
          + (f", {held_advanced} held package(s) advanced within their series." if held_advanced
             else "."))
    if counts["review"] and not args.include_review:
        print(f"{counts['review']} entr(ies) need human review - see the !! lines above.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

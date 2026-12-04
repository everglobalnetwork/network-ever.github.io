#!/usr/bin/env python3
"""
build_members.py

Reads data/members.csv and writes data/members.json.

The JSON is a flat object mapping a normalised author name (lowercase,
no academic titles) to { "url": "...", "slug": "..." }.

papers.js looks up authors from papers.json (which uses names taken
verbatim from RePec .rdf files — no titles) against this map.

For each member, TWO keys are generated:
  1. Full clean name  (e.g. "simona lorena comi")
  2. First + last only (e.g. "simona comi")  — handles cases where the
     .rdf file omits a middle name that is present in members.csv.

Usage:
    python3 scripts/build_members.py [--csv data/members.csv] [--out data/members.json]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

# Titles to strip from the beginning of first_name.
# Order matters: longer / more-specific patterns must come first.
TITLE_RE = re.compile(
    r"^(?:"
    r"Prof\.\s*Dr\.\s*Dr\.\s*h\.c\.\s*|"   # Prof. Dr. Dr. h.c.
    r"Prof\.\s*Dr\.\s*|"                     # Prof. Dr.
    r"Prof\.\s*|"                            # Prof.
    r"Dr\.\s*"                               # Dr.
    r")+",
    re.IGNORECASE,
)


def strip_titles(name: str) -> str:
    """Remove leading academic titles from a name string."""
    return TITLE_RE.sub("", name).strip()


def normalise(name: str) -> str:
    """Lowercase + collapse whitespace — mirrors normalizeName() in papers.js."""
    return " ".join(name.lower().split())


def name_to_slug(full_name: str) -> str:
    """Generate the same slug as members.js does."""
    return re.sub(r"(^-|-$)+", "", re.sub(r"[^a-z0-9]+", "-", full_name.lower()))


def first_and_last(first_clean: str, last_clean: str) -> str:
    """Return 'FirstToken LastName', stripping any middle names/initials.

    e.g. "Simona Lorena" + "Comi" -> "Simona Comi"
         "Stefan C."    + "Wolter" -> "Stefan Wolter"
    """
    first_token = first_clean.split()[0] if first_clean.split() else first_clean
    return f"{first_token} {last_clean}"


def build(csv_path: Path) -> dict:
    result: dict = {}

    with csv_path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            first = (row.get("first_name") or "").strip()
            last  = (row.get("last_name")  or "").strip()
            url   = (row.get("website")    or "").strip()

            if not first or not last:
                continue

            # Full name as stored in CSV (with titles) — used for slug
            full_with_titles = f"{first} {last}"

            # Clean first name (titles stripped)
            first_clean = strip_titles(first)
            # Strip anything after a comma in last_name
            # (e.g. "Virtanen, Chief Research Scientist" → "Virtanen")
            last_clean  = last.split(",")[0].strip()
            full_clean  = f"{first_clean} {last_clean}"

            slug = name_to_slug(full_with_titles)
            profile_url = f"profile.html?id={slug}"

            entry = {
                "url":     profile_url,
                "slug":    slug,
                "website": url,
            }

            # Key 1: full clean name (e.g. "simona lorena comi")
            key_full = normalise(full_clean)
            result[key_full] = entry

            # Key 2: first token + last name only (e.g. "simona comi")
            # Skipped when it would be identical to key_full (no middle name).
            key_short = normalise(first_and_last(first_clean, last_clean))
            if key_short != key_full:
                # Only add if not already claimed by another member
                # (a genuine "Simona Comi" in the CSV would have key_full == key_short
                # and win on a later row, which is the correct behaviour).
                if key_short not in result:
                    result[key_short] = entry

    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=Path("data/members.csv"))
    parser.add_argument("--out", type=Path, default=Path("data/members.json"))
    args = parser.parse_args()

    if not args.csv.is_file():
        print(f"error: {args.csv} not found", file=sys.stderr)
        sys.exit(1)

    data = build(args.csv)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(data)} member(s) to {args.out}")


if __name__ == "__main__":
    main()

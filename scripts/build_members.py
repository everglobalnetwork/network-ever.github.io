#!/usr/bin/env python3
"""
build_members.py

Reads data/members.csv and writes data/members.json.

The JSON is a flat object mapping a normalised author name (lowercase,
no academic titles) to { "url": "...", "slug": "..." }.

papers.js looks up authors from papers.json (which uses names taken
verbatim from RePec .rdf files — no titles) against this map.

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


def build(csv_path: Path) -> dict:
    result: dict = {}

    with csv_path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            section = (row.get("section") or "").strip().lower()
            # Only index actual members (skip board duplicates to avoid
            # overwriting with slightly different data, but DO include
            # board / administration entries that have no "member" duplicate).
            # Strategy: index every row; later rows for the same normalised
            # name overwrite earlier ones (member rows come after board rows
            # in the CSV, so member data wins).
            first = (row.get("first_name") or "").strip()
            last  = (row.get("last_name")  or "").strip()
            url   = (row.get("website")    or "").strip()

            if not first or not last:
                continue

            # Full name as stored in CSV (with titles)
            full_with_titles = f"{first} {last}"

            # Clean first name (titles stripped)
            first_clean = strip_titles(first)
            # Strip anything after a comma in last_name (e.g. "Virtanen, Chief Research Scientist")
            last_clean  = last.split(",")[0].strip()
            full_clean  = f"{first_clean} {last_clean}"

            slug = name_to_slug(full_with_titles)
            profile_url = f"profile.html?id={slug}"

            entry = {
                "url":  profile_url,
                "slug": slug,
                # keep the external website too, handy for future use
                "website": url,
            }

            key = normalise(full_clean)
            result[key] = entry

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

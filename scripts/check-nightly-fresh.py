#!/usr/bin/env python3
"""Fail when the published Caboodle nightly formula is older than a bound.

A nightly whose build is cancelled (for example, a runner that never starts)
publishes nothing, and a cancelled run does not alert. This check reads the UTC
build time recorded in the committed formula's version, so repeated misses turn
into a failed run instead of silence.
"""
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re

VERSION = re.compile(r'^\s*version\s+"\d+\.\d+\.\d+-nightly\.(\d{14})\.[0-9a-f]{12}"\s*$', re.M)


def built_at(formula_text):
    found = VERSION.findall(formula_text)
    if len(found) != 1:
        raise ValueError("formula must record exactly one nightly version with its UTC build time")
    return datetime.strptime(found[0], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)


def check(formula_text, now, max_age):
    built = built_at(formula_text)
    if built > now + timedelta(minutes=5):
        raise ValueError(f"nightly build time {built:%Y-%m-%dT%H:%M:%SZ} is in the future")
    age = now - built
    return age <= max_age, built, age


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("formula", nargs="?", default="Formula/caboodle-nightly.rb")
    parser.add_argument("--max-age-hours", type=float, default=48)
    args = parser.parse_args()
    try:
        fresh, built, age = check(Path(args.formula).read_text(), datetime.now(timezone.utc),
                                  timedelta(hours=args.max_age_hours))
    except (OSError, ValueError) as error:
        print(f"::error title=Caboodle nightly freshness UNKNOWN::{error}")
        return 1
    hours = age.total_seconds() / 3600
    summary = f"latest verified nightly built {built:%Y-%m-%dT%H:%M:%SZ} ({hours:.1f}h ago)"
    if not fresh:
        print(f"::error title=Caboodle nightly is stale::{summary}; bound is {args.max_age_hours:g}h. "
              "Inspect the build jobs of recent runs: cancelled or skipped builds publish nothing.")
        return 1
    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

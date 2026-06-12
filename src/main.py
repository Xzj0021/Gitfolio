"""Gitfolio CLI — generate a beautiful portfolio from any GitHub profile.

Usage:
    python -m src.main Xzj0021
    python -m src.main Xzj0021 --output portfolio.html
    python -m src.main Xzj0021 --output docs/index.html  # GitHub Pages ready
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .fetcher import gather
from .generator import save_portfolio

logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Gitfolio — GitHub profile to beautiful portfolio website",
    )
    parser.add_argument("username", nargs="?", help="GitHub username (defaults to Xzj0021)")
    parser.add_argument("--output", "-o", default="portfolio.html", help="Output HTML path")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    username = args.username or "Xzj0021"

    print(f"\n  Gitfolio — Generating portfolio for {username}...\n")

    data = gather(username)
    if data is None:
        print(f"  Error: Could not fetch data for '{username}'", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output)
    saved = save_portfolio(data, output_path)

    print(f"  Profile: {data.profile.name or data.profile.login}")
    print(f"  Repos:   {len(data.repos)}")
    print(f"  Stars:   {data.total_stars}")
    print(f"  Langs:   {len(data.languages)}")
    print(f"  Output:  {saved.resolve()}")
    print(f"\n  Open {saved.name} in your browser to view!")


if __name__ == "__main__":
    main()

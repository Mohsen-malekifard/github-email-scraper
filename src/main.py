#!/usr/bin/env python3
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Iterable


API_ROOT = "https://api.github.com"
USER_AGENT = "github-email-scraper"


def api_get(path: str, token: str) -> tuple[dict | list, dict]:
    request = urllib.request.Request(
        f"{API_ROOT}{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8")), dict(response.headers)
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API returned HTTP {error.code}: {body}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Could not reach GitHub API: {error.reason}") from error


def is_public_email(email: str | None, allow_noreply: bool) -> bool:
    if not email:
        return False
    email = email.strip()
    if "@" not in email or " " in email:
        return False
    if not allow_noreply and email.lower().endswith("@users.noreply.github.com"):
        return False
    return True


def search_user_logins(
    token: str,
    target: int,
    query: str,
    delay: float,
) -> Iterable[str]:
    page = 1
    yielded = 0
    while yielded < target:
        params = urllib.parse.urlencode(
            {"q": query, "per_page": 100, "page": page, "sort": "followers", "order": "desc"}
        )
        payload, _ = api_get(f"/search/users?{params}", token)
        items = payload.get("items", []) if isinstance(payload, dict) else []
        if not items:
            return
        for item in items:
            yield item["login"]
            yielded += 1
            if yielded >= target:
                return
        page += 1
        time.sleep(delay)


def collect_emails(
    token: str,
    target: int,
    min_followers: int,
    query: str | None,
    allow_noreply: bool,
    delay: float,
) -> list[str]:
    effective_query = query or f"followers:>={min_followers}"
    emails: set[str] = set()

    for login in search_user_logins(token, max(target * 3, 100), effective_query, delay):
        profile, _ = api_get(f"/users/{urllib.parse.quote(login, safe='')}", token)
        if not isinstance(profile, dict):
            continue
        if int(profile.get("followers") or 0) < min_followers:
            continue
        email = profile.get("email")
        if is_public_email(email, allow_noreply):
            emails.add(email.strip())
            if len(emails) >= target:
                break
        time.sleep(delay)

    return sorted(emails)


def write_emails(path: Path, emails: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    unique_sorted = sorted(set(emails))
    path.write_text("".join(f"{email}\n" for email in unique_sorted), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect public profile emails from GitHub accounts."
    )
    parser.add_argument("--target", type=int, default=1000, help="Unique emails to collect")
    parser.add_argument("--min-followers", type=int, default=100)
    parser.add_argument("--query", help="Custom GitHub user search query")
    parser.add_argument("--output", type=Path, default=Path("emails.txt"))
    parser.add_argument(
        "--allow-noreply",
        action="store_true",
        help="Include users.noreply.github.com addresses",
    )
    parser.add_argument("--delay", type=float, default=0.25, help="Delay between API calls")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.target < 1:
        print("Error: --target must be at least 1", file=sys.stderr)
        return 2
    if args.min_followers < 0:
        print("Error: --min-followers cannot be negative", file=sys.stderr)
        return 2
    if args.delay < 0:
        print("Error: --delay cannot be negative", file=sys.stderr)
        return 2

    token = os.getenv("GITHUB_TOKEN")
    if not token:
        print("Error: set GITHUB_TOKEN before running", file=sys.stderr)
        return 2

    try:
        emails = collect_emails(
            token,
            args.target,
            args.min_followers,
            args.query,
            args.allow_noreply,
            args.delay,
        )
        write_emails(args.output, emails)
    except RuntimeError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Collected {len(emails)} public emails; wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

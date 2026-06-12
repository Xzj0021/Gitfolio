"""GitHub API data fetcher for user profiles and repositories.

Uses the GitHub REST API. Authentication is optional but recommended
(60 req/hr unauthenticated vs 5000 req/hr with token).
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

import requests
import certifi

logger = logging.getLogger(__name__)

# Use certifi's CA bundle for reliable SSL across platforms
_VERIFY = certifi.where()

BASE_URL = "https://api.github.com"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "Gitfolio/1.0",
}

_token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
if _token:
    HEADERS["Authorization"] = f"token {_token}"
    logger.info("GitHub token detected — rate limit: 5000 req/hr")
else:
    logger.warning("No GitHub token — rate limit: 60 req/hr")


@dataclass
class UserProfile:
    login: str
    name: str = ""
    bio: str = ""
    avatar_url: str = ""
    html_url: str = ""
    blog: str = ""
    location: str = ""
    company: str = ""
    twitter_username: str = ""
    public_repos: int = 0
    public_gists: int = 0
    followers: int = 0
    following: int = 0
    created_at: str = ""
    updated_at: str = ""


@dataclass
class RepoData:
    name: str
    full_name: str
    description: str = ""
    html_url: str = ""
    homepage: str = ""
    language: str = ""
    stargazers_count: int = 0
    forks_count: int = 0
    watchers_count: int = 0
    open_issues_count: int = 0
    topics: list[str] = field(default_factory=list)
    license_name: str = ""
    is_fork: bool = False
    is_template: bool = False
    is_archived: bool = False
    created_at: str = ""
    updated_at: str = ""
    pushed_at: str = ""
    size_kb: int = 0


@dataclass
class GitHubData:
    profile: UserProfile
    repos: list[RepoData]
    languages: dict[str, int]  # language -> total bytes
    topics: dict[str, int]  # topic -> count
    total_stars: int
    total_forks: int
    fetched_at: str


def _api_get(path: str, params: dict | None = None) -> dict | list | None:
    """Make a GET request to the GitHub API with rate-limit handling."""
    url = f"{BASE_URL}{path}"
    for attempt in range(3):
        try:
            resp = requests.get(url, headers=HEADERS, params=params, timeout=30, verify=_VERIFY)
            if resp.status_code == 403 and "rate limit" in resp.text.lower():
                reset_time = int(resp.headers.get("X-RateLimit-Reset", time.time() + 60))
                wait = max(reset_time - int(time.time()), 1)
                logger.warning("Rate limited — waiting %ds", wait)
                time.sleep(wait)
                continue
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            logger.warning("API request failed (attempt %d): %s", attempt + 1, e)
            time.sleep(1)
    return None


def fetch_user(username: str) -> Optional[UserProfile]:
    """Fetch a GitHub user's profile."""
    data = _api_get(f"/users/{username}")
    if not data:
        return None
    return UserProfile(
        login=data.get("login", username),
        name=data.get("name", "") or "",
        bio=data.get("bio", "") or "",
        avatar_url=data.get("avatar_url", ""),
        html_url=data.get("html_url", ""),
        blog=data.get("blog", "") or "",
        location=data.get("location", "") or "",
        company=data.get("company", "") or "",
        twitter_username=data.get("twitter_username", "") or "",
        public_repos=data.get("public_repos", 0),
        public_gists=data.get("public_gists", 0),
        followers=data.get("followers", 0),
        following=data.get("following", 0),
        created_at=data.get("created_at", ""),
        updated_at=data.get("updated_at", ""),
    )


def fetch_repos(username: str, max_repos: int = 100) -> list[RepoData]:
    """Fetch all non-fork repositories for a user, sorted by stars."""
    repos: list[RepoData] = []
    page = 1
    while len(repos) < max_repos:
        data = _api_get(
            f"/users/{username}/repos",
            params={"per_page": 100, "page": page, "sort": "updated", "type": "owner"},
        )
        if not data or not isinstance(data, list) or len(data) == 0:
            break
        for r in data:
            repo = RepoData(
                name=r.get("name", ""),
                full_name=r.get("full_name", ""),
                description=r.get("description", "") or "",
                html_url=r.get("html_url", ""),
                homepage=r.get("homepage", "") or "",
                language=r.get("language", "") or "",
                stargazers_count=r.get("stargazers_count", 0),
                forks_count=r.get("forks_count", 0),
                watchers_count=r.get("watchers_count", 0),
                open_issues_count=r.get("open_issues_count", 0),
                topics=r.get("topics", []) or [],
                license_name=(r.get("license") or {}).get("spdx_id", "") if r.get("license") else "",
                is_fork=r.get("fork", False),
                is_template=r.get("is_template", False),
                is_archived=r.get("archived", False),
                created_at=r.get("created_at", ""),
                updated_at=r.get("updated_at", ""),
                pushed_at=r.get("pushed_at", ""),
                size_kb=r.get("size", 0),
            )
            repos.append(repo)
        page += 1
        if len(data) < 100:
            break
    return repos[:max_repos]


def fetch_languages(username: str, repos: list[RepoData]) -> dict[str, int]:
    """Fetch language breakdown across all repos."""
    lang_bytes: dict[str, int] = {}
    for repo in repos[:30]:  # limit to top 30 to avoid rate limits
        data = _api_get(f"/repos/{repo.full_name}/languages")
        if isinstance(data, dict):
            for lang, byte_count in data.items():
                lang_bytes[lang] = lang_bytes.get(lang, 0) + byte_count
        time.sleep(0.05)  # be gentle with the API
    return lang_bytes


def gather(username: str) -> Optional[GitHubData]:
    """Fetch complete GitHub profile + repos + language data."""
    logger.info("Fetching profile for %s...", username)
    profile = fetch_user(username)
    if not profile:
        logger.error("User '%s' not found", username)
        return None

    logger.info("Fetching repositories...")
    repos = fetch_repos(username)

    # Filter out forks for display
    owned_repos = [r for r in repos if not r.is_fork]

    logger.info("Fetching language data...")
    languages = fetch_languages(username, owned_repos)

    # Aggregate topics
    topics: dict[str, int] = {}
    for r in owned_repos:
        for t in r.topics:
            topics[t] = topics.get(t, 0) + 1

    total_stars = sum(r.stargazers_count for r in owned_repos)
    total_forks = sum(r.forks_count for r in owned_repos)

    logger.info(
        "Done: %d repos, %d languages, %d stars",
        len(owned_repos), len(languages), total_stars,
    )

    return GitHubData(
        profile=profile,
        repos=sorted(owned_repos, key=lambda r: -r.stargazers_count),
        languages=languages,
        topics=topics,
        total_stars=total_stars,
        total_forks=total_forks,
        fetched_at=datetime.now(timezone.utc).isoformat(),
    )

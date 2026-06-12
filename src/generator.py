"""HTML portfolio generator — produces a single self-contained HTML page."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from .fetcher import GitHubData, RepoData

CSS = """\
:root {
  --bg: #0d1117; --card: #161b22; --border: #30363d;
  --text: #c9d1d9; --muted: #8b949e; --accent: #58a6ff;
  --green: #3fb950; --orange: #d2991d; --red: #f85149;
  --purple: #a371f7; --font: -apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;
}
[data-theme="light"] {
  --bg: #ffffff; --card: #f6f8fa; --border: #d0d7de;
  --text: #24292f; --muted: #57606a; --accent: #0969da;
  --green: #1a7f37; --orange: #9a6700; --red: #cf222e; --purple: #8250df;
}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font-family:var(--font);line-height:1.6;transition:background .3s,color .3s}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.container{max-width:960px;margin:0 auto;padding:0 24px}
/* Header */
.header{text-align:center;padding:80px 0 48px}
.avatar{width:120px;height:120px;border-radius:50%;border:3px solid var(--border);margin-bottom:20px}
.name{font-size:2rem;font-weight:700;margin-bottom:8px}
.bio{color:var(--muted);font-size:1.1rem;max-width:500px;margin:0 auto 20px}
.meta{display:flex;gap:24px;justify-content:center;flex-wrap:wrap;color:var(--muted);font-size:.9rem}
.meta span{display:flex;align-items:center;gap:4px}
.meta .val{color:var(--text);font-weight:600}
/* Stats row */
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:16px;margin:0 0 48px}
.stat-card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:20px;text-align:center;transition:transform .2s}
.stat-card:hover{transform:translateY(-2px)}
.stat-num{font-size:1.8rem;font-weight:700;color:var(--accent)}
.stat-label{color:var(--muted);font-size:.85rem;margin-top:4px}
/* Section title */
.section-title{font-size:1.3rem;font-weight:600;margin:48px 0 20px;padding-bottom:8px;border-bottom:2px solid var(--border);display:flex;align-items:center;gap:8px}
/* Languages */
.lang-bars{display:flex;flex-direction:column;gap:12px;margin-bottom:48px}
.lang-bar{display:flex;align-items:center;gap:12px}
.lang-name{width:100px;text-align:right;font-size:.9rem;color:var(--muted);flex-shrink:0}
.lang-fill{flex:1;height:12px;background:var(--border);border-radius:6px;overflow:hidden}
.lang-fill-inner{height:100%;border-radius:6px;transition:width .6s ease}
.lang-pct{width:60px;font-size:.85rem;color:var(--muted);text-align:right}
/* Repo cards */
.repos{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px;margin-bottom:48px}
.repo-card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:20px;display:flex;flex-direction:column;justify-content:space-between;transition:transform .2s,box-shadow .2s}
.repo-card:hover{transform:translateY(-2px);box-shadow:0 8px 24px rgba(0,0,0,.3)}
.repo-name{font-weight:600;font-size:1rem;margin-bottom:6px}
.repo-desc{color:var(--muted);font-size:.85rem;margin-bottom:12px;flex:1;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.repo-meta{display:flex;gap:16px;font-size:.8rem;color:var(--muted);align-items:center;flex-wrap:wrap}
.repo-lang-dot{width:10px;height:10px;border-radius:50%;display:inline-block;margin-right:4px}
/* Topic tags */
.topics{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:48px}
.topic-tag{background:var(--card);border:1px solid var(--border);border-radius:20px;padding:4px 14px;font-size:.8rem;color:var(--accent);transition:background .2s;cursor:default}
.topic-tag:hover{background:var(--border)}
.topic-tag .count{color:var(--muted);font-size:.7rem;margin-left:4px}
/* Footer */
.footer{text-align:center;padding:48px 0;color:var(--muted);font-size:.85rem;border-top:1px solid var(--border)}
.footer a{color:var(--accent)}
/* Theme toggle */
.theme-toggle{position:fixed;top:20px;right:20px;width:40px;height:40px;border-radius:50%;background:var(--card);border:1px solid var(--border);cursor:pointer;font-size:1.2rem;display:flex;align-items:center;justify-content:center;z-index:10;transition:background .2s}
.theme-toggle:hover{background:var(--border)}
@media(max-width:600px){
  .header{padding:48px 0 32px}
  .name{font-size:1.5rem}
  .lang-name{width:70px;font-size:.8rem}
  .repos{grid-template-columns:1fr}
}
"""

LANG_COLORS: dict[str, str] = {
    "Python": "#3572A5", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
    "Go": "#00ADD8", "Rust": "#dea584", "Java": "#b07219",
    "Kotlin": "#A97BFF", "Swift": "#F05138", "C": "#555555",
    "C++": "#f34b7d", "C#": "#178600", "Ruby": "#701516",
    "PHP": "#4F5D95", "HTML": "#e34c26", "CSS": "#563d7c",
    "Shell": "#89e051", "Dart": "#00B4AB", "Lua": "#000080",
    "R": "#198CE7", "Scala": "#c22d40", "Haskell": "#5e5086",
    "Vue": "#41b883", "Svelte": "#ff3e00", "Jupyter Notebook": "#DA5B0B",
    "Makefile": "#427819", "Dockerfile": "#384d54",
}


def _lang_color(lang: str) -> str:
    return LANG_COLORS.get(lang, "#8b949e")


def _escape_html(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _format_num(n: int) -> str:
    if n >= 1000:
        return f"{n/1000:.1f}k"
    return str(n)


def _generate_hero(profile) -> str:
    join_date = profile.created_at[:10] if profile.created_at else ""
    return f"""\
<div class="header">
  <img class="avatar" src="{_escape_html(profile.avatar_url)}" alt="{_escape_html(profile.login)}" loading="lazy">
  <h1 class="name">{_escape_html(profile.name or profile.login)}</h1>
  {f'<p class="bio">{_escape_html(profile.bio)}</p>' if profile.bio else ''}
  <div class="meta">
    <span>\U0001f4c5 Joined <span class="val">{join_date}</span></span>
    <span>{profile.location}</span>
    {f'<span>\U0001f3e2 {_escape_html(profile.company)}</span>' if profile.company else ''}
    {f'<a href="{_escape_html(profile.blog)}">\U0001f310 {_escape_html(profile.blog)}</a>' if profile.blog else ''}
    {f'<a href="https://twitter.com/{_escape_html(profile.twitter_username)}">@twitter</a>' if profile.twitter_username else ''}
  </div>
</div>"""


def _generate_stats(data: GitHubData) -> str:
    icons = ["\U0001f4e6", "\U0001f31f", "\U0001f500", "\U0001f465", "\U0001f4dd"]
    labels = ["Repositories", "Stars", "Forks", "Followers", "Languages"]
    values = [
        len(data.repos), data.total_stars, data.total_forks,
        data.profile.followers, len(data.languages),
    ]
    cards = []
    for icon, label, val in zip(icons, labels, values):
        cards.append(
            f'<div class="stat-card"><div class="stat-num">{_format_num(val)}</div>'
            f'<div class="stat-label">{icon} {label}</div></div>'
        )
    return '<div class="stats">' + "".join(cards) + "</div>"


def _generate_languages(languages: dict[str, int]) -> str:
    if not languages:
        return ""
    total = sum(languages.values())
    sorted_langs = sorted(languages.items(), key=lambda x: -x[1])[:10]
    bars = []
    for lang, byte_count in sorted_langs:
        pct = round(byte_count / total * 100, 1)
        color = _lang_color(lang)
        bars.append(
            f'<div class="lang-bar">'
            f'<span class="lang-name">{_escape_html(lang)}</span>'
            f'<div class="lang-fill"><div class="lang-fill-inner" style="width:{pct}%;background:{color}"></div></div>'
            f'<span class="lang-pct">{pct}%</span></div>'
        )
    return ('<div class="section-title">\U0001f4ca Languages</div>'
            '<div class="lang-bars">' + "".join(bars) + "</div>")


def _generate_repos(repos: list[RepoData]) -> str:
    if not repos:
        return ""
    cards = []
    for r in repos[:12]:
        desc = _escape_html(r.description) if r.description else "No description"
        lang_html = ""
        if r.language:
            color = _lang_color(r.language)
            lang_html = (
                f'<span><span class="repo-lang-dot" style="background:{color}"></span>'
                f'{_escape_html(r.language)}</span>'
            )
        stars_html = f"<span>\U0001f31f {_format_num(r.stargazers_count)}</span>" if r.stargazers_count else ""
        forks_html = f"<span>\U0001f500 {_format_num(r.forks_count)}</span>" if r.forks_count else ""
        license_html = f"<span>\U0001f4dc {_escape_html(r.license_name)}</span>" if r.license_name else ""
        cards.append(
            f'<a href="{_escape_html(r.html_url)}" class="repo-card" target="_blank" rel="noopener">'
            f'<div><div class="repo-name">{_escape_html(r.full_name)}</div>'
            f'<div class="repo-desc">{desc}</div></div>'
            f'<div class="repo-meta">{lang_html}{stars_html}{forks_html}{license_html}</div></a>'
        )
    return ('<div class="section-title">\U0001f4a0 Top Repositories</div>'
            '<div class="repos">' + "".join(cards) + "</div>")


def _generate_topics(topics: dict[str, int]) -> str:
    if not topics:
        return ""
    sorted_topics = sorted(topics.items(), key=lambda x: -x[1])[:20]
    tags = []
    for topic, count in sorted_topics:
        tags.append(
            f'<span class="topic-tag">{_escape_html(topic)}'
            f'<span class="count">×{count}</span></span>'
        )
    return ('<div class="section-title">\U0001f3f7️ Topics</div>'
            '<div class="topics">' + "".join(tags) + "</div>")


def generate_html(data: GitHubData) -> str:
    """Generate a complete HTML portfolio page."""
    profile = data.profile
    hero = _generate_hero(profile)
    stats = _generate_stats(data)
    languages = _generate_languages(data.languages)
    repos = _generate_repos(data.repos)
    topics = _generate_topics(data.topics)

    return f"""\
<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<meta name="description" content="{_escape_html(profile.name or profile.login)} - GitHub Portfolio">
<meta name="generator" content="Gitfolio">
<title>{_escape_html(profile.name or profile.login)} — Gitfolio</title>
<style>{CSS}</style>
</head>
<body>
<button class="theme-toggle" onclick="toggleTheme()" aria-label="Toggle theme" title="Toggle theme">\U0001f31e</button>
<div class="container">
{hero}
{stats}
{languages}
{repos}
{topics}
<div class="footer">
  <p>Generated by <a href="https://github.com/Xzj0021/Gitfolio">Gitfolio</a> &mdash; {data.fetched_at[:10]}</p>
</div>
</div>
<script>
function toggleTheme() {{
  var el = document.documentElement;
  var current = el.getAttribute('data-theme');
  var next = current === 'dark' ? 'light' : 'dark';
  el.setAttribute('data-theme', next);
  document.querySelector('.theme-toggle').textContent = next === 'dark' ? '☀️' : '\U0001f31e';
  localStorage.setItem('gitfolio-theme', next);
}}
(function() {{
  var saved = localStorage.getItem('gitfolio-theme');
  if (saved) document.documentElement.setAttribute('data-theme', saved);
  document.querySelector('.theme-toggle').textContent =
    document.documentElement.getAttribute('data-theme') === 'dark' ? '☀️' : '\U0001f31e';
}})();
</script>
</body>
</html>"""


def save_portfolio(data: GitHubData, output_path: Path) -> Path:
    """Generate HTML and save to file."""
    html = generate_html(data)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return output_path

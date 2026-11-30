"""Collect and report on open GitHub pull requests."""

import argparse
import json
import subprocess
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass(frozen=True)
class PR:
    repo: str
    number: int
    title: str
    url: str
    is_draft: bool
    author: str
    updated_at: datetime

    @classmethod
    def from_search(cls, item):
        return cls(
            repo=item["repository"]["nameWithOwner"],
            number=item["number"],
            title=item["title"],
            url=item["url"],
            is_draft=item["isDraft"],
            author=item["author"]["login"],
            updated_at=datetime.fromisoformat(
                item["updatedAt"].replace("Z", "+00:00")
            ),
        )


FIELDS = "number,title,url,isDraft,updatedAt,repository,author"
ROLES = ("--author", "--assignee", "--review-requested")


def parse_prs(raw):
    return [PR.from_search(item) for item in json.loads(raw or "[]")]


def collect_prs(runner, limit=100):
    prs, _ = _collect_with_limit_status(runner, limit)
    return prs


def _collect_with_limit_status(runner, limit):
    found = {}
    truncated = False
    for role in ROLES:
        args = [
            "search", "prs", role, "@me", "--state", "open",
            "--limit", str(limit), "--json", FIELDS,
        ]
        matches = parse_prs(runner(args))
        if len(matches) == limit:
            truncated = True
        for pr in matches:
            found[pr.url] = pr
    return sorted(found.values(), key=lambda pr: pr.updated_at, reverse=True), truncated


def find_stale(prs, days=30, now=None):
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    return [pr for pr in prs if pr.updated_at <= cutoff]


def _count(number, word):
    return f"{number} {word}" + ("" if number == 1 else "s")


def format_report(prs, stale, days=30, now=None, *, truncated=False):
    now = now or datetime.now(timezone.utc)
    lines = [
        "# PR audit",
        "",
        f"Generated: {now.isoformat()}",
        "",
        f"- {_count(len(prs), 'open PR')}",
        f"- {_count(len(stale), 'stale PR')} (> {days} days without updates)",
        "",
    ]
    if truncated:
        lines += ["Warning: a role search reached --limit. This audit may be incomplete.", ""]
    if stale:
        lines += ["## Needs action", ""]
        for pr in stale:
            age = (now - pr.updated_at).days
            lines.append(
                f"- [{pr.repo}#{pr.number}]({pr.url}) — {pr.title} "
                f"({age}d, @{pr.author})"
            )
        lines.append("")
    if prs:
        lines += ["## All open PRs", ""]
        for pr in prs:
            marker = " — stale" if pr in stale else ""
            lines.append(
                f"- [{pr.repo}#{pr.number}]({pr.url}) — {pr.title} "
                f"@{pr.author}{marker}"
            )
        lines.append("")
    return "\n".join(lines)


def _default_runner(args):
    result = subprocess.run(["gh", *args], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"gh exited {result.returncode}")
    return result.stdout


def main(argv=None, runner=None):
    parser = argparse.ArgumentParser(
        prog="gh-pr-audit",
        description="List every open PR involving @me and flag stale ones.",
    )
    parser.add_argument("--days", type=int, default=30,
                        help="Age threshold for stale PRs (default: 30)")
    parser.add_argument("--limit", type=int, default=100,
                        help="Max PRs per search query (default: 100)")
    parser.add_argument("--format", choices=["md", "json"], default="md")
    args = parser.parse_args(argv)

    runner = runner or _default_runner
    now = datetime.now(timezone.utc)
    prs, truncated = _collect_with_limit_status(runner, args.limit)
    stale = find_stale(prs, days=args.days, now=now)

    if args.format == "json":
        print(json.dumps({
            "generated_at": now.isoformat(),
            "days": args.days,
            "total": len(prs),
            "truncated": truncated,
            "stale": len(stale),
            "pull_requests": [
                {
                    "repo": pr.repo,
                    "number": pr.number,
                    "title": pr.title,
                    "url": pr.url,
                    "author": pr.author,
                    "is_draft": pr.is_draft,
                    "updated_at": pr.updated_at.isoformat(),
                    "stale": pr in stale,
                }
                for pr in prs
            ],
        }, indent=2))
    else:
        print(format_report(prs, stale, days=args.days, now=now, truncated=truncated))
    return 0

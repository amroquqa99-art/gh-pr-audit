# gh-pr-audit

A tiny, dependency-free CLI that finds **every open pull request involving you** on GitHub and flags the ones that have gone stale.

It queries three views at once — PRs you authored, PRs assigned to you, and PRs where your review was requested — deduplicates them, and prints a Markdown report or JSON for automation.

## Why

GitHub's notification inbox is noisy and review requests get buried. This tool answers one question quickly: *which of my open PRs need attention right now?* It uses the authenticated `gh` CLI, so it respects your existing token and works with private repositories you can access.

## Requirements

- Python 3.10+
- [GitHub CLI](https://cli.github.com/) (`gh`) installed and authenticated (`gh auth login`)

No third-party Python packages.

## Install

```bash
git clone https://github.com/nyx60002/gh-pr-audit.git
cd gh-pr-audit
python -m pip install -e .
```

## Usage

```bash
# Markdown report, 30-day stale threshold
python -m gh_pr_audit

# JSON for scripts and dashboards
python -m gh_pr_audit --format json

# Custom threshold and per-query result limit
python -m gh_pr_audit --days 14 --limit 200
```

Installed entry point:

```bash
gh-pr-audit --days 7
```

Sample Markdown output:

```markdown
# PR audit

Generated: 2026-11-30T14:00:00+00:00

- 3 open PRs
- 1 stale PR (> 30 days without updates)

## Needs action

- [owner/repo#42](https://github.com/owner/repo/pull/42) — Fix redirect (45d, @alice)
```

## Known limitations

- Each search query is capped by `--limit` (default 100). When any role returns exactly that many results, Markdown warns that the audit may be incomplete and JSON sets `truncated` to `true`. The total counts unique PRs actually returned. Increase the limit to check for more results.
- The tool reports activity dates, not CI status. Checking `gh pr checks` for each PR is a planned enhancement.
- Requires the `repo` scope on the `gh` token to see private repositories.

## Contributing

Contributions are welcome, especially the issues labelled `good first issue` and `help wanted`.

This project practices strict **TDD**: write a failing test first, watch it fail for the expected reason, write the minimal code to pass, then refactor. No production code without a failing test.

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Please open an issue before large changes, link it from your PR, and keep PRs focused on one behaviour.

## License

MIT — see [LICENSE](LICENSE).

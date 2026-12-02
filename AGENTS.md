# AI Agent Rules

## Get information about project structure and existing microservices from:
 - Docker compose file - [docker-compose.yml](docker-compose.yml)

## Get more detailed information about existing apps from analytics files:
- Gateway Service, API - [docs/analytics/API_ANALYTICS.md](docs/analytics/API_ANALYTICS.md)

## Before starting any implementation or coding task load rules from file:
- Development rules [docs/DEV_RULES.md](docs/DEV_RULES.md)

## After adding new features
- Add new changes to [docs/CHANGELOG.md](docs/CHANGELOG.md) under `## [Unreleased]`. Use this format for each entry:
```
  - Short summary line
    <details>
    Detailed description: inputs, outputs, error cases, side effects.
    </details>
```
- Update API analytics at [docs/analytics/API_ANALYTICS.md](docs/analytics/API_ANALYTICS.md)
- DO NOT add tests, if not told explicitly


## GitHub workflow (issue → branch → PR)

Use the `gh` CLI; set board fields with `~/.claude/scripts/gh-project.sh` (see the `github-issues` skill).
Use only the board's **Custom Label** field, never GitHub labels.

1. **Issue**: open one with `gh issue create` describing the change; on the board set Status = In Progress,
   Custom Label = `feature` (or `bugfix`), Priority = Medium unless told otherwise.
2. **Branch**: from an up-to-date `develop`, create `<custom label>/#<issue>`, e.g. `git switch -c "feature/#61"`
   (always quote branch names — they contain `#`).
3. **Commits**: subject `[#<issue>] Short imperative description` (≤ 72 chars, no other prefixes).
   Keep unrelated changes in separate commits.
4. **Push**: `git push -u origin "feature/#<issue>"`.
5. **PR**: base `develop`, title `<Custom Label capitalized>/#<issue> <brief summary>`, e.g.
   `Feature/#61 Inline dev rules into AGENTS.md`. Body: `## Changes`, `## Testing`, then `Closes #<issue>`.
6. **Board**: set Status = In Review. Never merge the PR yourself.

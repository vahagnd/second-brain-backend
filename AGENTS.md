# AI Agent Rules

## Get information about project structure and existing microservices from:
 - Docker compose file - [docker-compose.yml](docker-compose.yml)

## Get more detailed information about existing apps from analytics files:
- Gateway Service, API - [docs/analytics/API.md](docs/analytics/API.md)

## Before starting any implementation or coding task consider Development Rules:
### 1. Environment setup
- The environment must be configured via a `.env` file
- Variables from `.env` should be read using the **pydantic-settings** framework

### 2. Module constraints
- Individual files (modules) must not exceed **400 lines**
- Minimize **code duplication**

### 3. Package manager
- Use **uv** from Astral to install dependencies
- Never use pip directly

### 4. Tests (Check this section ONLY if adding tests)
- All tests should be inside folder /tests
- Tests should be INDEPENDENT and should NOT leave anything behind, proper cleanup IS REQUIRED
- For tests use `pytest`, its already added into dependencies dont worry about it
- Test names should include case name from case files - for example test_11_something_soemthing
- Dont use classes, tests should be grouped in modules
- Try to use common fixtures inside root tests/conftest.py, create new conftests if nececcary
- Test cases files are here - [tests/cases/](tests/cases/)
- Tests should be grouped by cases inside subfolders
- E2E tests should be added in [tests/e2e-tests/](tests/e2e-tests/) directory


## Git rules
- Work only on `feature/*` or `bugfix/*` branches. Before making any change, check the current branch; if it is not a feature/bugfix branch, create or switch to one first.
- Never commit, push, merge, rebase, reset or force-push on `master` or `develop`, and never delete them.
- Changes reach `develop`/`master` only through pull requests; never merge PRs yourself.

## After adding new features
- Add new changes to [docs/CHANGELOG.md](docs/CHANGELOG.md) under `## [Unreleased]`. Use this format for each entry:
```
  - Short summary line
    <details>
    Detailed description: inputs, outputs, error cases, side effects.
    </details>
```
- Update API analytics at [docs/analytics/API.md](docs/analytics/API.md)
- DO NOT add tests, if not told explicitly

## After every release

A release is a version tag (`vX.Y.Z`) on `master`. Before tagging, close that version in
`docs/CHANGELOG.md`: add a `## vX.Y.Z — YYYY-MM-DD` heading at the top, above the entries it covers, with a
short summary of the release (a few bullets, plus anything breaking and how to upgrade). The commit that
adds it is the one that gets tagged.

## Skills to use

- `python-backend-style`: the house style this repo follows (layout, naming, typing, docstrings, routers,
  repositories, settings, tooling). Read it before adding or reviewing code.
- `github-issues`: the issue → branch → commit → PR workflow and board fields. Follow it for any change;
  in this repo branch from and open PRs against `develop`.

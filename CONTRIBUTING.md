# Contributing to KTU Announcements API

Thank you for your interest in contributing! Whether you are fixing a bug,
improving scheme detection, or updating documentation, your help is welcome.

Please note that this project adheres to our [Code of Conduct](./CODE_OF_CONDUCT.md).
By participating, you are expected to uphold this code.

## Getting Started

### Prerequisites

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/) (recommended package & environment manager)

### Local Setup

1. Fork the repository and clone your fork:
   ```bash
   git clone https://github.com/<your-username>/ktu-announcements-api.git
   cd ktu-announcements-api
   ```

2. Install dependencies:
   ```bash
   uv sync
   ```

3. Run the FastAPI server locally:
   ```bash
   uv run uvicorn app.main:app --reload
   ```
   The API will be available at `http://127.0.0.1:8000` and interactive docs at
   `http://127.0.0.1:8000/docs`.

## Development Workflow

1. Create a descriptive branch from `main`:
   ```bash
   git checkout -b feat/your-feature-name
   # or
   git checkout -b fix/your-bug-fix
   ```

2. Make your changes cleanly and keep pull requests focused on a single concern.

3. Add or update unit tests in `tests/` for any new behavior or bug fixes.

4. Run the test suite and make sure all tests pass:
   ```bash
   uv run pytest -v
   ```

## Commit Message Convention

We follow [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` — a new feature
- `fix:` — a bug fix
- `perf:` — a performance improvement
- `refactor:` — code restructuring without behavior changes
- `docs:` — documentation-only changes
- `test:` — adding or updating tests
- `chore:` — maintenance, dependencies, or CI updates

Example: `fix(scraper): handle empty attachment list gracefully`

## Submitting a Pull Request

1. Push your branch to your fork and open a Pull Request against `main`.
2. Fill out the Pull Request template, including a clear summary of changes
   and any related issue number (e.g., `Fixes #12`).
3. Ensure all automated checks and `uv run pytest -v` pass before requesting
   a review.

## Reporting Bugs or Suggesting Features

- For bugs or feature ideas, please open an issue using the provided issue
  templates on GitHub.
- For **security vulnerabilities**, please **do not** open a public issue.
  Follow our [Security Policy](./SECURITY.md) instead.

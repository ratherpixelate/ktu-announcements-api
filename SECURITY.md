# Security Policy

## Supported Versions

Only the latest version on the `main` branch is actively supported with
security and reliability updates.

| Version / Branch | Supported          |
| ---------------- | ------------------ |
| `main`           | :white_check_mark: |
| Older commits    | :x:                |

## Reporting a Vulnerability

If you discover a security vulnerability in **KTU Announcements API**, please
report it responsibly.

**Please do NOT open a public GitHub issue for security vulnerabilities.**

Instead, please report it privately using GitHub's Private Vulnerability
Reporting feature:

1. Go to the repository's **Security** tab on GitHub.
2. Click **Advisories** -> **Report a vulnerability** (or open directly via
   [New Security Advisory](https://github.com/ratherpixelate/ktu-announcements-api/security/advisories/new)).
3. Include as much detail as possible:
   - Affected endpoint, file, or workflow
   - Steps to reproduce or proof-of-concept
   - Potential impact

### What to Report Privately

- Exposed secrets or credentials (`SYNC_SECRET`, `REFRESH_SECRET`, `GITHUB_PAT`, etc.)
- Authentication or authorization bypasses on `/api/sync` or `/refresh`
- Server-side request forgery (SSRF), injection, or denial-of-service vectors
- Dependency vulnerabilities that are directly exploitable

### Response Timeline

- You can expect an initial acknowledgment from `@ratherpixelate` within
  **48 hours**.
- Once confirmed, we will work on a fix and coordinate disclosure before
  publishing any details.

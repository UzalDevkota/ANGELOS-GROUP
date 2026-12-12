# Project Rules — Angelos Group Recruitment Platform

## Mandatory GitHub Versioning & Release Workflow

Whenever any change is made to files in this project (code, templates, styles, assets, deployment configs, or documentation):

1. **Bump the Version (`VERSION`):**
   - Update `/Users/uzal/Desktop/Recruitment-Platform/VERSION` using Semantic Versioning (`MAJOR.MINOR.PATCH`):
     - `PATCH` (`x.y.Z`) for bug fixes, copy edits, or minor tweaks.
     - `MINOR` (`x.Y.0`) for new features, security updates, or documentation/deployment enhancements.
     - `MAJOR` (`X.0.0`) for breaking database, route, or workflow changes.
2. **Update `CHANGELOG.md`:**
   - Prepend a dated section `## [<new-version>] — YYYY-MM-DD` summarizing the changes (`Added`, `Changed`, `Fixed`, `Security`).
3. **Verify Before Committing:**
   - Ensure `data/`, `.env`, secrets, and temporary files remain untracked by `.gitignore`.
   - Run relevant tests after edits.
4. **Commit, Tag, and Push to GitHub (`origin` -> `https://github.com/UzalDevkota/ANGELOS-GROUP`):**
   - Commit the changes (including `VERSION` and `CHANGELOG.md`) to `main`.
   - Create an annotated Git tag matching the new version:
     ```bash
     git tag -a "v$(cat VERSION)" -m "Release v$(cat VERSION): <short summary>"
     ```
   - Push both the `main` branch and tags:
     ```bash
     git push origin main --tags
     ```
   - Create a corresponding GitHub Release if `gh` is available:
     ```bash
     /opt/homebrew/bin/gh release create "v$(cat VERSION)" --title "v$(cat VERSION)" --notes "<short summary>"
     ```

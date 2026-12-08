# ADR 0005: Trilingual i18n (`es`, `en`, `gl`) and Pre-Bundled Studio UI Operating System

- **Status:** Accepted
- **Date:** 2026-12-07

## Context
End users include Spanish, Galician, and international students, educators, and engineering studios who should not be forced to install Node.js toolchains to run the local Studio UI.

## Decision
1. Centralize localization catalogs in `src/cadflow_mcp/i18n/` (`es` default, `en`, `gl`) shared across CLI, mentor/grading reports, and UI endpoints.
2. Author the Studio UI frontend in clean modular TypeScript/JS sources compiled/packaged directly into static assets served by FastAPI on `127.0.0.1:8765`, adhering to WCAG 2.2 AA (`aria-*`, keyboard `Ctrl/Cmd+K`, high contrast, zero decorative emojis).

## Consequences
- Zero runtime Node dependency for end users while maintaining a full 15-view studio workspace.

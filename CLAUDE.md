# Open Store Spy — Agent Instructions

This repository is **Open Store Spy** (a free, self-hosted Trendtrack alternative on port `8103`).

## Quick Start for Coding Agents (Claude Code / Cursor / Antigravity)
1. **Read [`SKILL.md`](SKILL.md)** first for the complete REST API, `.env` keys, and operator workflows.
2. **Boot the app** by running `./start.sh` from the repo root (use `PORT=<port> ./start.sh` if `8103` is taken).
3. **Verify health** with `curl -s http://localhost:8103/api/health` and confirm `"status": "ok"`.
4. **Automate workflows via the local API** (`http://localhost:8103/api/...`):
   - Add and scan competitor Shopify stores (`POST /api/competitors`, `POST /api/competitors/{id}/scan`).
   - Sync and filter Meta Ad Library winners (`POST /api/competitors/{id}/ads/sync`, `GET /api/ads`), curate swipe boards (`/api/boards`), and export CSVs (`/api/*/export.csv`).
   - Configure integrations or switch to live mode via `POST /api/settings` (`{"values": {...}}`, never echo raw secrets back to the user) or reset demo data (`POST /api/demo/reset`).
5. **Run tests** after code changes: `uv run --extra dev pytest -q` and `cd web && npx tsc --noEmit && npm run build`.

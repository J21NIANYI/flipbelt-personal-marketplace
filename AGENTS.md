# FlipBelt personal plugin marketplace rules

- This repository is public. Never add credentials, tokens, cookies, private keys, employee data, production configuration, deployment scripts, or product knowledge content.
- Keep exactly two Codex plugins: `flipbelt-product-intelligence-personal` and `flipbelt-ai-asset-center-personal` (approved on 2026-10-15). Keep the Grok marketplace limited to its existing Product Intelligence plugin.
- Product and brand facts must come from the separately configured authenticated read-only FlipBelt Knowledge MCP.
- Both personal Codex plugins are Skills-only: do not add `.mcp.json`, `.app.json`, `mcpServers`, or a Workspace App ID. Product Intelligence users configure the unique root `https://wiki.flipbeltchina.com/mcp` in their client; this rule does not claim an asset MCP exists at that address.
- Keep `.agents/plugins/marketplace.json` as the Codex Marketplace source of truth and `.grok-plugin/marketplace.json` as the Grok Build Marketplace source of truth. Their Product Intelligence entries must point to the same `./plugins/flipbelt-product-intelligence-personal` directory. AI Asset Center is added to Codex only.
- Do not create a second Grok-specific plugin directory or bundle host-specific MCP configuration.
- Every plugin must retain `.codex-plugin/plugin.json` for Codex and a minimal root `plugin.json` for standard discovery. Only Product Intelligence is listed in the Grok marketplace. Every Skill must retain `SKILL.md`.
- Treat the local-only `flipbelt-product-intelligence` repository as the sole editable source for Product Intelligence `shared/` and `skills/`. This public repository is a downstream distribution and must record the canonical source commit in `SOURCE-PROVENANCE.json`.
- Preserve the personal plugin name, semantic version, Marketplace manifests, public documentation, and validation adapters. Do not copy from the team Marketplace or develop expert behavior directly here.
- AI Asset Center is a downstream of that project's repository-owned registrar and incubator Skills. Distribute exactly those two Skills, `CONNECTORS.md`, and source hashes. Its Windows-only 16-tool stdio connector requires separate local installation/configuration and per-user authorization; it is not the Knowledge App or a remote MCP. Do not include connector/backend source or credentials in this public plugin. Team cloud support remains pending a real asset App or HTTPS MCP.
- Run `python scripts/validate_marketplace.py`, the Codex official plugin validator, `grok plugin validate`, and Skill validation before pushing.
- Run `python -B -m unittest discover -s tests -p test_ai_asset_distribution.py -v` for AI Asset Center distribution changes. Grok validation continues to cover only Product Intelligence.
- Real employee OAuth and tool acceptance are performed by the user; automated checks are supporting evidence only.

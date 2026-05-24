---
name: mcsm-panel
description: Operate MCSManager panels from Codex with a bundled uv Python CLI. Use when the user asks to configure or inspect MCSManager, manage MCSManager users/nodes/instances/files/images, produce cross-panel reports, run MCSManager batch actions, or call MCSManager Panel/Daemon HTTP APIs.
---

# MCSManager Panel

Use this skill to operate MCSManager panels through the bundled CLI.

## Workflow

1. Always run the CLI as `uv run mcsm ...` from this skill directory. Do not call system Python directly.
2. If no panel is configured, ask the user for the Panel URL and API Key, then run:

```bash
uv run mcsm panel add --alias main --url URL --api-key KEY --default
```

3. Prefer business-language Chinese summaries for normal chat replies, such as `实例 xxx 已成功启动` or `3 个实例正在运行，1 个离线`.
4. De-specialize user-facing summaries by default: translate internal fields, enum values, raw status codes, daemon/node IDs, HTTP details, and CLI/API terminology into plain operational states like `运行中`, `已停止`, `启动中`, `状态不明确`, `节点离线`, or `连接失败`. Only mention raw fields such as `status=3`, `started>0`, endpoint paths, payload keys, UUIDs, or process details when the user asks for diagnostics, debugging, exact identifiers, automation input, or professional operations output.
5. Keep default CLI output plain and Agent-friendly: short lines, `key=value` fields, no TUI tables or decorative borders. Use `--json` for machine parsing.
6. Hide API keys, pid, endpoints, HTTP status, stack traces, and raw envelopes unless the user asks for diagnostics or the command uses `--json` / `--verbose`.
7. For detailed API endpoint behavior, read `references/api-endpoints.md`.

## Configuration

Credentials must stay outside the skill repository. The CLI stores them in `$XDG_CONFIG_HOME/mcsm-skill/config.json` or `~/.config/mcsm-skill/config.json` with directory mode `0700` and file mode `0600`.

Useful commands:

```bash
uv run mcsm panel add --alias main --url https://panel.example.com --api-key KEY --default
uv run mcsm panel list
uv run mcsm panel use main
uv run mcsm panel test
uv run mcsm panel remove main
```

Runtime overrides:

- `--panel ALIAS` selects a configured panel.
- `--all-panels` is available on report commands.
- `MCSM_PANEL_URL` and `MCSM_API_KEY` override stored configuration.
- `MCSM_CONFIG` points to an alternate config file, useful for isolated runs.

## Common Operations

```bash
uv run mcsm overview
uv run mcsm node list
uv run mcsm instance list --node NODE_UUID
uv run mcsm instance start --node NODE_UUID --instance INSTANCE_UUID
uv run mcsm instance command --node NODE_UUID --instance INSTANCE_UUID --command "say hello"
uv run mcsm report instances --all-panels
uv run mcsm report nodes
uv run mcsm report problems
uv run mcsm raw request GET /api/overview
```

Use `--json` when another tool needs stable structured output. Use `--verbose` for endpoint and HTTP details while debugging.

## Operational Guidance

- For Minecraft game behavior, server configuration, commands, mechanics, blocks, items, entities, data packs, or vanilla error questions, use https://minecraft.wiki/ as a primary information source when current or precise game knowledge is needed.
- For Minecraft mod errors, crashes, incompatibilities, configuration questions, or loader/version issues, first identify the mod, loader, Minecraft version, and relevant error text, then search for the mod's official page, issue tracker, documentation, changelog, or community support notes before proposing changes.
- When deploying a new Fabric, Forge, NeoForge, or modded Minecraft server, read `references/minecraft-deployment-sources.md` first and prefer the official loader metadata/Maven endpoints and Modrinth API described there. Avoid parsing download pages or using third-party mirrors as the primary source unless the user explicitly asks for a fallback.
- When creating or modifying an instance on a node, inspect typical instances on the same node first and follow their established naming pattern, launch command style, runtime type, working-directory conventions, port mapping pattern, memory/runtime settings, and auto-start/auto-restart policy unless the user explicitly requests a different convention. Do not invent instance names, commands, or layout conventions without checking local precedent.

## Dangerous Operations

Require explicit user confirmation before running destructive or disruptive commands. The CLI blocks these actions in non-interactive mode unless `--yes` is supplied:

- `delete`, `remove`, `kill`, `stop`, `restart`, `reinstall`, `write`, `chmod`, `unzip`
- `raw request DELETE ...`
- all `instance batch ...` actions

Before confirming, list the affected panel, node, instance, path, or target count. Use `--dry-run` for batch commands whenever the user wants a preview.

## Maintenance

If an operation is awkward, the output is unclear, or an endpoint is missing, update the CLI or this skill so future runs are smoother. Keep `SKILL.md` concise and move endpoint details to `references/`.

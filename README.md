# mcsm-panel

`mcsm-panel` is a Codex Skill for operating MCSManager panels from the command line. It bundles a small Python CLI named `mcsm` that can save panel credentials outside the repository, inspect panel health, manage nodes and instances, send instance commands, generate reports, and call raw Panel or Daemon API endpoints when needed.

The Skill is intended for Codex workflows where short, machine-readable CLI output is useful, while normal chat replies can still be summarized in plain Chinese.

## Contents

- `SKILL.md`: Codex-facing usage policy and workflow.
- `src/mcsm_skill/`: the bundled `mcsm` CLI implementation.
- `references/api-endpoints.md`: endpoint notes for extending or debugging API coverage.
- `agents/openai.yaml`: Skill metadata for agent interfaces that read it.

## Installation

Install the Skill by placing this directory under your Codex skills directory:

```bash
mkdir -p ~/.codex/skills
cp -a /path/to/mcsm.skill ~/.codex/skills/mcsm-panel
```

Then install the CLI dependencies from inside the Skill directory:

```bash
cd ~/.codex/skills/mcsm-panel
uv sync
```

Codex can then invoke the Skill as `mcsm-panel`. The CLI should be run from this directory with `uv run`:

```bash
uv run mcsm --help
```

## Configuration

Credentials are not stored in the repository. Add a panel with:

```bash
uv run mcsm panel add --alias main --url https://panel.example.com --api-key KEY --default
```

The CLI writes configuration to `$XDG_CONFIG_HOME/mcsm-skill/config.json` or `~/.config/mcsm-skill/config.json` with restrictive file permissions.

Environment overrides are also supported:

```bash
MCSM_PANEL_URL=https://panel.example.com MCSM_API_KEY=KEY uv run mcsm overview
```

## Common Commands

```bash
uv run mcsm panel list
uv run mcsm panel test
uv run mcsm overview
uv run mcsm node list
uv run mcsm instance list --node NODE_UUID
uv run mcsm instance start --node NODE_UUID --instance INSTANCE_UUID
uv run mcsm instance command --node NODE_UUID --instance INSTANCE_UUID --command "say hello"
uv run mcsm report instances --all-panels
uv run mcsm raw request GET /api/overview
```

Use `--json` when another tool needs stable structured output, and `--verbose` when debugging API or HTTP failures.

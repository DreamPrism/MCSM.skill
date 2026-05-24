from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, HttpUrl, ValidationError

from .errors import ConfigError


class Panel(BaseModel):
    alias: str
    url: HttpUrl
    api_key: str = Field(min_length=1)


class Config(BaseModel):
    default: str | None = None
    panels: dict[str, Panel] = Field(default_factory=dict)


@dataclass(frozen=True)
class PanelRef:
    alias: str
    url: str
    api_key: str


def config_path() -> Path:
    override = os.environ.get("MCSM_CONFIG")
    if override:
        return Path(override).expanduser()
    base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "mcsm-skill" / "config.json"


def load_config(path: Path | None = None) -> Config:
    path = path or config_path()
    if not path.exists():
        return Config()
    try:
        return Config.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        raise ConfigError(f"配置文件不可用: {path}") from exc


def save_config(config: Config, path: Path | None = None) -> None:
    path = path or config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(config.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.chmod(tmp, 0o600)
    tmp.replace(path)
    os.chmod(path, 0o600)


def add_panel(alias: str, url: str, api_key: str, make_default: bool) -> Config:
    config = load_config()
    try:
        panel = Panel(alias=alias, url=url, api_key=api_key)
    except ValidationError as exc:
        raise ConfigError("Panel URL 或 API Key 无效") from exc
    config.panels[alias] = panel
    if make_default or config.default is None:
        config.default = alias
    save_config(config)
    return config


def select_panel(alias: str) -> Config:
    config = load_config()
    if alias not in config.panels:
        raise ConfigError(f"未找到面板: {alias}")
    config.default = alias
    save_config(config)
    return config


def remove_panel(alias: str) -> Config:
    config = load_config()
    if alias not in config.panels:
        raise ConfigError(f"未找到面板: {alias}")
    del config.panels[alias]
    if config.default == alias:
        config.default = next(iter(config.panels), None)
    save_config(config)
    return config


def panel_from_env() -> PanelRef | None:
    url = os.environ.get("MCSM_PANEL_URL")
    api_key = os.environ.get("MCSM_API_KEY")
    if bool(url) != bool(api_key):
        raise ConfigError("MCSM_PANEL_URL 和 MCSM_API_KEY 需要同时设置")
    if not url:
        return None
    return PanelRef(alias="env", url=url.rstrip("/"), api_key=api_key or "")


def get_panel(alias: str | None = None) -> PanelRef:
    env_panel = panel_from_env()
    if env_panel and alias in (None, "env"):
        return env_panel
    config = load_config()
    selected = alias or config.default
    if not selected:
        raise ConfigError("尚未配置面板，请先执行 uv run mcsm panel add --alias main --url URL --api-key KEY --default")
    panel = config.panels.get(selected)
    if not panel:
        raise ConfigError(f"未找到面板: {selected}")
    return PanelRef(alias=selected, url=str(panel.url).rstrip("/"), api_key=panel.api_key)


def iter_panels(all_panels: bool, alias: str | None = None) -> list[PanelRef]:
    env_panel = panel_from_env()
    if env_panel:
        return [env_panel]
    config = load_config()
    if all_panels:
        return [PanelRef(alias=k, url=str(v.url).rstrip("/"), api_key=v.api_key) for k, v in config.panels.items()]
    return [get_panel(alias)]


def public_panel_rows(config: Config | None = None) -> list[dict[str, Any]]:
    config = config or load_config()
    return [
        {"alias": alias, "url": str(panel.url), "default": alias == config.default}
        for alias, panel in config.panels.items()
    ]

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


DEFAULT_FILTERS = {
    "godot_openxr": "Godot|godot|OpenXR|Pico XRRuntime|PxrMetric|picocadviewer|FATAL|SIGSEGV|AndroidRuntime",
    "controller": "Controller status|Controller input|profile_changed|primary|stick",
    "activity": "ResumedActivity|mFocusedApp|GodotApp|HandDialog|isSleeping|picocadviewer",
    "crash": "FATAL|SIGSEGV|AndroidRuntime|Exception|Crash|tombstone",
}


@dataclass(frozen=True)
class Profile:
    name: str
    package: str | None = None
    apk: str | None = None
    description: str = ""
    log_filters: dict[str, str] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)


def config_path() -> Path:
    env = os.environ.get("PICO_KIT_CONFIG")
    if env:
        return Path(env).expanduser()
    return Path.cwd() / "pico-kit.toml"


def load_config(path: Path | None = None) -> dict[str, Any]:
    path = path or config_path()
    if not path.exists():
        return {}
    with path.open("rb") as handle:
        return tomllib.load(handle)


def load_profiles() -> dict[str, Profile]:
    cfg = load_config()
    profiles: dict[str, Profile] = {}
    for item in cfg.get("profiles", []):
        profile = _load_profile_file(Path(item).expanduser())
        profiles[profile.name] = profile
    for name, item in cfg.get("profile", {}).items():
        data = dict(item)
        data.setdefault("name", name)
        profile = _profile_from_dict(data)
        profiles[profile.name] = profile
    return profiles


def _load_profile_file(path: Path) -> Profile:
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    return _profile_from_dict(data)


def _profile_from_dict(data: dict[str, Any]) -> Profile:
    return Profile(
        name=str(data["name"]),
        package=data.get("package"),
        apk=data.get("apk"),
        description=data.get("description", ""),
        log_filters={**DEFAULT_FILTERS, **data.get("log_filters", {})},
        raw=data,
    )

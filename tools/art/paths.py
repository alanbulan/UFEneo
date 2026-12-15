"""Shared project-relative art locations. Keep creators and consumers in sync."""

from pathlib import PurePosixPath
import re

KINDS = {"hero", "kaiju", "dark_ultra", "form", "story"}


def asset_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", value):
        raise ValueError("Asset ID must be a lowercase identifier, never a path")
    return value


def brief_path(character, kind):
    if kind not in KINDS:
        raise ValueError("Unknown character kind: " + str(kind))
    return str(PurePosixPath("art/shared/briefs/characters", kind, asset_id(character), "base.json"))

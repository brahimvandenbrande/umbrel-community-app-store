"""Reject package updates that drop or misidentify the patched server image."""

import json
from pathlib import Path
import re

import yaml


root = Path(__file__).resolve().parents[2]
release = json.loads((root / "build/droppedneedle/release.json").read_text())
compose = yaml.safe_load((root / "needle-droppedneedle/docker-compose.yml").read_text())
manifest = yaml.safe_load((root / "needle-droppedneedle/umbrel-app.yml").read_text())


def require(condition, message):
    if not condition:
        raise SystemExit(message)


version = release["upstream_version"]
tag = release["tag"]
revision = re.fullmatch(re.escape(version) + r"-labels\.([1-9][0-9]*)", tag)
require(revision is not None, "Use an upstream version plus an explicit labels revision")
require(
    release["commit_tag"] == f"v{version}+needle.labels.{revision[1]}",
    "COMMIT_TAG must use build metadata so the stable release is not a false update",
)
require(re.fullmatch(r"[0-9a-f]{40}", release["upstream_commit"]), "Pin the upstream source commit")
require(
    re.fullmatch(
        re.escape(f"droppedneedle/droppedneedle:v{version}@sha256:") + r"[0-9a-f]{64}",
        release["upstream_image"],
    ),
    "Pin the matching upstream version and multi-platform image digest",
)
require((root / "build/droppedneedle" / release["patch"]).is_file(), "Labels patch is missing")
require(
    manifest["version"] == release["app_version"] == tag,
    "Umbrel version must match the patched image revision in release.json",
)
expected = f'{release["image"]}:{tag}@sha256:'
require(
    release["image"] == "ghcr.io/brahimvandenbrande/droppedneedle"
    and re.fullmatch(re.escape(expected) + r"[0-9a-f]{64}", compose["services"]["server"]["image"]),
    "DroppedNeedle must use our patched GHCR image, pinned by tag and multi-platform digest",
)
require(bool(manifest.get("releaseNotes")), "Describe the patched package update in releaseNotes")
print(f'Package uses pinned labels image: {compose["services"]["server"]["image"]}')

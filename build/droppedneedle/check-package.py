"""Reject package updates that drop or misidentify the patched server image."""

import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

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

if "--registry" in sys.argv:
    # Umbrel must be able to pull without registry credentials on either CPU.
    repository = release["image"].removeprefix("ghcr.io/")
    with urlopen(f"https://ghcr.io/token?service=ghcr.io&scope=repository:{repository}:pull", timeout=30) as response:
        token = json.load(response)["token"]

    def registry(path):
        request = Request(
            f"https://ghcr.io/v2/{repository}/{path}",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": ", ".join([
                    "application/vnd.oci.image.index.v1+json",
                    "application/vnd.docker.distribution.manifest.list.v2+json",
                    "application/vnd.oci.image.manifest.v1+json",
                    "application/vnd.docker.distribution.manifest.v2+json",
                ]),
            },
        )
        with urlopen(request, timeout=30) as response:
            return json.load(response), response.headers.get("Docker-Content-Digest")

    index, digest = registry(f"manifests/{tag}")
    pinned = compose["services"]["server"]["image"].split("@", 1)[1]
    require(digest == pinned, "The published registry tag no longer matches the package digest")
    platforms = {
        entry["platform"]["architecture"]: entry["digest"]
        for entry in index.get("manifests", [])
        if entry.get("platform", {}).get("os") == "linux"
    }
    require(set(platforms) == {"arm64", "amd64"}, "Publish both ARM64 and AMD64 before updating the package")
    for arch, image_digest in platforms.items():
        image, _ = registry(f"manifests/{image_digest}")
        config, _ = registry(f'blobs/{image["config"]["digest"]}')
        require(config["architecture"] == arch, f"Wrong binary image architecture for {arch}")
        labels = config["config"].get("Labels", {})
        require(
            labels.get("org.opencontainers.image.source")
            == "https://github.com/brahimvandenbrande/umbrel-community-app-store",
            f"Image {arch} was not built from our public patch source",
        )
        require(
            labels.get("org.opencontainers.image.version") == release["commit_tag"]
            and f'COMMIT_TAG={release["commit_tag"]}' in config["config"].get("Env", []),
            f"Patched version metadata is missing or incorrect for {arch}",
        )
    print("Anonymous registry access, both architectures, source and version metadata verified")

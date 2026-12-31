# DroppedNeedle with record labels

This image overlays our patched server on the exact upstream image in
`release.json`. The patch retains DroppedNeedle's AGPL-3.0-or-later licence.
Upstream source: https://github.com/DroppedNeedle/DroppedNeedle/tree/v3.5.0.
The corresponding patch and build instructions are public in this directory.

OpenSubsonic albums expose `recordLabels: [{"name": "Label"}]` from the exact
selected release's stored MusicBrainz snapshot. Multiple labels remain separate.
Missing labels produce an empty array. The patch does not change the database,
fetch metadata while browsing, write tags, or infer labels from folders.

This build retains the WAV organization fix: naming reads the profile's planned
metadata before unsupported tag writes are removed. WAV files keep their tags
and receive filenames from their matched artist, album and track number. The
build checks two distinct WAV tracks against their FLAC counterparts and
verifies that WAV tag writes remain empty.

The manual **Publish DroppedNeedle labels image** workflow builds on native
an ARM64 runner with Rust 1.100.0 on Debian Bookworm. Server
integration test harnesses use opt-level 0 and reuse the complete build cache. The
packaged production server uses the optimized local profile. It checks that
the patch applies, runs the label extraction and serialization tests and the
upstream version comparison tests, and builds the server. The ARM64 image
must pass its startup health check before publication. This package targets
ARM64 Umbrel devices only; AMD64 images are not built.

`COMMIT_TAG` uses `v3.5.0+needle.labels.2`: build metadata identifies our patch
without marking 3.5.0 as a prerelease. Upstream's version checker ignores build
metadata, so it still reports a future upstream release correctly. Docker tags
cannot contain `+`; the registry tag and Umbrel package use `3.5.0-labels.2`.

## Upgrade from 3.4.0

Upstream 3.5.0 runs migrations 0203 through 0237. Back up the database through
the app and retain its matching config before updating. Rollback to 3.4.0
requires restoring that backup. Canonical genre counts and filters retain the
new per-user library visibility rules. Existing label aliases are preserved.

## Updating

1. Back up the installed app's `config` and `cache` directories. The database
   lives in `cache`. Retain the previous image digest and package files.
2. Update the upstream version, exact source commit, upstream multi-platform
   image digest, patch name, and patch revision in `release.json`. Use a new
   registry tag and Umbrel version for every published revision.
3. Rebase the patch onto that exact source and review upstream's database and
   API changes. Keep the labels tests. Update the source link above.
4. Commit and push the build sources, then run the image workflow. A failed
   patch, test, build, or startup check blocks publication of the final tag.
5. Ensure the GHCR package is public. Verify an anonymous pull and confirm
   that the published image index contains only the supported ARM64 architecture.
6. Pin `needle-droppedneedle/docker-compose.yml` to the new tag **and image
   index digest**, and update `version` and `releaseNotes` in `umbrel-app.yml`.
   Run `python3 build/droppedneedle/check-package.py --registry` with PyYAML
   installed. This also verifies anonymous registry access, the ARM64 architecture,
   and the patched image's source and version metadata.
   Commit and push the package update, then install it through Umbrel.
7. Check label browsing, album details and playback after updating. A rollback
   across upstream database changes may require restoring the matching backup.

For a local native build, use the Dockerfile with `UPSTREAM_IMAGE`,
`UPSTREAM_COMMIT`, `PATCH` and `COMMIT_TAG` build arguments from `release.json`,
and `VCS_REF` set to the app-store source commit. The image retains upstream's
entrypoint, web UI, health check, and persistent-data locations.

## Shared record label aliases

This build retains a database-backed registry under Settings > Library >
Record label aliases. An admin can save `Token Records` to `Token` once. The
server resolves names in OpenSubsonic recordLabels, Jellyfin album Studios and
native release details. Existing and future albums use the same registry.
Provider snapshots and music tags are unchanged, and deleting an alias restores
the original name. Clients must refresh their cached metadata after changes.

The shared patch adds no database migration. It uses the existing typed settings
store and admin route registration. Invalid, duplicate and cyclic aliases are
rejected. The image build tests alias identity rules and a production-builder
journey covering admin permissions, persistence, both player protocols and undo.
The web UI is rebuilt against the server-generated API contract; both generated
contract files are included with the image's source notices.

## Canonical genre browsing

This build merges spelling and punctuation variants in genre browsing,
using MusicBrainz's genre vocabulary. Hip Hop and Hip-Hop share one entry;
semicolon, comma and slash lists become separate genres. Electro, Electronica,
Electronic, House and Deep House remain distinct. Acronyms retain their casing.
Track and album counts deduplicate membership, and genre filters resolve every
original spelling. Original tags, indexed metadata and music files stay intact;
no database migration or file rescan is needed. Rolling back the image restores
the original presentation. Clients must refresh their cached genre lists.

Player metadata also retains the stored legacy genre when child genre rows
are missing. The build proves this regression before applying its fix.

The build checks normalization and unique counts, then exercises Subsonic genre
lists, song and album filters, native library filters, legacy tag fallback and
unchanged files through the production application.

## MusicBrainz outage fallback

This build keeps Official selected and tries it first on every read.
Connection failures, timeouts, rate limits and server errors can use the pinned
BrainzMash endpoint for that read. Each source retains its own existing pacing,
retry, cooldown and health reporting. No credentials or settings are transferred.
Custom mirrors, BrainzMash selection and connection probes retain their exact
source. Successful answers and permanent errors never trigger fallback.

A missing release or empty search/browse on BrainzMash after an Official outage
retains the original
retryable failure: mirror lag cannot establish that a new release is absent.
The mirror may still return older metadata until it synchronizes. Cover Art
Archive uploads and cover fetching are separate and unchanged.

The image build proves the outage regression fails before the patch, then runs
all provider unit tests and the existing MusicBrainz integration suite,
and compiles the production server. Scripted requests
cover 503, 429, 500, connection failures, timeouts, successful and permanent
responses, unchanged source selection, preserved parameters, stale mirrors
and searches, and valid pagination.

## Artist links on manually grouped albums

This build lets a rescan refresh individual album artists on a manually grouped
album when its explicit ALBUMARTISTS list and MusicBrainz IDs match every credit
of its stored, accepted release. Other indexed files must name the same lead
artist. The album keeps its files, grouping lock, title and full collaboration
credit. Unconfirmed matches, absent documents, missing IDs and contradictory
files leave the credits unchanged. The change adds no migrations or provider
requests and writes no music files. The build reproduces the failure on the old
code, then checks the repair and retained grouping through a real rescan.

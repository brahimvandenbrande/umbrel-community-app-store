# DroppedNeedle 3.6.1 with record labels

The [patch](droppedneedle-3.6.1-labels.patch) applies to the upstream
[3.6.1 release](https://github.com/DroppedNeedle/DroppedNeedle/tree/v3.6.1)
pinned in [release.json](release.json). It includes [record label discovery](https://github.com/DroppedNeedle/DroppedNeedle/pull/1268)
at revision 955b9d64a and the extensions from 3.5.0-labels.3.
Search for a record label and select its name to see its catalogue across artists.
Label pages keep catalogue credits for each release. Library badges match an album
across formats by release group or exact release ID.
Administrators and trusted listeners can enable daily checks for new
release groups on each label. The first release date must be after the day
of opt-in. The server follows normal request and approval rules and keeps
each caller's switch in schema 252. The upgrade creates no subscriptions.

Display aliases apply at read time. Add all to library previews separate counts
for local albums and missing album requests. It combines formats across catalogue
pages and uses the existing approval and request limits on confirmation.

OpenSubsonic albums expose `recordLabels: [{"name": "Label"}]` from the exact
selected release's stored MusicBrainz snapshot. Multiple labels remain separate.
Missing labels produce an empty array. This compatibility code uses local metadata and preserves the original tags.

This build retains the WAV organization fix: naming reads the profile's planned
metadata before unsupported tag writes are removed. WAV files keep their tags
and receive filenames from their matched artist, album and track number. The
build checks two distinct WAV tracks against their FLAC counterparts and
verifies that WAV tag writes remain empty.

The manual **Publish DroppedNeedle labels image** workflow fetches the
pinned source, applies the patch and builds on a native ARM64 runner.
It generates the API contract from that binary, checks the frontend
against it and builds the UI. The Dockerfile overlays the server and UI
on the digest-pinned upstream runtime. The workflow boots a clean instance
and checks its health. A parallel Linux job tests label browsing, aliases,
player metadata, genres, WAV naming, locked artist credits and MusicBrainz
outage fallback.

The package targets ARM64. The server reports `v3.6.1+needle.labels.5` and
the corresponding image and Umbrel version use `3.6.1-labels.5`.

## Upgrade from 3.5.0

Upstream applies 14 migrations from schema 237 to 251. Rehearse on an
isolated copy of the database with its matching config. Check the migrated
database's integrity, indexed tracks, grouping locks, artist credits, playlists
and aliases. Wait for library write jobs and repairs to finish. Back up
the library database, config including the encryption key and package
before installing. A downgrade requires restoring these together.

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

To package an exact rehearsed binary after a frontend or container build
failed, set the workflow's `reuse_run` input to the original run ID. It
compares the release sources, downloads the ARM64 artifact and regenerates
the API contract from it. Both health and regression checks run again.

For a local ARM64 build, follow the workflow to stage the patched binary,
generated contracts, frontend build and notices alongside the Dockerfile.
Pass `UPSTREAM_IMAGE`, `COMMIT_TAG` and `VCS_REF` from the pinned release
and store revision. The image retains upstream's entrypoint, health check
and persistent data paths.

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

When Official is selected, reads respect its active cooldown and use BrainzMash during that wait.
Connection failures, timeouts, rate limits and server errors can use the pinned
BrainzMash endpoint for that read. Each source retains its own existing pacing,
retry, cooldown and health reporting. No credentials or settings are transferred.
Custom mirrors, BrainzMash selection and connection probes retain their exact
source. Successful answers and permanent errors never trigger fallback.

A missing release or empty page on BrainzMash during an Official outage
cannot establish absence. Album recall can try later search tiers after an
empty candidate page without caching a miss. Incomplete searches without
strong supporting evidence wait for retry.

When BrainzMash refuses direct label requests, the client can verify the
exact label ID from release credits. Label search can also show matching
credits from one bounded release search, with limited alias coverage.
These recovery reads add at most one mirror call per affected label request.
Candidate recall keeps the existing tier limits and adds no Official calls.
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

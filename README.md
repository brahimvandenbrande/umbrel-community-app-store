# Needle Apps for Umbrel

Umbrel packages for [DroppedNeedle](https://droppedneedle.com) and
[slskd](https://github.com/slskd/slskd). DroppedNeedle uses our image with the
record-labels patch; slskd uses its upstream image. Supports umbrelOS 2.0+,
ARM64, and AMD64.

These are community packages under testing. Both apps install on ARM64 Umbrel.
slskd state migration and API connectivity have been verified. DroppedNeedle's
administrator setup and complete import workflow still need verification.

## Add the store

In Umbrel's App Store, open the community app store settings and add this
repository's GitHub URL (copy it from your browser's address bar).

## Existing slskd users

Install DroppedNeedle and connect your running slskd in Settings > Download
Client. Keep using your existing slskd package if you prefer: DroppedNeedle has
no mandatory dependency on another store.

| Package | Internal URL for DroppedNeedle |
| --- | --- |
| Mathieu slskd | `http://mathieu-slskd_server_1:5030` |
| This store's slskd | `http://needle-slskd_server_1:5030` |

Configure a dedicated API key through slskd's web UI and enter it in
DroppedNeedle. Installing an app does not import credentials automatically.

## Fresh setup

1. Install slskd from this store. Open it at port 5032, sign in with
   `slskd` / `slskd`, and change the web password in Options.
2. Set your Soulseek account in slskd's web configuration. Select your shared
   music folder in Umbrel app settings, then add `/shares` to slskd's shared
   directories. The mount is read-only and sharing is not enabled automatically.
3. Configure an API key in slskd.
4. Install DroppedNeedle, open it at port 8688, and create its administrator
   account. Connect slskd using the URL above and the API key.
5. Select the same Downloads folder for both apps. The default completion path
   in DroppedNeedle is `/data/soulseek/complete`.
6. Use `/data/music` for a new library. For an existing library, choose a Music
   library folder in DroppedNeedle's Umbrel settings and use `/music` inside
   DroppedNeedle. Start with a scan and leave automatic library management off.

slskd installation is a separate action. A mandatory dependency on this store's
slskd would require a duplicate when an existing package has a different app ID.
Umbrel only offers substitutes that explicitly implement a dependency's contract.

TCP port 50300 must be free before installing this store's slskd. Stop another
slskd instance first; do not connect two instances using the same account.

## Data and backups

DroppedNeedle persists its configuration key, databases, backups, plugins, and
import staging under its own Umbrel app data. Keep both `config` and `cache` in
backups: `cache` contains the primary database, not just disposable files.
slskd persists its configuration and SQLite databases under `data/app`.

Music libraries and completed downloads are shared folders outside app-owned
state. Back them up separately. A database backup does not back up your music.
When a library and downloads live on different filesystems, imports copy files
instead of performing a fast move.

Both apps keep Umbrel login protection enabled for their web interfaces.
DroppedNeedle allows `/subsonic/rest/*` through the Umbrel login proxy so music
clients can authenticate using DroppedNeedle app passwords. Enable OpenSubsonic
under Settings > Connect Apps, then create a per-device app password under
Profile > Connect Apps. The exception does not open a public port; use your
private network address and keep remote access behind your VPN.

See [MIGRATION.md](MIGRATION.md) for the existing-system migration checklist.
Matching Picard and DroppedNeedle naming scripts are in [naming/](naming/).

## Verification

- Umbrel's app linter and image checks pass except for its official-store
  requirement for a submission URL. This community store omits that optional
  runtime field because there is no official-store pull request.
- Pinned images publish both `linux/arm64` and `linux/amd64`.
- Both packages installed through umbrelOS 2.0.1 on ARM64.
- slskd's configuration and saved databases were copied while stopped and
  compared by checksum; the migrated app connected and restored its shares.
- The existing Soularr integration was reconnected through the slskd API.
- DroppedNeedle opens through Umbrel to its first-admin setup screen.
- The patched DroppedNeedle images pass the three labels tests, two version
  comparison tests, and a container startup health check on ARM64 and AMD64.
- DroppedNeedle administrator onboarding, scanning, naming previews, and a
  complete import remain unverified for this package revision. Testing on
  AMD64 Umbrel hardware is also pending.

Images are pinned by tag and multi-platform image digest. Package updates
require a deliberate version and digest change. DroppedNeedle updates must
use our patched image so Needle Player retains record-label browsing. CI
rejects a package that switches back to the unpatched upstream image or
disagrees with the pinned build release.

See [the image build instructions](build/droppedneedle/README.md) for the
public patch source, native builds, checks, and upgrade procedure. The custom
image uses build metadata in its displayed version (`v3.4.0+needle.labels.1`)
so the upstream update checker does not mistake it for a prerelease.

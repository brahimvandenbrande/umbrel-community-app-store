# Migration checklist

The target workflow is DroppedNeedle → slskd → music library. Keep Lidarr,
Soularr, and beets available until the replacement has been verified.

## What transfers

| Existing data | Migration method |
| --- | --- |
| slskd account and options | Copy saved YAML and reapply Umbrel environment overrides |
| slskd transfers, searches, messages, events | Copy the complete app directory while stopped |
| Music files and embedded tags | Mount the existing library and scan it in place |
| Completed downloads | Mount the existing Downloads folder; review imports before processing |
| Partial downloads | Preserve slskd's incomplete folder and transfer database |
| Lidarr monitored artists | Use DroppedNeedle's Lidarr Import screen |
| Lidarr full database, history, queue, profiles | Preserve as a backup; no complete native import is documented |
| beets rules, plugins, database | Preserve the VM and export settings; compare behavior before replacement |

DroppedNeedle's Lidarr import follows monitored artists and can carry over
new-release auto-download intent. It does not import all historical wanted
albums, queue entries, quality profiles, or download history. Reconcile those
separately instead of assuming artist follow imports include the full backlog.

## Move slskd between Umbrel packages

1. Record the current image digest, storage mounts, environment overrides,
   Soulseek account, share paths, completion paths, and downstream connections.
   Keep secrets in private backups, never in this repository.
2. Pause Soularr and stop the existing slskd through Umbrel. Wait for both to
   settle. This avoids copying live SQLite databases and new downloads.
3. Back up the entire existing slskd app directory and Umbrel settings, with
   ownership and permissions preserved. Retain all SQLite files and sidecars.
4. Install the new package using the same upstream version, then stop it before
   migration. The old instance remains stopped so TCP port 50300 is available.
5. Preserve the fresh app directory as a rollback artifact, then copy the old
   `data/app` directory into the new package's `data/app`. Compare file hashes
   before starting. Never merge independently running databases.
6. Reapply the old environment overrides and custom storage mounts to the new
   app. Retain the same in-container paths so saved share and download paths
   remain valid. Confirm ownership remains compatible with UID/GID 1000.
7. Start the new slskd. Verify account connection, shared files, API keys,
   transfer records, queued work, and incomplete/completed file paths.
8. Repoint Soularr and DroppedNeedle to the new internal URL. Test their API
   connections before resuming automation.
9. Keep the old app stopped, with its original state and backup intact, until
   the migration is accepted. Uninstalling an Umbrel app deletes its app data.

## Adopt DroppedNeedle

1. Inventory Lidarr root folders, monitored artists, wanted albums, quality
   settings, download queue, completed downloads, and the beets configuration.
2. Back up their state and establish a music-file backup before enabling writes.
3. Add existing music as library folders and scan it without retagging or moving
   files. Reconcile album and track counts and inspect unmatched albums.
4. Import Lidarr artists with auto-download disabled until the backlog is reviewed.
5. Recreate the required download quality and naming rules. Compare previews
   against representative beets outputs, including multi-disc releases,
   compilations, collaborations, and your preferred metadata fields.
6. Test a small copied album through identification, tagging, filing, and playback.
7. Choose one importer for each active download. Pause competing automation
   before allowing DroppedNeedle to consume shared completion folders.
8. Review completed downloads and the historical wanted backlog in batches.
   Retire the older automation only after its remaining responsibilities are covered.

References: [Lidarr import](https://github.com/DroppedNeedle/DroppedNeedle/blob/v3.3.0/docs/configuration.md#lidarr-import),
[existing libraries](https://github.com/DroppedNeedle/DroppedNeedle/blob/v3.3.0/docs/downloads.md#bringing-in-an-existing-library),
and [library management](https://github.com/DroppedNeedle/DroppedNeedle/blob/v3.3.0/docs/library-management.md).

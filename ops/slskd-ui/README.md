# Automatic slskd notification UI

slskd serves the UI bundled with its **currently installed container image**,
with one standalone notification script added. The previous version-specific
React build is retired. No Node installation, source patch, remote download, or
manual rebuild is needed for slskd updates.

The script shows one toast at a time, suppresses identical messages for ten
seconds, replaces older messages with the latest distinct message, and dismisses
them after four seconds even while hovered. It closes notifications through the
UI's own close buttons so React can clean up normally.

## How updates work

A systemd user timer checks the running slskd container every five seconds. It
verifies the process UID, Docker cgroup, executable name, and mounted application
configuration before reading `/slskd/wwwroot` through `/proc/PID/root`.

A changed upstream index, asset manifest, or notification script triggers a
refresh. The service copies the complete upstream UI into a new generation,
adds the script, and atomically switches the stable `automatic` symlink.
Unchanged checks do not recopy files. The two previous generations are retained.
The server continues using `web.content_path: ../app/web-ui/automatic`.

The timer and script live outside Umbrel's app-update-managed Compose files.
They survive app updates and host restarts; user lingering is enabled. Normal
slskd app updates preserve `/app`, including the content-path setting. Refreshes
do not restart slskd or alter downloads, credentials, or transfer databases.
Existing browser tabs need the usual reload after an app update.

If slskd is stopped, the service does nothing. An interrupted copy keeps the
previous complete generation and retries on the next timer tick. An unfamiliar
HTML format falls back to the new upstream UI, with a warning in the journal,
instead of pinning the browser to an old UI. The notification script supports
React-Toastify body markup and flattened toast markup. A future switch to a
different notification library may require adapting the script; it will not
prevent the new upstream UI from being served.

## Installed on Umbrel — 2026-12-06

- Code: `~/.local/share/slskd-ui/{sync-ui.py,notifications.js,test_sync_ui.py}`.
- Units: `~/.config/systemd/user/slskd-ui-sync.{service,timer}`.
- UI generations: `~/umbrel/app-data/needle-slskd/data/app/web-ui/generations/`.
- Stable UI symlink: `~/umbrel/app-data/needle-slskd/data/app/web-ui/automatic`.
- Private configuration backup before switching to automatic UI:
  `~/umbrel/app-data/needle-slskd/data/app/slskd.yml.before-automatic-ui-20261206`.
- The first static UI and original configuration backup remain available in
  the same app directory; they are no longer used.

## Checks

```sh
systemctl --user status slskd-ui-sync.timer
journalctl --user -u slskd-ui-sync.service
python3 -m unittest discover -s ~/.local/share/slskd-ui -p 'test_*.py' -v
```

Nine tests cover simulated upstream upgrades, policy changes, idempotent checks,
atomic publication, interrupted copies, unknown HTML, bounded generations, and
safe process selection. Browser verification uses the real upstream toast
library: fifty duplicate errors stay at one visible toast, the next distinct
error replaces it, hovering does not prevent dismissal, and all old toast nodes
are cleaned up. The enabled timer also republished a changed policy without
a manual service start or app restart. The live page loaded the upstream
`main.de71c3cc.js` plus the current policy script, with no JavaScript runtime
errors; the authenticated API reported `Connected, LoggedIn`.

## Install or restore the service

Copy the files in `automatic/` to `~/.local/share/slskd-ui/` on Umbrel, then run:

```sh
python3 ~/.local/share/slskd-ui/sync-ui.py
install -m 644 ~/.local/share/slskd-ui/slskd-ui-sync.service ~/.config/systemd/user/
install -m 644 ~/.local/share/slskd-ui/slskd-ui-sync.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now slskd-ui-sync.timer
```

For the first activation only, set `web.content_path` to
`../app/web-ui/automatic` in the current `slskd.yml` and restart the app through
Umbrel. The generation must exist before changing this setting. The relative
path is required by slskd's configuration validator.

To disable the customization, remove only `web.content_path` from the current
configuration, restart slskd through Umbrel, then run
`systemctl --user disable --now slskd-ui-sync.timer`. Restoring a whole old
configuration backup could discard newer unrelated settings.

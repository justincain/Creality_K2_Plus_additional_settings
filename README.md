# Creality_K2_Plus_additional_settings


These are my settings for my K2 Plus

to add the additional_settings.cfg file
1.download the additional_settings.cfg
2.open the web interface for your k2. printer ip address followed by :4408    ex: <printer-ip>:4408
3.go to the configuration tab
4.click the "+" button
5.click the "upload files" button
6.select the additonal_settings.cfg file in the location it was downloaded to
7.click ok
8.open the printer.cfg file
9.add  [include additional_settings.cfg] below the [include box.cfg]
10.click "save and restart"

## Tracked K2 Plus upgrades

The active baseline is Rcpilot33/k2-improvements at
`547d63143a76ef632b253676369ead0c0c80b437`.
See [the active plan](UPGRADE-PLAN.txt), [installation record](RCPILOT-INSTALL-RUN.txt),
and [settings snapshot tree](settings/README.txt). Snapshot tags mark reviewed
configuration states; private full backups remain in AIFolders.

Existing root configuration files are historical references. The custom profile-bed
experiment in `experiments/` was rolled back and is not deployed.

## Custom macros

See the [custom macro index](custom-macros/README.md) for locally developed
macros, their source, usage, validation status, and deployment checkpoint tags.
Current entry: [QUICK_WIPE](settings/local-features/quick-wipe/quick_wipe.cfg).

## Local camera fix

The [nozzle-camera reactor fix](settings/local-features/nozzle-camera-reactor-fix/USE-AND-ROLLBACK.txt)
keeps Klipper responsive while camera commands run, including automatic shutoff.
See its validation record before using it during a long print.

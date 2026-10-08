# Custom macros

Index of locally developed K2 Plus macros, separate from the pinned Rcpilot
package. Each entry links to its maintained source, verification, and rollback
instructions. Printer snapshots retain the exact deployed copy at each checkpoint.

| Macro | Purpose | Status |
| --- | --- | --- |
| [QUICK_WIPE](../settings/local-features/quick-wipe/quick_wipe.cfg) | Brief visit to the stock rear silicone wiper, then return and continue printing | Installed; physical test pending |

## QUICK_WIPE

- [Source](../settings/local-features/quick-wipe/quick_wipe.cfg)
- [Usage and rollback](../settings/local-features/quick-wipe/USE-AND-ROLLBACK.txt)
- [Template tests](../settings/local-features/quick-wipe/test_quick_wipe.py)
- [Validation record](../settings/local-features/quick-wipe/validation.json)
- [Deployed checkpoint](../settings/snapshots/2026-10-07-quick-wipe/snapshot.json)

Checkpoint: `k2-quick-wipe-installed-2026-10-07`, commit `e4e9b9d`.

Run `QUICK_WIPE DRY_RUN=1` for a no-motion preview. Physical wiping has not yet
been tested; first use should be a supervised small layer-by-layer print.
Sequential/by-object prints are unsupported.

## Tracking future macros

Add each local feature under `settings/local-features/<feature>/`, including its
macro source, usage/rollback instructions and validation status. Register its
command and source hash in [registry.json](registry.json), then link it here.
Keep one maintained source; snapshots are historical copies. Record deployment
changes in a separate commit and checkpoint tag. Private data belongs in the
private backups, not this registry.

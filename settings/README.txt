K2 PLUS SETTINGS TREE

Snapshots are complete reviewed configuration sets at named points. Each has
snapshot.json with original printer paths, permissions, firmware and evidence,
plus SHA256SUMS. current.json records the latest verified snapshot and deployment
state. Root-level repository cfg files are historical and are not deployment
inputs. Timestamped printer autosave duplicates, secrets, Moonraker databases,
logs and print files stay in private AIFolders archives, not Git.

Snapshot tags identify repository commits, not firmware images or automatic
rollback commands. Check source firmware and restore instructions before using
a snapshot. Commit/tag each verified installation or adjustment separately.
The stock calibration snapshot precedes the package bootstrap. Later source
changes do not modify earlier snapshots. No push is performed automatically.

Custom macro sources live in local-features/<feature>/ with their verification
and rollback instructions. The top-level custom-macros/ directory indexes them
and records source hashes and checkpoint tags in registry.json.

Code-only and validation-only checkpoints may contain checkpoint.json instead
of a duplicated full configuration tree. They reference their config_baseline
and prior checkpoint; private archives retain the complete collected files.

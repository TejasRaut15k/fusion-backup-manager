# Fusion Backup Manager

Export accessible projects from the active Autodesk Fusion hub into a new dated folder. Each project and subfolder keeps its name where possible. Invalid characters become underscores and collisions receive numbered suffixes.

## Install and run

1. Extract the entire source ZIP to a permanent local directory. Locate the inner **FusionBackupManager** folder containing both the matching .py and .manifest files. Keep those names unchanged.
2. Open Autodesk Fusion on Windows or macOS and sign in. In the Design workspace open Utilities > Add-Ins > Scripts and Add-Ins. On the Scripts tab use the plus button to add an existing script and select that inner folder.
3. Save and close source documents, wait for uploads to finish and select the intended hub in the Data Panel. Try a small test hub first. The script uses Fusion's built-in Python and needs no pip installation.
4. Select FusionBackupManager and click Run. Check the displayed hub before choosing Yes. Choose a private, writable local directory with enough free space. Cancel either prompt to exit.
5. Leave Fusion idle until the summary appears. Inspect report.csv in the dated directory. A missing finished row means the scan stopped early. Review ERROR, SKIPPED and INCOMPLETE rows before relying on any copy.

## What to expect

- The script opens one design or drawing at a time. It skips already open documents and stops if a document it opened becomes modified or cannot close safely. Review any document left open yourself.
- Designs use native archive export. Drawing PDF and DWG exports run independently where supported. Other types use best-effort original downloads. Non-archive files receive only size and extension checks.
- Linked designs request F3Z. If Fusion appends .f3d to .f3z the copy stays F3D. The final extension identifies the reported format. ZIP contents and CRCs are checked, but neither proves CAD validity or reference completeness. Even F3Z remains INCOMPLETE. The report lists accessible direct references and versions. Children are backed up separately only if encountered during traversal.
- Verify by importing a copy into an isolated test project and checking every component and version against the source. Obtain a complete assembly export separately if links are missing. Keep the originals. This does not preserve history, permissions or editable drawing sources.
- Access restrictions, long paths, unavailable exporters and network failures can leave gaps or partial files. Retry into a fresh run after resolving errors. Keep reports private as they contain local names and may include paths in error messages.

## Development and credits

Run python -B -m unittest -v from the extracted repository root with Python 3.11. Tests use synthetic files without Fusion. Live Fusion operation has not been validated for this release.

Customized by Tejas with AI coding assistance from OpenAI Codex. The original project is [aconz2/Fusion360Exporter](https://github.com/aconz2/Fusion360Exporter). Thanks to [its contributors](https://github.com/aconz2/Fusion360Exporter/graphs/contributors) and to Ben Carlson for [his fork](https://github.com/bencarlson/FusionExporter), which served as the starting point for this version. Changes include hub confirmation, destination selection, collision handling, document safeguards, drawing exports, dependency reporting and archive checks.

## License

Tejas's contributions to Fusion Backup Manager are licensed under the [MIT License](LICENSE). Include the copyright and permission notice when distributing copies or substantial portions of those contributions.

The upstream code from [Fusion360Exporter](https://github.com/aconz2/Fusion360Exporter) and [Ben's fork](https://github.com/bencarlson/FusionExporter) remains under [The Unlicense](LICENSE-UPSTREAM). The MIT terms apply only to the new contributions.

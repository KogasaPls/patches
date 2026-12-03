# Maintaining the collection

## Repository layout

| Location | What belongs there |
| --- | --- |
| [README.md](README.md) | Project table with each fork's role, `patched/full-stack` branch, and code license. |
| `projects/*.md` | Per-project patch catalogs grouped by user-visible behavior, ending with reference tables and source revisions. |
| `features/*.md` | Cross-project setup guides when several patches across repositories work together, such as [Per-launch adaptive sync](features/adaptive-sync.md). |
| [catalog/](catalog/README.md) | Editorial TOML metadata and Git snapshot used to generate [projects/gamescope.md](projects/gamescope.md). |

## Project catalogs

Give each patch one entry under the user-visible behavior it changes. For example, a tone-mapping setting for recordings belongs under capture, with a link from display color if it helps explain how an HDR game looks in an SDR recording. State clearly what a fix corrects or what a feature lets someone configure.

<a name="changes-across-projects"></a>
When a patch depends on a change in another project, link directly to that entry on its project page. Add a guide in `features/` when configuring a feature spans more than one project, and link to it from the participating entries.

<a name="updating-links"></a>
## Updating links and anchors

Use published repository URLs and generic placeholders in configuration examples. Keep existing patch and heading anchors (`<a name="..."></a>`) when an entry moves or a patch lands upstream so incoming `#fragment` links continue to resolve.

Sway entries link to `topic/*` branches that follow rebases automatically. Gamescope and wlroots entries link to pinned revisions; follow [Refreshing the Gamescope catalog](catalog/README.md) when editing Gamescope catalog text or updating its source range.

Run `python3 tools/check-links.py` (requires Git and Pandoc) to verify all local Markdown links and fragment anchors.

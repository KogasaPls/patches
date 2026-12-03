# Maintaining the collection

## Repository layout

| Location | What belongs there |
| --- | --- |
| [README.md](README.md) | Project table with each fork's role, `patched/full-stack` branch, and code license. |
| `projects/*.md` | Patch tables in application order, with area, option and source references. |
| `features/*.md` | Cross-project setup guides when several patches across repositories work together, such as [Per-launch adaptive sync](features/adaptive-sync.md). |
| [catalog/](catalog/README.md) | Editorial TOML and pinned Git snapshots for every page in `projects/`. |

## Project catalogs

Give each patch one entry in its behavioral group. The generated table follows the pinned stack from base to tip. Its row numbers change when the stack changes, so link to the patch anchor. For example, a tone-mapping setting for recordings belongs under capture, with a link from display color if it helps explain how an HDR game looks in an SDR recording. State clearly what a fix corrects or what a feature lets someone configure.

<a name="changes-across-projects"></a>
When a patch depends on a change in another project, put a direct link to its patch anchor in `requires-project`. Record upstream PRs in `relations`, crediting the author and describing how the work was used. Add a guide in `features/` when configuring a feature spans more than one project, and link to it from the participating entries.

<a name="updating-links"></a>
## Updating links and anchors

Use published repository URLs and generic placeholders in configuration examples. Keep existing patch and heading anchors (`<a name="..."></a>`) when an entry moves or a patch lands upstream so incoming `#fragment` links continue to resolve.

Each entry links to a pinned revision. Refresh catalog text and source ranges with `patch-stack catalog`. See [Refreshing a project catalog](catalog/README.md).

Run `python3 tools/check-links.py` (requires Git and Pandoc) to verify all local Markdown links and fragment anchors.

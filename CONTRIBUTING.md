# Maintaining the collection

## Repository layout

| Location | What belongs there |
| --- | --- |
| [README.md](README.md) | Project table with each fork's role, `patched/full-stack` branch, and code license. |
| `projects/*.md` | Patches grouped by function, with stack positions, prerequisites, runtime switches where applicable, and source references. |
| `features/*.md` | Cross-project setup guides when several patches across repositories work together, such as [Per-launch adaptive sync](features/adaptive-sync.md). |
| [catalog/](catalog/README.md) | Editorial TOML and pinned Git snapshots for every page in `projects/`. |

## Project catalogs

Give each patch one entry in the editorial catalog. Group it with related work and describe what it does. Classify its primary purpose as Fix, Feature, or Change using the [catalog authoring guide](catalog/README.md#adding-a-project). Link to the patch anchor, which stays valid when its stack position changes.

<a name="changes-across-projects"></a>
When a patch depends on a change in another project, put a direct link to its patch anchor in `requires-project`. Record upstream PRs in `relations`, crediting the author and describing how the work was used. Add a guide in `features/` when configuring a feature spans more than one project, and link to it from the participating entries.

<a name="updating-links"></a>

## Updating links and anchors

Use published repository URLs and generic placeholders in configuration examples. Keep existing patch and heading anchors (`<a name="..."></a>`) when an entry moves or a patch lands upstream so incoming `#fragment` links continue to resolve.

Each entry links to a pinned revision. Refresh catalog text and source ranges with `patch-stack catalog`. See [Refreshing a project catalog](catalog/README.md).

## Checks

Run `just setup` once in a new clone to install the Git hooks, which run the checks on every commit. Run `just check` to run them on demand. The checks need `patch-stack`, `just`, `pre-commit`, Pandoc, `typos`, and Node.js.

| Check | What it verifies |
| --- | --- |
| Catalog | Each page in `projects/` matches its catalog and snapshot. |
| Links | Every local Markdown link and fragment anchor resolves (`tools/check-links.py`). |
| Spelling | `typos` finds no misspelling in any text file. |
| Markdown style | `markdownlint-cli2` passes on the hand-written Markdown. It skips the generated pages in `projects/`. |
| Commit message | `commitlint` accepts the message as a [Conventional Commit](https://www.conventionalcommits.org/), for example `docs(sway): explain cursor pacing under VRR`. |

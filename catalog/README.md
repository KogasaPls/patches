# Refreshing a project catalog

Run the `just` recipes, which wrap `patch-stack catalog`, from the collection root. Each project has an editorial catalog in `catalog/PROJECT.toml`, a Git snapshot in `catalog/PROJECT-stack.json`, and a generated page in `projects/PROJECT.md`. The snapshot pins the upstream base, stack tip, patch commits, dependencies, and any selected topic commits or source lines.

Related patches appear together, each with its position in the snapshot’s application order. Each title links to its pinned source. “Requires” links to the direct prerequisites recorded by the fork’s `Patch-Depends` trailers in the snapshot. These include both code dependencies and earlier edits needed for the diff to apply cleanly. A standalone topic also carries its prerequisites’ dependencies, which can introduce unrelated behavior. Runtime switches have their own reference when a project defines them. The Source section points to the fork’s branch list when standalone topic branches are available.

For an editorial change, edit the TOML, preview the page, then write and check it locally.

```sh
PROJECT=gamescope
just render "$PROJECT"
just write "$PROJECT"
just check
```

## Adding a project

A flat catalog needs a project table and one entry per patch. The entry key is the patch name derived from its subject or set by its `Patch-Name` trailer. For example, a project with one patch could use this layout.

```toml
[project]
title = "Example"
intro = "Example manages display outputs."
fork = "https://github.com/OWNER/example"
upstream-commit = "https://github.com/UPSTREAM/example/commit/{sha}"

[patch.keep-output-scale]
title = "Output scale"
summary = "Keeps the configured scale when an output reconnects."
```

| Table | Fields and purpose |
| --- | --- |
| `[project]` | `title`, `intro`, fork URL, and `upstream-commit` URL template with a `{sha}` placeholder. Optional `source-note` appears under Source. See [Gamescope](gamescope.toml) for switch categories and legacy anchors. |
| `[section.<slug>]` | A section’s `title`, `description`, and ordered list of `groups`. The page does not show the `description`. An optional `summary` appears under the section heading. Optional `aliases` preserve older section fragments. |
| `[group.<slug>]` | A group’s `title` and optional `summary` and `aliases`. The `summary` appears under the group heading, or under the section heading when the group shares the section’s slug. Each group belongs to one section. A section and its sole group can share a slug to display one heading. |
| `[patch.<name>]` | `title`, `summary`, and a `group` in a grouped catalog. Use `type` for a reviewed classification. Optional `aliases` preserve old fragment links. Set `topic = true` for a published standalone branch. `source` defaults to a commit link or can name a repository-relative path. An optional `symbol` pins a unique line. `switches` maps option names to their effects. `relations` maps a relationship label to a credit with a public link. `requires-project` lists Markdown links to prerequisite patches on other project pages. Write link text that reads naturally after “Requires”. |
| `[retired.<name>]` | `summary` and optional active `replacement`, preserving the old anchor under Retired patches. |

To add a group, define `[group.<slug>]`, add its slug to the containing section’s `groups` list, and assign that slug as `group` on each patch. Group patches by the work they do. The snapshot supplies each patch’s number and the order within its group.

Use **Fix** for a defect correction, **Feature** for a capability added for a user, client, or integration, and **Change** for a policy, internal, or maintenance adjustment. An exact `fix`, `feature`, or `change` kind in the snapshot supplies the default. Set `type = "fix"`, `"feature"`, or `"change"` when the source kind is missing, describes scope, or differs from the patch’s primary purpose.

In `relations`, credit the author in the linked text and include details such as which commit was used or what changed downstream.

| Relationship | When to use it |
| --- | --- |
| Imported from | The patch carries the source change as written. |
| Adapted from | The patch reworks, extends, or takes part of the source change. |
| Backported from | The patch brings a change to an earlier version. |
| Related work | Another project addresses the same issue independently. |
| Submitted upstream | The downstream contributor submitted the patch upstream and the linked submission confirms it. |

Use a reviewed file path for the source link when a commit message or test fixture describes private local setup.

<a name="refresh-the-public-source-range"></a>

## Refreshing the public source range

After publishing the stack and its standalone topics, preview the refresh.

```sh
PROJECT=gamescope
just refresh "$PROJECT"
```

The recipe clones the fork named in the catalog's `[project]` table and fetches the upstream branch from the repository in `upstream-commit`. The stack tip is the fork's `patched/full-stack` branch, and the stack base is the merge base of that tip and the upstream branch. Pass the upstream branch as a second argument when the stack is not based on `master`.

The preview checks the public stack tip, verifies each selected topic against the patch and its prerequisites, and prints the resulting change to the project page as a diff. When the range changes, inspect the printed `git range-diff` in a checkout containing both ranges. Review new or retired entries, switches, source paths, and provenance.

```sh
just refresh-write "$PROJECT"
just check
git diff -- catalog/ "projects/$PROJECT.md"
```

`refresh-write` writes the snapshot and the page, then verifies the recorded metadata against the pinned source. To check an earlier page's patch anchors during migration, run `patch-stack catalog` directly with `--previous FILE`.

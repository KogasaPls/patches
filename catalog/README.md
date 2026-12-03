# Refreshing the Gamescope catalog

[projects/gamescope.md](../projects/gamescope.md) is generated from two files in this directory:

- [gamescope.toml](gamescope.toml): section and group layout, legacy heading aliases, and editorial titles, summaries, switch descriptions, and provenance notes.
- [gamescope-stack.json](gamescope-stack.json): upstream base, stack tip, patch order, dependencies, switch names, standalone topic commits, and source line pins derived from Git.

Run the renderer from the repository root with Python 3.11 or newer. Previewing and checking the committed page work offline:

```sh
python3 tools/render-gamescope.py
python3 tools/render-gamescope.py --check
```

After editing [gamescope.toml](gamescope.toml), regenerate the page with:

```sh
python3 tools/render-gamescope.py --write
```

## Entry format in `gamescope.toml`

Each section lists its patch groups in reading order, and each patch belongs to one group under its published `Patch-Name` trailer.

| Table | Fields | Notes |
| --- | --- | --- |
| `[section.<slug>]` | `title`, `description`, `groups`, optional `aliases` | Defines a top-level topic table row and `##` section. `aliases` preserves old `#fragment` slugs. |
| `[group.<slug>]` | `title`, optional `summary`, optional `aliases` | Defines a `###` subgroup within its section (omitted when the group slug matches the section slug). |
| `[patch.<name>]` | `title`, `group`, `summary`, `source`, optional `symbol`, `topic`, `switches`, `provenance` | `source` is `"commit"` or a repository-relative file path; `symbol` pins a unique line in that file across rebases. Set `topic = true` when a `topic/<name>` branch is published. |
| `[retired.<name>]` | `summary`, optional `replacement` | Preserves the `#<name>` anchor under `### Retired patches` after a patch leaves the stack, optionally linking to an active `replacement` patch. |

Use a repository-relative file path for `source` instead of `"commit"` when surrounding commit messages or test fixtures describe a private local setup.

<a name="refresh-the-public-source-range"></a>
## Refreshing the public source range

After pushing an updated `patched/full-stack` (and any `topic/*` branches), fetch the published fork and upstream Gamescope so their merge base identifies the stack's upstream base:

```sh
source_repo=$(mktemp -d)
git clone --quiet --bare https://github.com/KogasaPls/gamescope.git "$source_repo"
git -C "$source_repo" fetch --quiet --no-tags https://github.com/ValveSoftware/gamescope.git refs/heads/master:refs/remotes/upstream/master
tip=$(git -C "$source_repo" rev-parse patched/full-stack)
base=$(git -C "$source_repo" merge-base refs/remotes/upstream/master "$tip")
python3 tools/render-gamescope.py --source "$source_repo" --refresh "$base" "$tip"
```

The refresh preview verifies that `tip` matches the public `patched/full-stack` branch and that each `topic = true` branch matches the `git patch-id` sequence of its patch and prerequisite closure (standalone topics may start from an older upstream base). When the range changes, run the printed `git range-diff` command in your checkout to inspect modified commits, switch trailers, source paths, and provenance links, and update [gamescope.toml](gamescope.toml) for any added or retired patches.

Once the preview looks right, write the updated snapshot and catalog page together and verify them against the same checkout:

```sh
python3 tools/render-gamescope.py --source "$source_repo" --refresh "$base" "$tip" --write
python3 tools/render-gamescope.py --source "$source_repo" --check
python3 tools/check-links.py
git diff -- catalog/ projects/gamescope.md
```

Pass `--previous FILE` if you also want to verify that every anchor from an earlier copy of the page still resolves.

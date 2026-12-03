# patch-stack: shared tooling for downstream patch stacks

## Intent

Three downstream patch stacks (Gamescope, Sway, wlroots) are maintained as a `patched/full-stack` branch on a fork, exported to `.patch` files in an Arch package directory under `~/aur/<project>-patched-git`, and documented on a page in this repository. Each project grew its own scripts for those jobs, and the copies have drifted. The goal is one tool and one set of commit trailer conventions so that the three projects are handled the same way, and a fourth project is added by writing configuration and catalog data rather than scripts.

A hard requirement is that the tooling stays out of the way for small stacks. A project with a handful of patches must not need the metadata that the 54-patch Gamescope stack uses.

## Current state

| Job | Gamescope | Sway | wlroots |
| --- | --- | --- | --- |
| Export `.patch` files, verify strict application reproduces the branch tree, rewrite `source=()`, checksums, `_patch_base`, `pkgver`, `.SRCINFO` | `regen-patches.sh` | `regen-patches.sh` (copy; real sha512 sums for local files; Sway-specific `pkgver` with a `.wlr` suffix) | `regen-patches.py` (rewrite; b2sums; leaves `pkgver` alone; `--check` and `--write` modes; rollback on failed publish) |
| Read and validate `Patch-*` trailers | `patch_stack.py`: requires `Name`, `Kind`, `Summary`; checks dependency order, kind set, tier order, fixup and session trailers, em dashes | `patch_stack.py`: `Name` and `Depends` only | none (commits have no trailers) |
| Derive `topic/<name>` branches from dependency closures, push changed ones, prune stale ones unless an upstream PR is open | `derive-topics.sh` | `derive-topics.sh` (copy; tolerates a missing fork remote; strips only `Name`/`Depends` trailers) | none |
| Recompute a minimal `Patch-Depends` set | `depmap.py` | none | none |
| Render documentation | `render-patch-doc.py` (used only as `--check`; the fork has no `PATCHES.md`) and `tools/render-gamescope.py` in this repository | hand-written `projects/sway.md` | hand-written `projects/wlroots.md` |
| Tests of the tooling | `test/patch-maintenance.sh` | `test/stack-tools.sh` | none |

The Sway page has drifted: local `patched/full-stack` carries three patches the page does not list (`commit-timing`, `fullscreen-transaction-damage`, `fullscreen-output-scale`).

## Goals

- One installed command, `patch-stack`, in a new repository `~/git/patch-stack`, that owns the trailer specification and replaces every script in the table above.
- The same workflow for every project: rebase the fork branch, `patch-stack regen`, `patch-stack topics`, refresh the catalog page.
- Generated pages for all three projects in this repository, from catalog data here and pins read from each published fork.
- Adding a project requires a package config file and a catalog TOML file. No commit trailers are required.

## Non-goals

- Changing how the forks are edited (jj colocated repositories for Gamescope and Sway, plain Git for wlroots, a `patched/full-stack` branch in each). `topics` requires a jj colocated repository; `check`, `regen` and `depmap` work on plain Git.
- Unifying the PKGBUILD `prepare()` functions. They stay in each package; wlroots keeps `patch -F0`.
- Building or testing the patched software.
- A `PATCHES.md` file in the forks. `render-patch-doc.py` is retired; its validation moves into `patch-stack check`.

## Anti-goals

- A small project being forced to supply `Patch-Kind`, `Patch-Summary`, sections, groups, switch tables, or topic branches.
- Package builds depending on `patch-stack` being installed. The PKGBUILDs stay self-contained.
- Commit message prose reaching a published page. Only trailer fields that are explicitly selected and editorial text from the catalog TOML are published; this rule from `render-gamescope.py` stays.
- Any write (patch files, refs, pushes) happening before every verification for that run passes.

## Approach

Three placements were considered: all tooling in this documentation repository, a separate tool repository, or only the shared library and page renderer here with the regen and topic scripts left in each package. The separate repository was chosen because the forks, the package directories, and this repository are all consumers of the tooling, and none of them should host it for the other two. The cost is one extra repository and a reinstall after each tooling change.

## Trailer convention (tiered)

The specification lives in `~/git/patch-stack/TRAILERS.md`. Every rule below is checked by `patch-stack check`, which `regen` and `topics` run first.

No trailer is required. Each patch has a name, which keys the topic branch, the page anchor, the catalog entry, and `Patch-Depends` references. The name is derived from the commit subject: lowercase it, replace each run of characters outside `[a-z0-9]` with `-`, and strip leading and trailing `-`. For example, `scene: add wlr_scene_output_content_changed()` becomes `scene-add-wlr-scene-output-content-changed`. An optional `Patch-Name` trailer (at most one) overrides the derived name, and must itself match `[a-z0-9]+(-[a-z0-9]+)*`. Two patches with the same name are an error that asks for a `Patch-Name` on one of them.

Rewording a subject renames the patch. Renames fail loudly rather than silently: `catalog` reports the new name as missing an entry and the old name as a removed anchor, and the fix is either a `Patch-Name` trailer that keeps the old name or a `[retired.*]` entry or patch `aliases` entry that preserves the old anchor.

**Optional trailers, each enabling a feature when present:**

| Trailer | Cardinality | Enables |
| --- | --- | --- |
| `Patch-Name` | at most one | overrides the derived name |
| `Patch-Depends` | at most one, comma-separated earlier names | topic closures, `depmap`, prerequisite tables on the page |
| `Patch-Kind` | at most one | kind validation and tier ordering, when the project config lists `kinds` |
| `Patch-Switch` | repeatable, `<switch>: <effect>` | runtime-switch table; the catalog must review the switch names |
| `Patch-Source` | at most one | maintainer provenance; `#NNNN` marks the patch as upstream-bound |
| `Patch-Summary`, `Patch-Issues`, `Patch-Retire` | at most one each | maintainer notes; never published |

When a project config sets `kinds`, every commit needs one `Patch-Kind` from that set, and upstream-bound patches (a kind in `upstream-kinds`, or a `Patch-Source` naming `#NNNN`) must precede all local ones. Without `kinds`, `Patch-Kind` is not checked.

**Universal checks:** no `fixup!` or `squash!` subjects, no `Co-authored-by` or `Claude-Session` trailers, no em dash in any `Patch-*` value, dependencies name earlier patches only, `topic/<name>` is a valid ref name.

## Command

`patch-stack` is a Python 3.11+ package with no third-party runtime dependencies, installed from an `~/aur/patch-stack-git` PKGBUILD. Each subcommand that acts on a stack reads `patch-stack.toml` from the current directory (a package directory) or from `-C DIR`.

| Subcommand | Replaces | Behavior |
| --- | --- | --- |
| `check` | both `patch_stack.py`, `render-patch-doc.py --check` | Validates trailers for `merge-base(branch, upstream)..branch`. Read-only. |
| `regen [--write]` | three `regen-patches` scripts | Exports with `git format-patch --no-signature --no-numbered --no-base --abbrev=8`, replays the patches strictly onto the base in a disposable clone and compares the tree with the branch tip, replays them strictly onto the `upstream` ref (see below), then stages the rewritten PKGBUILD and `.SRCINFO`. Without `--write` it reports what would change and exits 1 if anything would (wlroots' current `--check` behavior). With `--write` it replaces files atomically with rollback, under a lock on the package directory. |
| `topics [--no-push] [NAME...]` | both `derive-topics.sh` | Current Sway behavior (tolerates a missing fork remote). Strips all `Patch-*` trailers from topic commits. Pruning skips topics with an open upstream PR, queried with `gh`. Ref writes go through `git update-ref` then `jj git import`. |
| `depmap [--semantic]` | `depmap.py` | Requires `Patch-Depends`; reports tier problems only when `kinds` is set. |
| `catalog PROJECT [--check \| --write] [--source REPO] [--refresh BASE TIP] [--previous PAGE]` | `render-gamescope.py` | Runs from this repository's root. Same modes and verification as today, with project specifics read from the catalog TOML. |

### Package config, `<package>/patch-stack.toml`

```toml
repo = "~/git/sway"
branch = "patched/full-stack"
upstream = "origin/master"
fork-remote = "fork"
upstream-github = "swaywm/sway"     # optional; enables the open-PR guard when pruning topics
kinds = []                          # optional
upstream-kinds = []                 # optional
pkgver = "describe"                 # "keep" (default), "describe", or a command; see below
topics = true                       # default false
strict-apply = false                # true when prepare() has no 3-way fallback (wlroots)
```

PKGBUILD rewriting is the same for every package. It replaces the `.patch` lines inside `source=()`, keeping every other line and comment. It regenerates the checksum array with real sums for local files and `SKIP` for VCS sources, using whichever algorithm the PKGBUILD already declares. It sets `_patch_base` to the 8-character base SHA abbreviation, which Sway's `prepare()` compares against `HEAD`, and runs `makepkg --printsrcinfo`. The three `pkgver` modes behave as follows:

- `keep` leaves `pkgver` alone (wlroots).
- `describe` uses the current Gamescope `git describe --long --tags` formula.
- A command string is run with the base SHA as `$1`, and its stdout becomes `pkgver`. Sway keeps its `.wlr` formula as a short script in its package directory.

When `pkgver` changes, `pkgrel` resets to 1; otherwise the tool warns that `pkgrel` needs a bump.

Exported subjects are unnumbered (`[PATCH]`), so adding or dropping one patch changes only that patch's file rather than every file in the series. (My call.)

Every package gets real checksums for local files, so a hand-edited `.patch` fails the build. Gamescope currently writes `SKIP` for all entries; its first regeneration switches to real sums. (My call.)

After the base replay, `regen` also replays the series strictly onto the `upstream` ref, which approximates what a `-git` build fetches. When that replay fails, `regen` stops before writing if `strict-apply = true`, and only warns otherwise, since the Gamescope and Sway `prepare()` functions fall back to a 3-way merge. This replaces wlroots' second replay onto the commit parsed from `pkgver`, so `regen` does not need to parse `pkgver` formats. (My call.)

## Catalog pages in this repository

`tools/render-gamescope.py` is removed. Each project has `catalog/<project>.toml` and a generated `catalog/<project>-stack.json`. The renderer is generic and reads project specifics from a `[project]` table:

```toml
[project]
title = "Sway"
intro = "Sway is a tiling Wayland compositor built on [wlroots](wlroots.md). ..."
fork = "https://github.com/KogasaPls/sway"
upstream-commit = "https://github.com/swaywm/sway/commit/{sha}"
# optional: ordered switch categories, first match wins; the last entry has no prefix
switch-categories = [
  { title = "Launch options", prefix = "-" },
  { title = "Environment variables", prefix = ["GAMESCOPE_", "gamescope_"] },
  { title = "Console variables", replace-first-equals = true },
]
```

The minimum catalog entry for a patch is `title` and `summary`. Every other part is optional:

- **Sections and groups:** When a catalog defines no `[section.*]`, the page has a flat `## Patches` list in stack order, with no topic table.
- **`source`:** defaults to `"commit"`.
- **`symbol`, `provenance`, `switches`, `[retired.*]`:** as today.
- **`aliases`:** as today on sections and groups, and newly allowed on patch entries, where each alias renders as an extra anchor before the entry. This keeps an old anchor resolving when a patch's name changes without retiring it.
- **Tables:** the prerequisite table appears only if some patch has `Patch-Depends`, and the switch table only if some patch has `Patch-Switch`.

The snapshot's `kind` field is recorded only when the trailer exists.

Entry links are consistent across projects. The title links to the pinned commit, or to the pinned file and line. When `topic = true`, the entry adds the "Available on a standalone topic branch" line, pinned to the verified topic SHA. Sway entries get `topic = true` throughout, so its topic links remain, now pinned and verified.

`CONTRIBUTING.md` and `catalog/README.md` describe one refresh procedure for all projects, parameterized by project name.

## Migration

1. Build `patch-stack` with tests ported from `test/patch-maintenance.sh` and `test/stack-tools.sh` (fixture repositories created in temporary directories, no network).
2. **Gamescope:** add `patch-stack.toml`, remove its six scripts, confirm `regen` (without `--write`) reports changes only to patch `Subject:` lines and checksum entries, and port the catalog with `[project]`. `patch-stack catalog gamescope --check` must reproduce today's `projects/gamescope.md` byte for byte.
3. **Sway:** add `patch-stack.toml` and a `pkgver` script, remove its scripts, confirm changes only to patch `Subject:` lines and checksum entries, write `catalog/sway.toml` from the hand-written page (keeping every anchor), add entries for the three uncatalogued patches, and generate the page with `--previous` set to the hand-written page.
4. **wlroots:** in `~/git/wlroots`, add a `Patch-Name` trailer to each of the 13 stack commits, set to its existing page anchor (`explicit-buffer-acquires`, `committed-sync-points`, ...), plus `Patch-Depends` from `patch-stack depmap` where order matters. `~/git/wlroots` is a plain Git repository, so rewrite with `git rebase --exec` amending only the message (each rewritten commit's tree must equal the original's), and force-push `patched/full-stack` to the fork. Add `patch-stack.toml` with `strict-apply = true` and `topics = false`, remove `regen-patches.py`, and regenerate; patch files change only in commit message text, `Subject:` lines and checksum entries. Write `catalog/wlroots.toml` keyed by those names and generate the page with `--previous`.
5. Run `tools/check-links.py`.

Each step is a separate commit in its repository. The wlroots fork branch is the only history rewritten, and only its commit messages change.

## Left to the builder

- Internal module layout of `patch-stack`, and whether `topics` stays a bash core wrapped by Python or is ported fully.
- Exact output format of `regen` dry runs.

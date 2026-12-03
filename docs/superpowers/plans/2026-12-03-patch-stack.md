# patch-stack Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build one `patch-stack` command in a new repository `~/git/patch-stack` that checks, exports, branches and documents downstream patch stacks, then move Gamescope, Sway and wlroots onto it.

**Architecture:** A pure-Python package (`src/patch_stack/`) with one module per job: reading the stack, checking trailers, rewriting a PKGBUILD, regenerating a package, deriving topic branches, computing dependency maps, and rendering catalog pages. Every module calls Git through one helper. Package directories under `~/aur` carry a `patch-stack.toml`; this documentation repository carries `catalog/<project>.toml` and generated snapshots and pages.

**Tech Stack:** Python 3.11+ standard library only (`tomllib`, `subprocess`, `fcntl`, `hashlib`, `argparse`, `dataclasses`), Git, jj (for `topics` only), `gh` (optional, for the open-PR guard), `makepkg --printsrcinfo`, pytest for tests.

**Spec:** `docs/superpowers/specs/2026-12-03-patch-stack-design.md` in `~/git/patches` (branch `patch-stack-design`).

## Global Constraints

- Python `requires-python = ">=3.11"`; no third-party runtime dependencies.
- No trailer is required. Patch name = `Patch-Name` trailer if present, else `re.sub(r"[^a-z0-9]+", "-", subject.lower()).strip("-")`. A `Patch-Name` value must match `[a-z0-9]+(-[a-z0-9]+)*`.
- Trailer cardinality: `Patch-Name`, `Patch-Depends`, `Patch-Kind`, `Patch-Source`, `Patch-Summary`, `Patch-Issues`, `Patch-Retire` at most one each; `Patch-Switch` repeatable as `<switch>: <effect>`.
- Universal checks: no `fixup!`/`squash!` subjects, no `Co-authored-by` or `Claude-Session` trailers (case-insensitive), no em dash (U+2014) in any `Patch-*` value, dependencies name earlier patches only, `refs/heads/topic/<name>` passes `git check-ref-format`, names unique.
- `Patch-Kind` is validated only when the package config sets `kinds`; then every commit needs one kind from that set, and upstream-bound patches (kind in `upstream-kinds`, or `Patch-Source` matching `#\d+`) must precede all local ones.
- Export: `git format-patch --no-signature --no-numbered --no-base --abbrev=8`.
- `_patch_base` is written as the 8-character base abbreviation.
- Checksums: real sums for local files, `SKIP` for VCS sources, in whichever of `b2sums`/`sha512sums`/`sha256sums` the PKGBUILD declares.
- `pkgver` modes: `keep` (default), `describe`, or a command run with the base SHA as `$1`.
- No write (patch files, refs, pushes) before every verification of that run passes.
- Commit message prose never reaches a published page: the catalog snapshot records only names, SHAs, trailer-derived fields and line pins.
- PKGBUILDs never depend on `patch-stack` being installed.
- Package config keys and defaults: `repo` (required), `branch = "patched/full-stack"`, `upstream = "origin/master"`, `fork-remote = "fork"`, `upstream-github` (optional), `kinds = []`, `upstream-kinds = []`, `pkgver = "keep"`, `topics = false`, `strict-apply = false`.

## Review Focus

1. A PKGBUILD whose patch entries are unquoted, differently indented, or close the array on the last patch line (wlroots: `        0013-....patch)`). Expected: other lines and comments are unchanged and the array stays valid bash. Test in Task 3.
2. The stack branch moving while `regen` runs. Expected: `regen` aborts with "stack moved during regeneration" and writes nothing. Test in Task 4, using a `pkgver` command that commits to the branch.
3. Two subjects that collapse to the same name (`Fix crash.` and `fix: crash`), or a subject with no ASCII letters or digits. Expected: `check` reports the collision or empty name and asks for a `Patch-Name`. Test in Task 1.
4. A package directory containing a file with the same name as a newly exported patch that the old PKGBUILD did not list. Expected: `regen --write` refuses to overwrite it unless the content is identical. Test in Task 4.
5. A catalog snapshot recorded before names became derivable (Gamescope's existing JSON). Expected: `catalog gamescope --check` reproduces the committed page byte for byte and does not rewrite the JSON. Test in Task 7 (golden test).

---

## File structure

`~/git/patch-stack/` (new):

| Path | Responsibility |
| --- | --- |
| `pyproject.toml` | setuptools build, console script `patch-stack = patch_stack.cli:main` |
| `TRAILERS.md` | trailer specification (the spec's "Trailer convention" section, as user documentation) |
| `README.md` | install, package config, workflow per subcommand |
| `src/patch_stack/git.py` | `git()`, `revision()`, `GitError` |
| `src/patch_stack/stack.py` | `Patch`, `read_stack()`, `derive_name()`, `closures()` |
| `src/patch_stack/config.py` | `PackageConfig`, `load_config()`, `ConfigError` |
| `src/patch_stack/check.py` | `check_stack()` |
| `src/patch_stack/pkgbuild.py` | pure text rewrites of a PKGBUILD, `pkgbuild_sources()` |
| `src/patch_stack/regen.py` | `plan_regen()`, `publish()` |
| `src/patch_stack/topics.py` | `derive_topics()` |
| `src/patch_stack/depmap.py` | `compute_depmap()`, `format_depmap()` |
| `src/patch_stack/catalog/book.py` | load and validate a catalog TOML and snapshot |
| `src/patch_stack/catalog/snapshot.py` | build and verify a snapshot from a fork checkout |
| `src/patch_stack/catalog/render.py` | render a project page |
| `src/patch_stack/cli.py` | argparse entry point, exit codes |
| `tests/conftest.py` | `make_repo` fixture factory (temporary Git repos with isolated config) |
| `tests/test_*.py` | one file per module |
| `tests/fixtures/gamescope/` | golden copies of the Gamescope catalog, snapshot and page |

Exit codes for every subcommand: 0 success, 1 "changes pending" (dry runs and `--check`), 2 error (message on stderr).

---

### Task 1: Repository, Git helper, stack reading and names

**Files:**
- Create: `~/git/patch-stack/pyproject.toml`, `src/patch_stack/__init__.py`, `src/patch_stack/git.py`, `src/patch_stack/stack.py`, `tests/conftest.py`, `tests/test_stack.py`, `.gitignore`

**Interfaces:**
- Produces:
  - `git(repo: Path, *args: str, input: str | bytes | None = None, env: dict | None = None, check: bool = True) -> str` (runs `git --no-replace-objects -C repo`, returns stdout text; raises `GitError(message)` with stderr on failure when `check`).
  - `revision(repo: Path, ref: str) -> str` (40-hex SHA of `ref^{commit}`).
  - `@dataclass(frozen=True) class Patch: sha: str; subject: str; body: str; trailers: dict[str, tuple[str, ...]]; name: str; name_derived: bool` with properties `depends -> tuple[str, ...]`, `kind -> str | None`, `source -> str | None`, `switches -> tuple[str, ...]`. Trailer keys are the part after `Patch-`, e.g. `"Name"`, `"Depends"`.
  - `derive_name(subject: str) -> str` (may return `""`).
  - `read_stack(repo: Path, base: str, tip: str) -> list[Patch]` in apply order; raises `StackError` if `base..tip` is not one linear chain starting at `base`.
  - `closures(patches: list[Patch]) -> dict[str, set[str]]` (each name's own name plus the transitive `depends`).
  - `class StackError(Exception)`.
  - `make_repo(tmp_path)` fixture returning a helper with `commit(subject, trailers: dict[str, str | list[str]] = {}, files: dict[str, str] = {}) -> str` and `path`.

- [ ] **Step 1: Initialize the repository** at `~/git/patch-stack` with `git init -b main`, the `pyproject.toml` (setuptools, `package-dir = {"" = "src"}`, console script), and `.gitignore` for `__pycache__/`, `*.egg-info/`, `build/`, `dist/`.
- [ ] **Step 2: Write failing tests** in `tests/test_stack.py`:

```python
def test_derive_name_examples():
    assert derive_name("scene: add wlr_scene_output_content_changed()") == "scene-add-wlr-scene-output-content-changed"
    assert derive_name("Fix crash.") == "fix-crash"
    assert derive_name("修正") == ""

def test_patch_name_trailer_overrides(make_repo):
    r = make_repo(); base = r.head()
    r.commit("tree: normalize wrappers", {"Patch-Name": "normalize-split-wrappers"})
    r.commit("move: keep split", {"Patch-Depends": "normalize-split-wrappers"})
    p = read_stack(r.path, base, "HEAD")
    assert [x.name for x in p] == ["normalize-split-wrappers", "move-keep-split"]
    assert p[1].depends == ("normalize-split-wrappers",)
    assert closures(p)["move-keep-split"] == {"move-keep-split", "normalize-split-wrappers"}

def test_switch_trailers_repeat_and_unfold(make_repo): ...
    # two Patch-Switch trailers, one folded across two lines -> both values, unfolded

def test_nonlinear_range_rejected(make_repo): ...
    # a merge commit inside base..tip -> StackError("one linear stack")
```

- [ ] **Step 3: Run** `pytest tests/test_stack.py -q`. Expected: fails on import.
- [ ] **Step 4: Implement** `git.py` and `stack.py`. Read commits with `git log --reverse --format=%H%x00%P%x00%s%x00%B%x00%(trailers:unfold,only)%x01 base..tip`, keeping only trailer lines whose key starts with `Patch-`. `make_repo` sets `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`, and fixed author and committer identities through `monkeypatch.setenv`.
- [ ] **Step 5: Run** `pytest -q`. Expected: all pass.
- [ ] **Step 6: Commit** `Add stack reading and patch name derivation`.

### Task 2: Package config and `check`

**Files:**
- Create: `src/patch_stack/config.py`, `src/patch_stack/check.py`, `src/patch_stack/cli.py`, `tests/test_config.py`, `tests/test_check.py`

**Interfaces:**
- Consumes: `read_stack`, `Patch`, `git`, `revision` (Task 1).
- Produces:
  - `@dataclass(frozen=True) class PackageConfig: package_dir: Path; repo: Path; branch: str; upstream: str; fork_remote: str; upstream_github: str | None; kinds: tuple[str, ...]; upstream_kinds: tuple[str, ...]; pkgver: str; topics: bool; strict_apply: bool`.
  - `load_config(package_dir: Path) -> PackageConfig` (reads `patch-stack.toml`, expands `~` in `repo`, raises `ConfigError` on an unknown key, a missing `repo`, or a wrong type).
  - `stack_range(config: PackageConfig) -> tuple[str, str]` returning `(base, tip)` with `base = merge-base(branch, upstream)`; raises `StackError` when the range is empty.
  - `upstream_bound(patch: Patch, config: PackageConfig) -> bool`.
  - `check_stack(patches: list[Patch], config: PackageConfig) -> list[str]` (one problem string per finding, prefixed with the patch name or `#<index>`).
  - `main(argv: list[str] | None = None) -> int` with subcommand `check [-C DIR]`.

- [ ] **Step 1: Write failing tests.** `test_config.py`: defaults match the Global Constraints, `~` expands, an unknown key raises `ConfigError("unknown key")`. `test_check.py`, one test per rule, each asserting a substring of the returned problem:
  - A stack with no trailers at all returns `[]`.
  - Collision between `Fix crash.` and `fix: crash` contains `"same name"` and `"Patch-Name"`.
  - An empty derived name contains `"Patch-Name"`.
  - A `Patch-Name` of `Bad_Name` contains `"invalid Patch-Name"`.
  - A forward or unknown `Patch-Depends` contains `"not an earlier patch"`.
  - Two `Patch-Kind` trailers contain `"more than one Patch-Kind"`.
  - A `fixup! x` subject contains `"unfolded fixup"`.
  - `Claude-Session:` and `co-authored-by:` trailers contain `"authorship or session trailer"`.
  - An em dash in `Patch-Summary` contains `"em dash"`.
  - A `Patch-Switch` without `": "` contains `"separator"`.
  - With `kinds=("fix","local")`: a missing kind contains `"expected one Patch-Kind"`, an unknown kind contains `"not one of"`, and with `upstream_kinds=("fix",)` a `fix` after a `local` contains `"follows local patch"`.
  - Without `kinds`, a `Patch-Kind: anything` returns `[]`.
  - A CLI test: `main(["check", "-C", pkg])` returns 0 on a valid fixture and 2 with problems on stderr for an invalid one.
- [ ] **Step 2: Run** `pytest tests/test_config.py tests/test_check.py -q`. Expected: fail.
- [ ] **Step 3: Implement** per the Global Constraints. The rules are a superset of `~/aur/gamescope-patched-git/patch_stack.py:check()`; read it for message wording.
- [ ] **Step 4: Run** `pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `Add package config and the check subcommand`.

### Task 3: PKGBUILD rewriting

**Files:**
- Create: `src/patch_stack/pkgbuild.py`, `tests/test_pkgbuild.py`, `tests/fixtures/pkgbuild/{gamescope,sway,wlroots}.PKGBUILD` (copies of the three current PKGBUILDs)

**Interfaces:**
- Produces:
  - `replace_patch_sources(text: str, patches: list[str]) -> str`: replaces every `source=()` line whose entry is a `NNNN-*.patch` file with the new list, at the position of the first old patch line. It keeps that line's indentation and quoting, keeps a trailing `)` if the last old patch line carried it, and leaves every other line untouched. It raises `ValueError` if `source=(` is not found exactly once or no patch lines exist.
  - `pkgbuild_sources(path: Path) -> list[str]`: evaluates `bash -c 'source "$1"; printf "%s\0" "${source[@]}"' _ PATH` in the PKGBUILD's directory.
  - `replace_checksums(text: str, sources: list[str], package_dir: Path, patch_dir: Path) -> str`: finds exactly one of `b2sums`, `sha512sums`, `sha256sums`, `md5sums` arrays, writes `SKIP` for VCS entries (`::` with a `git+`/`hg+`/`svn+` URL or any `://`) and the matching `hashlib` digest of the local file otherwise (patch files read from `patch_dir`, others from `package_dir`). The array is written one entry per line, using the indentation of the source array's patch lines.
  - `set_assignment(text: str, name: str, value: str) -> str`: replaces exactly one `^name=` line; raises `ValueError` otherwise.
  - `get_assignment(text: str, name: str) -> str`.

- [ ] **Step 1: Write failing tests.** For each of the three fixtures, call `replace_patch_sources` with a two-patch list:
  - The result passes `bash -n`.
  - Sourcing it yields the non-patch entries unchanged followed by the two patches, in the original order position.
  - Every line outside `source=()` and the checksum array is byte-identical (compare `difflib` opcodes).
  - Checksum test: with temporary files, `b2sums` gets `SKIP` for `git+https://...` and `hashlib.blake2b(data).hexdigest()` for files, and `sha512sums` uses `sha512`.
  - `set_assignment(text, "_patch_base", "abcd1234")` on a text with two matches raises `ValueError`.
- [ ] **Step 2: Run** `pytest tests/test_pkgbuild.py -q`. Expected: fail.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `Add PKGBUILD source and checksum rewriting`.

### Task 4: `regen`

**Files:**
- Create: `src/patch_stack/regen.py`, `tests/test_regen.py`
- Modify: `src/patch_stack/cli.py` (add `regen [-C DIR] [--write]`)

**Interfaces:**
- Consumes: `load_config`, `stack_range`, `check_stack`, `read_stack` (Tasks 1 and 2); everything in `pkgbuild.py` (Task 3).
- Produces:
  - `@dataclass class RegenPlan: base: str; tip: str; stage: Path; files: dict[str, bytes]; removed: list[str]; changed: list[str]; warnings: list[str]`. `files` holds every output file name (patches, `PKGBUILD`, `.SRCINFO`) mapped to its content; `changed` lists names whose content differs from the package directory or that are new; `removed` lists old patch files to delete.
  - `plan_regen(config: PackageConfig, stage: Path) -> RegenPlan`. Raises `RegenError` on any failed verification.
  - `publish(plan: RegenPlan, package_dir: Path) -> None`. Takes `fcntl.flock` on the package directory, backs up the old files under `stage/previous`, renames staged files into place, deletes `removed`, and restores the backups on any exception.
  - `compute_pkgver(config: PackageConfig, base: str, old: str) -> str` for `keep` / `describe` / command.

`plan_regen` runs these steps in order, raising `RegenError` at the first failure:

1. `check_stack`.
2. A warning when `repo/.jj` exists and `jj st` reports changes, or when `jj st` fails.
3. `git clone -q --shared --no-checkout repo stage/repo`.
4. `format-patch` per the Global Constraints into `stage/out`.
5. Replay onto `base` with a temporary `GIT_INDEX_FILE`: `read-tree base`, then `apply --cached` each patch, then `write-tree`. The result must equal `tip^{tree}`, else "export does not reproduce the branch tree".
6. Replay onto `config.upstream`. On failure, raise if `strict_apply`, else warn "does not strict-apply to <upstream>".
7. Rewrite the PKGBUILD in `stage/out`, with symlinks there to every non-patch file in the package directory:
   - Replace the patch sources.
   - Set `_patch_base` to `base[:8]` when the assignment exists.
   - Set `pkgver` from `compute_pkgver`. If it changed, set `pkgrel=1`; otherwise warn when any patch changed.
   - Replace the checksums.
   - Check the result with `bash -n`.
8. `makepkg --printsrcinfo` with `PKGDEST`/`SRCDEST` set to the stage directory. Empty output is an error.
9. Raise "stack moved during regeneration" if `revision(repo, branch) != tip`.
10. Compute `removed` from the patch files the old PKGBUILD listed that are absent now. A new patch name that exists in the package directory, was not listed before, and has different content is an error: "would overwrite a file outside the prior series".

`describe` computes `re.sub(r"([^-]*-g)", r"r\1", git describe --long --tags base, count=1).replace("-", ".")`. A command `pkgver` runs through `bash -c "$cmd" _ BASE` in the package directory, and its stripped stdout must be non-empty.

- [ ] **Step 1: Write failing tests** with a fixture upstream repo, a stack branch, and a package directory holding a minimal PKGBUILD (`source=("x::git+file:///dev/null" '0001-old.patch')`, `b2sums=('SKIP' 'SKIP')`, `_patch_base=00000000`, `pkgver=1`, `pkgrel=3`, `prepare() { :; }`):
  - `test_dry_run_reports_changes`: `main(["regen","-C",pkg])` returns 1; the package directory is unchanged.
  - `test_write_then_clean`: after `--write`, the patches exist, `0001-old.patch` is gone (it was listed), `_patch_base` equals `base[:8]`, and a second dry run returns 0.
  - `test_unnumbered_subjects`: every written patch's `Subject:` starts with `[PATCH] `.
  - `test_upstream_replay`: upstream gains a conflicting commit. The dry run returns 1 with a warning when `strict-apply = false`, and returns 2 with no writes when it is `true`.
  - `test_branch_moves` (Review Focus 2): `pkgver = "git -C REPO commit -q --allow-empty -m x >&2; echo 2"`, and `--write` returns 2 with "stack moved" while the package directory is unchanged.
  - `test_refuses_unlisted_overwrite` (Review Focus 4).
  - `test_describe_pkgver`: tag `1.0` on base; `pkgver = "describe"` yields `1.0.r0.g<abbrev>` and `pkgrel=1`.
  - `test_publish_rollback`: monkeypatch `Path.replace` to raise on the second call; the original files are restored.
- [ ] **Step 2: Run** `pytest tests/test_regen.py -q`. Expected: fail.
- [ ] **Step 3: Implement.** Read `~/aur/wlroots-patched-git/regen-patches.py` (`publish`, `replay`) and `~/aur/gamescope-patched-git/regen-patches.sh` for the behaviors being merged.
- [ ] **Step 4: Run** `pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `Add the regen subcommand`.

### Task 5: `topics`

**Files:**
- Create: `src/patch_stack/topics.py`, `tests/test_topics.py`
- Modify: `src/patch_stack/cli.py` (add `topics [-C DIR] [--no-push] [NAME ...]`)

**Interfaces:**
- Consumes: `load_config`, `stack_range`, `check_stack`, `read_stack`, `closures`.
- Produces: `derive_topics(config: PackageConfig, names: list[str], push: bool) -> TopicReport` with `@dataclass class TopicReport: derived: list[str]; changed: list[str]; pruned: list[str]; kept_open_pr: list[str]`.

Behavior: port `~/aur/sway-patched-git/derive-topics.sh` (read it in full) with these changes:

- Raise if `config.topics` is false or `repo/.jj` is missing.
- Topic commit messages drop every `Patch-*` trailer line and its continuation lines.
- An unknown name in `names` is an error.
- Pruning runs only when `names` is empty. Deleting a remote topic requires `push` and `config.upstream_github`; the open-PR list comes from `gh pr list --repo R --author @me --state open --json headRefName -q '.[].headRefName'`, and a `gh` failure aborts pruning. Without `upstream_github`, stale remote topics are reported and kept.
- All ref writes happen in one `git update-ref --stdin` transaction that also verifies the branch ref, followed by `jj git import`, before any push.

- [ ] **Step 1: Write failing tests** with a jj colocated fixture (`jj git init --colocate`, `JJ_USER`/`JJ_EMAIL` set) and a bare repo as the fork remote:
  - `test_topic_closure`: with `a`, `b` (`Patch-Depends: a`) and `c`, `topic/b` contains `a` then `b` on base, and the topic messages have no `Patch-` lines.
  - `test_unchanged_topic_not_repushed`: a second run reports `changed == []`.
  - `test_wrong_dependency_fails`: `b` touches a line `a` adds but declares no dependency. The run returns 2 with "does not strict-apply", and no `topic/*` ref was created.
  - `test_prune_without_github_keeps_remote`: drop `c` from the stack; local `topic/c` is deleted and the remote `topic/c` stays.
  - `test_no_push`: the remote has no topic refs after `--no-push`.
  - `test_requires_topics_enabled`: `topics = false` returns 2.
- [ ] **Step 2: Run** `pytest tests/test_topics.py -q`. Expected: fail.
- [ ] **Step 3: Implement.** Work in a temporary detached worktree, preserve author name, email and date per commit, and keep the history-receipt comparison from the shell script.
- [ ] **Step 4: Run** `pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `Add the topics subcommand`.

### Task 6: `depmap`

**Files:**
- Create: `src/patch_stack/depmap.py`, `tests/test_depmap.py`
- Modify: `src/patch_stack/cli.py` (add `depmap [-C DIR] [--semantic]`)

**Interfaces:**
- Produces: `compute_depmap(config: PackageConfig, semantic: bool) -> list[DepRow]` with `@dataclass class DepRow: name: str; minimal: list[str]; declared: list[str]; upstream_bound: bool | None; flags: list[str]; identifiers: list[tuple[str, list[str]]]`, and `format_depmap(rows: list[DepRow]) -> str`.

Port `~/aur/gamescope-patched-git/depmap.py` with these changes:

- Names come from `read_stack`.
- `upstream_bound` is `None` and no tier flags are produced unless `config.kinds` is set.
- `--semantic` collects base identifiers with `git grep -I -o -h -E '[A-Za-z_][A-Za-z0-9_]{6,}' BASE` over the whole tree instead of Gamescope's directories.

- [ ] **Step 1: Write failing tests**:
  - `test_minimal_dependency`: `b` edits a line `a` adds, `c` is independent, and the minimal sets are `[]`, `["a"]`, `[]`.
  - `test_declared_shown`: a declared `Patch-Depends` that differs from the minimal set appears in `format_depmap` output as `(declared: ...)`.
  - `test_no_tiers_without_kinds`: no `ORDER:` flag appears without `kinds`.
- [ ] **Step 2: Run.** Expected: fail.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `Add the depmap subcommand`.

### Task 7: Catalog model and renderer

**Files:**
- Create: `src/patch_stack/catalog/__init__.py`, `catalog/book.py`, `catalog/render.py`, `tests/test_catalog_render.py`, `tests/fixtures/gamescope/{gamescope.toml,gamescope-stack.json,gamescope.md}`
- Modify: `src/patch_stack/cli.py` (add `catalog PROJECT [--root DIR] [--check | --write] [--previous PAGE]`; `--root` defaults to the current directory)

**Interfaces:**
- Produces:
  - `load_book(root: Path, project: str) -> dict` (parsed `catalog/<project>.toml`).
  - `load_snapshot(root: Path, project: str) -> dict | None`.
  - `previous_names(root: Path, project: str, snapshot: dict | None, extra_page: Path | None) -> set[str]`.
  - `validate(snapshot: dict, book: dict, previous: set[str]) -> None` (raises `ValueError`).
  - `render(snapshot: dict, book: dict) -> str`.
  - Paths: `catalog/<project>.toml`, `catalog/<project>-stack.json`, `projects/<project>.md` under `root`.

Port `validate`, `render` and the offline part of `main` from `~/git/patches/tools/render-gamescope.py`, parameterized by a required `[project]` table:

| Key | Required | Use |
| --- | --- | --- |
| `title` | yes | `# {title}` |
| `intro` | yes | paragraph after the title |
| `fork` | yes | commit, blob, tree and topic links; `git ls-remote` target |
| `upstream-commit` | yes | template with `{sha}` for the "Upstream base" link |
| `switch-categories` | no | ordered list of `{title, prefix = str \| [str], replace-first-equals = bool}`; first prefix match wins; an entry without `prefix` matches everything. Default: one category titled "Settings". |
| `anchors` | no | table of legacy anchor lists keyed by `title`, `topics`, `switches`, rendered before the matching heading |
| `source-note` | no | paragraph after `## Source` |

Changes from `render-gamescope.py`:

- Patch entries accept `aliases`. Each alias renders as an anchor before the entry anchor and joins the duplicate and reserved-name checks.
- Sections accept an optional `summary`, rendered after `## {title}`.
- `source` defaults to `"commit"`.
- With no `[section.*]` and no `[group.*]`, the page renders `## Patches` with entries in stack order and no "Patch topics" table, and the prerequisite table renders once without `<details>`.
- `## Reference` renders only when it would contain switches, prerequisites or retired patches, and each subsection renders only when non-empty.
- The `kind` field is not validated by the catalog.
- The reserved-name set is the structural anchors in use plus everything under `[project].anchors`.

Port the Gamescope catalog into `tests/fixtures/gamescope/gamescope.toml` by adding:

```toml
[project]
title = "Gamescope"
intro = "Gamescope is Valve's game compositor. In nested Wayland mode, a game presents frames to Gamescope, and Gamescope presents them in a window managed by the host desktop."
fork = "https://github.com/KogasaPls/gamescope"
upstream-commit = "https://github.com/ValveSoftware/gamescope/commit/{sha}"
switch-categories = [
  { title = "Launch options", prefix = "-" },
  { title = "Environment variables", prefix = ["GAMESCOPE_", "gamescope_"] },
  { title = "Console variables", replace-first-equals = true },
]
anchors = { title = ["patches-in-this-fork"], topics = ["index", "bug-fixes"], switches = ["new-options"] }
```

Copy `catalog/gamescope-stack.json` and `projects/gamescope.md` unchanged from `~/git/patches`.

- [ ] **Step 1: Write failing tests**:
  - `test_gamescope_golden` (Review Focus 5): `render(load_snapshot(...), load_book(...))` equals the fixture page byte for byte.
  - `test_flat_minimal_project`: a book with only `[project]` and two `[patch.*]` entries holding `title` and `summary`, plus a snapshot without `kind`, renders `## Patches`, no `## Patch topics`, and no `## Reference`.
  - `test_patch_alias_anchor`: an alias renders `<a name="old"></a><a name="new"></a>` before the entry, and an alias equal to another patch name raises `ValueError`.
  - `test_section_summary`.
  - `test_removed_name_needs_retired`: a previous page anchor absent from the snapshot raises "preserve removed anchors".
  - CLI: `catalog gamescope --root FIXTURE_ROOT --check` returns 0, and returns 1 after one byte of the page changes.
- [ ] **Step 2: Run.** Expected: fail.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `Add the catalog renderer`.

### Task 8: Catalog snapshots from a fork

**Files:**
- Create: `src/patch_stack/catalog/snapshot.py`, `tests/test_catalog_snapshot.py`
- Modify: `src/patch_stack/cli.py` (add `--source REPO`, `--refresh BASE TIP` to `catalog`)

**Interfaces:**
- Consumes: `read_stack` (Task 1), `validate`, `render` (Task 7).
- Produces:
  - `build_snapshot(repo: Path, base: str, tip: str, book: dict, previous: set[str], topics: dict[str, str]) -> dict`.
  - `public_pins(repo: Path, tip: str, book: dict, ls_remote: Callable[[str, list[str]], str] = run_ls_remote) -> dict[str, str]`.
  - `verify_topic(repo, base, topic, rows, name) -> None`.

Port these from `render-gamescope.py`, keeping the `git patch-id --stable` comparison:

- Rows come from `read_stack`. A row is `{"name", "commit"}` plus `"kind"` only when `Patch-Kind` exists, `"depends"` when `Patch-Depends` exists, and `"switches"` (flag parts only) when `Patch-Switch` exists.
- Subjects and bodies never enter the snapshot.
- `ls_remote` is injectable so tests use a local bare repo.
- Refresh prints the `git range-diff` command when the snapshot changes.

- [ ] **Step 1: Write failing tests**:
  - `test_snapshot_rows_have_no_prose`: the snapshot's JSON text contains no subject words.
  - `test_refresh_rejects_unpublished_tip`: the fake `ls_remote` returns another SHA, and the call raises "not the published".
  - `test_topic_mismatch`: a topic with an extra commit raises "standalone topic differs".
  - `test_symbol_line_pin`: a `source` file with a `symbol` records the matching line number, and two matches raise "review the source location".
- [ ] **Step 2: Run.** Expected: fail.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `Add catalog snapshot refresh and verification`.

### Task 9: Documentation and installation

**Files:**
- Create: `~/git/patch-stack/TRAILERS.md`, `~/git/patch-stack/README.md`, `~/aur/patch-stack-git/PKGBUILD`, `~/aur/patch-stack-git/.gitignore`
- Move: `~/git/patches/docs/superpowers/{specs,plans}/2026-12-03-*` to `~/git/patch-stack/docs/` (then delete the `patch-stack-design` branch in `~/git/patches` after Task 13 merges what remains)

- [ ] **Step 1: Write `TRAILERS.md`** from the spec's trailer section and `README.md`, which covers the package config keys and defaults, each subcommand with its exit codes, and the rebase-to-catalog workflow.
- [ ] **Step 2: Write the PKGBUILD.** Follow the `installing-arch-packages` skill. Use `source=("patch-stack::git+file://$HOME/git/patch-stack")`, a `pkgver()` from `git describe` or the rev count, `makedepends=(python-build python-installer python-setuptools python-wheel)`, `depends=(python git)`, `optdepends=(jj github-cli pacman)`, and `check()` running `pytest`.
- [ ] **Step 3: Build and install.** Build through the skill's normal makepkg/paru entry point. If installation needs `sudo`, ask the user to run the install command with the `!` prefix.
- [ ] **Step 4: Verify.** `patch-stack --help` lists `check regen topics depmap catalog`.
- [ ] **Step 5: Commit** in both repositories.

### Task 10: Migrate Gamescope

**Files:**
- Create: `~/aur/gamescope-patched-git/patch-stack.toml`
- Delete: `~/aur/gamescope-patched-git/{regen-patches.sh,derive-topics.sh,patch_stack.py,depmap.py,render-patch-doc.py,docs/fork/PATCHES-intro.md,test/patch-maintenance.sh}`
- Modify: PKGBUILD comments and `prepare()` error text that name the old scripts; any other file `grep -rln 'regen-patches\|derive-topics\|patch_stack\|depmap\|render-patch-doc'` finds
- Modify (`~/git/patches`): `catalog/gamescope.toml` (add `[project]` from Task 7), delete `tools/render-gamescope.py`

`patch-stack.toml`:

```toml
repo = "~/git/gamescope"
upstream-github = "ValveSoftware/gamescope"
kinds = ["nested", "compat", "feature", "fix", "build"]
upstream-kinds = ["fix", "build"]
pkgver = "describe"
topics = true
```

- [ ] **Step 1:** `patch-stack check` in the package directory. Expected: exit 0.
- [ ] **Step 2:** `patch-stack regen`. Expected: exit 1. Inspect the stage diff. Patch files may differ only in the `Subject:` prefix, `index` line hash abbreviations, and the absence of `base-commit`. PKGBUILD may differ only in the `b2sums` entries, plus `pkgver`/`_patch_base` if the stack moved since the last regeneration. Any other difference is a bug in Tasks 3 and 4.
- [ ] **Step 3:** `patch-stack regen --write`, then `makepkg --printsrcinfo | diff - .SRCINFO`. Expected: no output.
- [ ] **Step 4:** `patch-stack topics --no-push`. Expected: every topic reported unchanged (`changed` empty, compared with the fork).
- [ ] **Step 5:** Delete the old scripts, update the references, and commit in `~/aur/gamescope-patched-git`: `Use patch-stack for regeneration and topics`.
- [ ] **Step 6:** In `~/git/patches`, run `patch-stack catalog gamescope --check`. Expected: exit 0. Clone the fork bare as described in `catalog/README.md`, then run `patch-stack catalog gamescope --source "$source_repo" --check`. Expected: exit 0.
- [ ] **Step 7:** Delete `tools/render-gamescope.py` and commit: `Render the Gamescope catalog with patch-stack`.

### Task 11: Migrate Sway

**Files:**
- Create: `~/aur/sway-patched-git/patch-stack.toml`, `~/aur/sway-patched-git/pkgver.sh`
- Delete: `~/aur/sway-patched-git/{regen-patches.sh,derive-topics.sh,patch_stack.py,test/stack-tools.sh}`, references to them
- Create (`~/git/patches`): `catalog/sway.toml`, `catalog/sway-stack.json`
- Modify (`~/git/patches`): `projects/sway.md` (generated)

`patch-stack.toml`:

```toml
repo = "~/git/sway"
upstream-github = "swaywm/sway"
pkgver = "./pkgver.sh"
topics = true
```

`pkgver.sh BASE` prints the Sway version from `git show BASE:meson.build`, the rev count, the abbreviated hash, and the `.wlr` suffix copied from the current PKGBUILD `pkgver`, exactly as lines 155-163 of the current `regen-patches.sh` compute them.

- [ ] **Step 1:** `check`, then `regen`. Inspect the diff as in Task 10 step 2: checksums keep `sha512sums` and real sums, and `pkgver` is unchanged. Then `regen --write`.
- [ ] **Step 2:** Compare local `patched/full-stack` with `git ls-remote fork refs/heads/patched/full-stack`. If they differ, push with `jj git push --remote fork --bookmark patched/full-stack`.
- [ ] **Step 3:** `patch-stack topics`, which pushes changed topics.
- [ ] **Step 4:** Delete the old scripts and commit in `~/aur/sway-patched-git`.
- [ ] **Step 5:** Write `catalog/sway.toml` from `projects/sway.md`:
  - `[project]`: the page intro, fork `https://github.com/KogasaPls/sway`, `upstream-commit = "https://github.com/swaywm/sway/commit/{sha}"`, and `source-note = "Each topic/* branch linked above includes any other Sway patches its change requires."`
  - Sections and groups: `layout` with groups `splits-and-tiling` and `moves-and-swaps`; `focus-and-input` as a single group with the layer-shell paragraph as its summary; `adaptive-sync` as a single group.
  - Each existing entry's title and summary, verbatim, with `topic = true` on every patch.
  - Entries for `commit-timing`, `fullscreen-transaction-damage` and `fullscreen-output-scale`, written from their commit diffs in the page's style. List them for the user to review.
- [ ] **Step 6:** Save the hand-written page to the scratchpad, run the bare-clone refresh from `catalog/README.md` with `--refresh BASE TIP --previous <saved page>`, and then run `--write`.
- [ ] **Step 7:** `python3 tools/check-links.py`. Expected: "Local documentation links resolve." Then commit: `Generate the Sway catalog with patch-stack`.

### Task 12: Migrate wlroots

**Files:**
- Modify (`~/git/wlroots`): commit messages of the 13 stack commits
- Create: `~/aur/wlroots-patched-git/patch-stack.toml`
- Delete: `~/aur/wlroots-patched-git/regen-patches.py`; update `PATCHES.md`, `VERIFICATION.md` and PKGBUILD comments that name it
- Create (`~/git/patches`): `catalog/wlroots.toml`, `catalog/wlroots-stack.json`; Modify: `projects/wlroots.md` (generated)

Names by current subject:

| Subject | Patch-Name |
| --- | --- |
| `util/env: support a caller-specified boolean default` | `environment-flag-defaults` |
| `linux-drm-syncobj-v1: keep committed points on protocol object destruction` | `committed-sync-points` |
| `types: defer explicit acquires with their surface transactions` | `explicit-buffer-acquires` |
| `compositor: defer DMA-BUF attachments on outstanding implicit fences` | `implicit-buffer-acquires` |
| `compositor: ignore the renderer's own fences on implicit attachments` | `renderer-owned-fences` |
| `scene: add wlr_scene_output_content_changed()` | `scene-content-changes` |
| `backend/drm: don't re-disable a disabled cursor plane` | `disabled-cursor-plane` |
| `scene: update outputs on image description commits` | `output-image-description` |
| `util: add helper to get time in nanoseconds.` | `monotonic-nanoseconds` |
| `commit-timing-v1: hold timestamped commits until their target` | `timed-surface-commits` |
| `commit-timing-v1: add scene implementation` | `timer-primary-output` |
| `cursor: draw surface cursors at their buffer size when already scaled` | `prescaled-cursor-buffer` |
| `scene: keep fractional damage within the affected output and buffer` | `fractional-damage-bounds` |

- [ ] **Step 1:** Write `patch-stack.toml`:

  ```toml
  repo = "~/git/wlroots"
  strict-apply = true
  ```

  Record `old=$(git -C ~/git/wlroots rev-parse patched/full-stack)`.
- [ ] **Step 2:** Rebase `patched/full-stack` onto its own base with `git rebase --exec` running a script from the scratchpad. The script looks up `git log -1 --format=%s` in the table above and runs `git commit --amend --no-edit --no-verify --trailer "Patch-Name: NAME"`.
- [ ] **Step 3:** Run `patch-stack depmap` and add `Patch-Depends` to each commit whose minimal set is non-empty, the same way.
- [ ] **Step 4: Verify.** `git diff "$old" patched/full-stack` is empty. `git range-diff` shows only message changes. `patch-stack check` exits 0.
- [ ] **Step 5:** `git push --force-with-lease=patched/full-stack:$old fork patched/full-stack`.
- [ ] **Step 6:** `patch-stack regen`. Inspect: patches differ only in messages and subjects; `b2sums` updates; `pkgver` is unchanged. Then `--write`, delete `regen-patches.py`, update the references, and commit in `~/aur/wlroots-patched-git`.
- [ ] **Step 7:** Write `catalog/wlroots.toml`:
  - `[project]`: the page intro, fork `https://github.com/KogasaPls/wlroots`, `upstream-commit = "https://gitlab.freedesktop.org/wlroots/wlroots/-/commit/{sha}"`.
  - Section `frame-scheduling`: its paragraph as the section `summary`, and groups `buffer-synchronization` and `commit-timing`.
  - Section `output-updates`: groups `scene-updates` and `hardware-cursors`.
  - Entries verbatim from the page.
- [ ] **Step 8:** Refresh from a bare clone of the fork with `--previous` set to a saved copy of the hand-written page, then `--write`, `check-links.py`, and commit: `Generate the wlroots catalog with patch-stack`.

### Task 13: One refresh procedure in the documentation repository

**Files:**
- Modify (`~/git/patches`): `CONTRIBUTING.md`, `catalog/README.md`

- [ ] **Step 1:** Rewrite `catalog/README.md` as "Refreshing a project catalog", parameterized by `PROJECT`, `FORK_URL` and `UPSTREAM_URL`. Cover the `[project]` keys, the entry format table with the new `aliases` on patches and `summary` on sections, and the minimal flat catalog.
- [ ] **Step 2:** Update `CONTRIBUTING.md` so the layout table says `catalog/` generates every page under `projects/`. The links paragraph should say every entry links to a pinned revision and refresh happens through `patch-stack catalog`.
- [ ] **Step 3:** For each of the three projects, `patch-stack catalog PROJECT --check` exits 0, and `python3 tools/check-links.py` passes.
- [ ] **Step 4:** Commit, then merge `patch-stack-design` into `main` after removing `docs/superpowers/` (moved in Task 9). Pushing `main` waits for the user to ask.

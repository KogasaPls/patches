# Agent instructions

This repository is the public documentation for downstream patch stacks on Gamescope, Sway, and wlroots. The patched source lives in separate forks (`KogasaPls/<project>`, branch `patched/full-stack`); this repository holds only Markdown, catalog data, and a link checker. Nothing here is compiled.

## Catalog pipeline

Each project page is rendered from two inputs by `patch-stack catalog`, an external tool installed from the `patch-stack-git` package (it is not in this repository):

| File | Role | How to change it |
| --- | --- | --- |
| `catalog/PROJECT.toml` | Editorial catalog: sections, groups, and one `[patch.<name>]` entry per patch with its title, summary, type, and provenance. | Edit by hand. |
| `catalog/PROJECT-stack.json` | Git snapshot: upstream base, stack tip, patch commits in application order, dependencies, and pinned topic commits. | Written by `patch-stack catalog PROJECT --source REPO --refresh BASE TIP --write`. |
| `projects/PROJECT.md` | Generated page. Patch numbers, source links, and "Requires patch N" text come from the snapshot. | Regenerate with `--write`; a hand edit is overwritten on the next render and fails `--check`. |

`README.md`, `CONTRIBUTING.md`, `catalog/README.md`, and `features/*.md` are written by hand.

The `[patch.<name>]` key is also the HTML anchor on the generated page, and other pages and external sites link to those anchors. When an entry is renamed, moved, or retired, keep the old fragment resolving with `aliases` or a `[retired.<name>]` table.

## Commands

```sh
just check                    # run every check on all tracked files
just render PROJECT           # print the rendered page to stdout
just write PROJECT            # write projects/PROJECT.md
just refresh PROJECT          # diff the page against the fork's published stack
just refresh-write PROJECT    # rewrite the snapshot and page from the published stack
just setup                    # install the Git hooks in a new clone
```

`PROJECT` is `gamescope`, `sway`, or `wlroots`. The checks are listed in `.pre-commit-config.yaml` and run as Git hooks on every commit: each page matches its inputs, local links and anchors resolve, `typos` passes, and `markdownlint-cli2` passes on the hand-written Markdown (it skips the generated `projects/*.md`). Before committing, `just check` passes.

## Where the rules are

- Read `catalog/README.md` before editing a TOML catalog or refreshing a snapshot. It defines every table and field, the Fix / Feature / Change classification, the provenance labels for `relations`, and the full refresh procedure against the published fork.
- Read `CONTRIBUTING.md` before adding a project, a cross-project dependency (`requires-project`), or a guide in `features/`.

## Public content

The repository is public. Use published repository URLs and generic placeholders in examples, and point `source` at a reviewed file path when a commit message describes private local setup.

## Commits

Messages follow [Conventional Commits](https://www.conventionalcommits.org/). The `commit-msg` hook runs commitlint with the unmodified `@commitlint/config-conventional` rules (`.commitlintrc.yaml`), and those rules decide the form: `type(scope): subject`, a header of at most 100 characters, a subject with no trailing period, and body lines of at most 100 characters. This section covers the choices commitlint cannot check.

- **Type**: choose by the commit's primary purpose. Use `docs` for catalog data and any Markdown, `feat` or `fix` for the behaviour of `tools/` scripts and `justfile` recipes, `build` for hook and linter configuration, and `chore` for other repository settings.
- **Scope**: the lower-case project name (`gamescope`, `sway`, `wlroots`) when the commit changes one project's catalog or page. Omit the scope otherwise.
- **Subject**: start with a lower-case imperative verb; commitlint rejects a subject that starts with a capital, including a name such as "PipeWire" or "HDR". State the result a reader of the published pages gets, or the stack range a snapshot now pins. Write `docs(gamescope): refresh the catalog for the 57-patch stack on 3.17.1` or `docs(gamescope): explain PipeWire capture pacing and recording limits`, in place of the editing activity (`docs: update gamescope.toml`).
- **Body**: optional. Add one short paragraph, after a blank line, when the subject cannot hold the reason for the change or the entries a refresh added and retired.
- **Contents**: one logical change per commit. A change to `catalog/PROJECT.toml` or `catalog/PROJECT-stack.json` goes in the same commit as the regenerated `projects/PROJECT.md`; the `pre-commit` hook rejects a commit where they differ.

## Agent skills

### Issue tracker

Issues and specs are local markdown files under `.scratch/<feature-slug>/`, which Git ignores. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default triage roles (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) are recorded as the `Status:` line of each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

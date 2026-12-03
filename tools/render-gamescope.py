#!/usr/bin/env python3
"""Preview, check or refresh the Gamescope patch catalog using Python 3.11+."""

import argparse
import json
import re
import subprocess
import sys
import tomllib
from functools import cache
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
EDITORIAL = ROOT / "catalog/gamescope.toml"
SNAPSHOT = ROOT / "catalog/gamescope-stack.json"
PAGE = ROOT / "projects/gamescope.md"
FORK = "https://github.com/KogasaPls/gamescope"
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SHA = re.compile(r"[0-9a-f]{40}")
KINDS = {"nested", "compat", "feature", "fix", "build"}


def git(repo, *args):
    return subprocess.run(
        ["git", "--no-replace-objects", "-C", repo, *args], check=True, capture_output=True, text=True
    ).stdout


def revision(repo, ref):
    sha = git(repo, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}").strip()
    if not SHA.fullmatch(sha):
        raise ValueError(f"invalid revision {ref!r}")
    return sha


def read_range(repo, base, tip):
    # Let Git unfold trailers. Select fields explicitly so commit prose never enters the export.
    fmt = "%H%x00%P%x00%(trailers:unfold,only)%x01"
    history = git(repo, "log", "--reverse", f"--format={fmt}", f"{base}..{tip}")
    previous = base
    rows = []
    for entry in history.split("\x01"):
        if not entry.strip():
            continue
        sha, parents, trailer_text = entry.lstrip("\n").split("\x00", 2)
        if parents != previous:
            raise ValueError("the selected range must be one linear stack starting at the base")
        previous = sha
        fields = {}
        for line in trailer_text.splitlines():
            key, _, value = line.partition(": ")
            fields.setdefault(key, []).append(value.strip())
        for key in ("Patch-Name", "Patch-Kind"):
            if len(fields.get(key, [])) != 1:
                raise ValueError(f"{sha[:10]} needs one {key}")
        name = fields["Patch-Name"][0]
        row = {"name": name, "commit": sha, "kind": fields["Patch-Kind"][0]}
        if "Patch-Depends" in fields:
            if len(fields["Patch-Depends"]) != 1:
                raise ValueError(f"{name} needs one Patch-Depends list")
            row["depends"] = [s.strip() for s in fields["Patch-Depends"][0].split(",")]
        if "Patch-Switch" in fields:
            row["switches"] = []
            for value in fields["Patch-Switch"]:
                flag, sep, _ = value.partition(": ")
                if not sep:
                    raise ValueError(f"{name} has a Patch-Switch without a description")
                row["switches"].append(flag)
        rows.append(row)
    if previous != tip:
        raise ValueError("the selected tip does not descend from the base")
    return rows


def validate(snapshot, book, previous_names):
    patches, retired = book["patch"], book.get("retired", {})
    groups = book["group"]
    sections = book["section"]
    ordered_groups = [slug for section in sections.values() for slug in section["groups"]]
    if sorted(ordered_groups) != sorted(groups):
        raise ValueError("each patch group must appear in exactly one section")
    for slug, section in sections.items():
        if not section["groups"] or not section["description"] or not section["title"]:
            raise ValueError(f"{slug} needs a title, description and patch groups")
        if slug in groups and section["groups"] != [slug]:
            raise ValueError(f"section {slug} would duplicate a group anchor")
    for key in ("base", "tip"):
        if not SHA.fullmatch(snapshot[key]):
            raise ValueError(f"invalid snapshot {key}")
    names = {row["name"] for row in snapshot["patches"]}
    removed = previous_names - names - retired.keys()
    if removed:
        raise ValueError("preserve removed anchors under [retired.NAME]: " + ", ".join(sorted(removed)))
    if missing := names - patches.keys():
        raise ValueError("add reviewed patch entries for " + ", ".join(sorted(missing)))
    if stale := patches.keys() - names:
        raise ValueError("move absent patch entries to [retired.NAME]: " + ", ".join(sorted(stale)))
    if retired.keys() & names:
        raise ValueError("an active patch also appears under [retired]")
    aliases = [alias for topic in (*sections.values(), *groups.values()) for alias in topic.get("aliases", [])]
    if any(not NAME.fullmatch(alias) for alias in aliases):
        raise ValueError("each legacy alias must be a lowercase slug")
    reserved = {*groups, *sections, "patches-in-this-fork", "index", "bug-fixes",
                "patch-topics", "reference", "source", "new-options", "runtime-switches",
                "source-patch-prerequisites", "retired-patches"}
    if len(aliases) != len(set(aliases)) or reserved.intersection(aliases):
        raise ValueError("a legacy anchor duplicates another heading or alias")
    reserved.update(aliases)
    if reserved & (names | retired.keys()):
        raise ValueError("a patch name collides with a section anchor")
    for name, entry in retired.items():
        if not NAME.fullmatch(name) or not entry.get("summary"):
            raise ValueError(f"retired entry {name} needs a public name and an explanation")
        if "replacement" in entry and entry["replacement"] not in names:
            raise ValueError(f"{name} needs an active replacement")
    seen = set()
    for row in snapshot["patches"]:
        name = row["name"]
        entry = patches[name]
        if not NAME.fullmatch(name) or name in seen or not SHA.fullmatch(row["commit"]):
            raise ValueError(f"invalid or repeated patch {name}")
        if row["kind"] not in KINDS or entry["group"] not in groups:
            raise ValueError(f"{name} needs a known source kind and catalog group")
        if not (entry["title"] and entry["summary"]):
            raise ValueError(f"{name} needs a title and a summary")
        deps = row.get("depends", [])
        if len(set(deps)) != len(deps) or set(deps) - seen:
            raise ValueError(f"{name} has a repeated, missing or forward prerequisite")
        seen.add(name)
        if row.get("switches", []) != list(entry.get("switches", {})):
            raise ValueError(f"review the public switches for {name}")
        source = entry["source"]
        if source != "commit" and (
            not re.fullmatch(r"[A-Za-z0-9_+./-]+", source)
            or PurePosixPath(source).is_absolute() or ".." in PurePosixPath(source).parts
        ):
            raise ValueError(f"{name} needs a reviewed repository-relative source path")


@cache
def patch_id(repo, commit):
    diff = git(repo, "show", "--format=", "--no-renames", "--no-ext-diff", "--no-textconv", "-U0", commit)
    result = subprocess.run(
        ["git", "patch-id", "--stable"], input=diff, check=True, capture_output=True, text=True
    )
    return result.stdout.split()[0]


def verify_topic(repo, base, topic, rows, name):
    # Standalone topics can have an older upstream base and omit the stack trailers.
    required = {name}
    for row in reversed(rows):
        if row["name"] in required:
            required.update(row.get("depends", []))
    expected = [patch_id(repo, r["commit"]) for r in rows if r["name"] in required]
    fork_point = git(repo, "merge-base", base, topic).strip()
    commits = git(repo, "rev-list", "--reverse", f"{fork_point}..{topic}").splitlines()
    if [patch_id(repo, c) for c in commits] != expected:
        raise ValueError(f"standalone topic differs from the patch and prerequisites for {name}")


def public_pins(repo, tip, book):
    refs = subprocess.run(
        ["git", "ls-remote", "--heads", FORK, "refs/heads/patched/full-stack", "refs/heads/topic/*"],
        check=True, capture_output=True, text=True,
    ).stdout
    heads = {name: sha for sha, name in (line.split() for line in refs.splitlines())}
    if revision(repo, tip) != heads.get("refs/heads/patched/full-stack"):
        raise ValueError("the selected tip is not the published patched/full-stack branch")
    return {
        name: heads[f"refs/heads/topic/{name}"]
        for name, entry in book["patch"].items() if entry.get("topic")
    }


def build_snapshot(repo, base, tip, book, previous_names, topics):
    base, tip = revision(repo, base), revision(repo, tip)
    rows = read_range(repo, base, tip)
    snapshot = {"base": base, "tip": tip, "patches": rows}
    validate(snapshot, book, previous_names)
    for row in rows:
        name = row["name"]
        entry = book["patch"][name]
        if entry["source"] != "commit":
            blob = git(repo, "show", f'{row["commit"]}:{entry["source"]}')
            if symbol := entry.get("symbol"):
                lines = [n for n, line in enumerate(blob.splitlines(), 1) if symbol in line]
                if len(lines) != 1:
                    raise ValueError(f"review the source location for {name}")
                row["line"] = lines[0]
        if entry.get("topic"):
            topic = revision(repo, topics[name])
            verify_topic(repo, base, topic, rows, name)
            row["topic"] = topic
    return snapshot


def patch_url(row, entry):
    if entry["source"] == "commit":
        return f'{FORK}/commit/{row["commit"]}'
    url = f'{FORK}/blob/{row["commit"]}/{entry["source"]}'
    if "line" in row:
        url += f'#L{row["line"]}'
    return url


def anchor(name):
    return f'<a name="{name}"></a>'


def render(snapshot, book):
    patches, groups, sections = book["patch"], book["group"], book["section"]
    rows = {row["name"]: row for row in snapshot["patches"]}
    entries = {slug: [] for slug in groups}
    for name, entry in patches.items():
        entries[entry["group"]].append((name, entry))

    out = [
        anchor("patches-in-this-fork"), "# Gamescope", "",
        "Gamescope is Valve's game compositor. In nested Wayland mode, a game presents frames to "
        "Gamescope, and Gamescope presents them in a window managed by the host desktop.", "",
        anchor("index"), anchor("bug-fixes"), "## Patch topics", "",
        "| Area | Topics |", "| --- | --- |",
    ]
    for slug, section in sections.items():
        out.append(f'| [{section["title"]}](#{slug}) | {section["description"]} |')
    out.append("")

    for section_slug, section in sections.items():
        out.extend(anchor(alias) for alias in section.get("aliases", []))
        out.extend([f'## {section["title"]}', ""])
        for slug in section["groups"]:
            group = groups[slug]
            out.extend(anchor(alias) for alias in group.get("aliases", []))
            if slug != section_slug:
                out.extend([f'### {group["title"]}', ""])
            if "summary" in group:
                out.extend([group["summary"], ""])
            for name, entry in entries[slug]:
                row = rows[name]
                title = f'[{entry["title"]}]({patch_url(row, entry)})'
                out.append(f'- {anchor(name)}{title}: {entry["summary"]}')
                if provenance := entry.get("provenance"):
                    out.append(f"  {provenance}")
                if topic := row.get("topic"):
                    out.append(f"  Available on a [standalone topic branch]({FORK}/tree/{topic}).")
            out.append("")

    out.extend(["## Reference", "", anchor("new-options"), "### Runtime switches", ""])
    controls = {"Launch options": [], "Environment variables": [], "Console variables": []}
    for name, entry in patches.items():
        for flag, effect in entry.get("switches", {}).items():
            if flag.startswith("-"):
                category = "Launch options"
            elif flag.startswith(("GAMESCOPE_", "gamescope_")):
                category = "Environment variables"
            else:
                category = "Console variables"
                flag = flag.replace("=", " ", 1)
            controls[category].append((flag, effect, entry["title"], name))
    for category, switches in controls.items():
        if not switches:
            continue
        out.extend([f"#### {category}", "", "| Setting | Effect | Patch |", "| --- | --- | --- |"])
        for flag, effect, title, name in sorted(switches):
            out.append(f'| `{flag}` | {effect} | [{title}](#{name}) |')
        out.append("")
    out.extend(["### Source patch prerequisites", "",
                "Each row lists direct dependencies in stack order. When applying commits by hand, "
                "include their dependencies too. A standalone topic branch already includes that chain "
                "and may start from an earlier upstream revision.", ""])
    stack_order = {row["name"]: i for i, row in enumerate(snapshot["patches"])}
    for section in sections.values():
        dependencies = [(name, rows[name]["depends"]) for slug in section["groups"]
                        for name, _ in entries[slug] if rows[name].get("depends")]
        if dependencies:
            out.extend([f'<details><summary>{section["title"]}</summary>', "",
                        "| Patch | Apply after |", "| --- | --- |"])
            for name, deps in dependencies:
                links = ", ".join(f"[`{dep}`](#{dep})" for dep in sorted(deps, key=stack_order.__getitem__))
                out.append(f"| [`{name}`](#{name}) | {links} |")
            out.extend(["", "</details>", ""])
    if retired := book.get("retired"):
        out.extend(["### Retired patches", ""])
        for name, entry in retired.items():
            line = f'- {anchor(name)}`{name}`: {entry["summary"]}'
            if new := entry.get("replacement"):
                line += f' See [{patches[new]["title"]}](#{new}).'
            out.append(line)
        out.append("")

    out.extend(["## Source", "",
                f"- [Full patch series]({FORK}/tree/patched/full-stack)",
                f"- [Cataloged revision]({FORK}/tree/{snapshot['tip']})",
                f"- [Upstream base](https://github.com/ValveSoftware/gamescope/commit/{snapshot['base']})"])
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="check the committed page")
    mode.add_argument("--write", action="store_true", help="write the reviewed output")
    parser.add_argument("--source", type=Path, metavar="REPO", help="verify with a public fork checkout")
    parser.add_argument("--refresh", nargs=2, metavar=("BASE", "TIP"), help="derive pins from a new range")
    parser.add_argument("--previous", type=Path, metavar="PAGE", help="also protect anchors from an earlier page")
    args = parser.parse_args()
    if args.refresh and not args.source:
        parser.error("--refresh needs --source")

    book = tomllib.loads(EDITORIAL.read_text(encoding="utf-8"))
    old = json.loads(SNAPSHOT.read_text(encoding="utf-8")) if SNAPSHOT.exists() else None
    if not old and not args.refresh:
        raise ValueError("a public source range is needed for the initial snapshot")
    previous_names = {row["name"] for row in old["patches"]} if old else set()
    for path in (PAGE, args.previous):
        if path is not None and (path == args.previous or path.exists()):
            previous = path.read_text(encoding="utf-8")
            previous_names.update(re.findall(r'^- <a name="([a-z0-9-]+)">', previous, re.M))
            previous_names.update(re.findall(r'^### ([a-z0-9]+(?:-[a-z0-9]+)*)$', previous, re.M))
    if args.refresh:
        topics = public_pins(args.source, args.refresh[1], book)
        snapshot = build_snapshot(args.source, *args.refresh, book, previous_names, topics)
        if old and old != snapshot:
            print("Review the source changes before writing:", file=sys.stderr)
            print(f'git range-diff {old["base"]}..{old["tip"]} '
                  f'{snapshot["base"]}..{snapshot["tip"]}', file=sys.stderr)
    else:
        snapshot = old
        validate(snapshot, book, previous_names)
        if args.source:
            topics = {r["name"]: r["topic"] for r in old["patches"] if "topic" in r}
            verified = build_snapshot(args.source, old["base"], old["tip"], book, previous_names, topics)
            if verified != old:
                raise ValueError("recorded catalog metadata differs from the pinned source")
    page = render(snapshot, book)
    if args.check:
        if old != snapshot or not PAGE.exists() or PAGE.read_text(encoding="utf-8") != page:
            raise ValueError("the checked-in snapshot or Gamescope page needs refreshing")
    elif args.write:
        if args.refresh and snapshot != old:
            SNAPSHOT.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
        PAGE.write_text(page, encoding="utf-8")
    else:
        sys.stdout.write(page)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))

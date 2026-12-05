# List the available recipes.
default:
    @just --list

# Run every check on all tracked files.
check:
    pre-commit run --all-files

# Fail if a project page differs from its catalog and snapshot.
check-catalog:
    #!/usr/bin/env bash
    set -euo pipefail
    for catalog in catalog/*.toml; do
        patch-stack catalog "$(basename "$catalog" .toml)" --check
    done

# Install the Git hooks in this clone.
setup:
    pre-commit install

# Print the rendered page for PROJECT.
render project:
    patch-stack catalog {{ project }}

# Write projects/PROJECT.md from its catalog and snapshot.
write project:
    patch-stack catalog {{ project }} --write

# Show how the fork's published stack would change the PROJECT page.
refresh project upstream_branch="master": (_refresh project upstream_branch "")

# Refresh the PROJECT snapshot and page from the fork's published stack.
refresh-write project upstream_branch="master": (_refresh project upstream_branch "--write")

_refresh project upstream_branch mode:
    #!/usr/bin/env bash
    set -euo pipefail
    urls=$(python3 -c '
    import re, sys, tomllib
    project = tomllib.load(open(sys.argv[1], "rb"))["project"]
    print(project["fork"] + ".git")
    print(re.sub(r"(/-)?/commit/\{sha\}$", "", project["upstream-commit"]) + ".git")
    ' "catalog/{{ project }}.toml")
    { read -r fork; read -r upstream; } <<<"$urls"
    upstream_ref="refs/remotes/upstream/{{ upstream_branch }}"

    source_repo=$(mktemp -d)
    trap 'rm -rf "$source_repo"' EXIT
    git clone --quiet --bare "$fork" "$source_repo"
    git -C "$source_repo" fetch --quiet --no-tags "$upstream" \
        "refs/heads/{{ upstream_branch }}:$upstream_ref"
    tip=$(git -C "$source_repo" rev-parse patched/full-stack)
    base=$(git -C "$source_repo" merge-base "$upstream_ref" "$tip")
    refresh=(patch-stack catalog "{{ project }}" --source "$source_repo" --refresh "$base" "$tip")

    if [ -n "{{ mode }}" ]; then
        "${refresh[@]}" {{ mode }}
        patch-stack catalog "{{ project }}" --source "$source_repo" --check
    else
        page=$("${refresh[@]}")
        if printf '%s\n' "$page" | git --no-pager diff --no-index -- "projects/{{ project }}.md" -; then
            echo "projects/{{ project }}.md matches the published stack."
        fi
    fi

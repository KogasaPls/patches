# Sway

Sway is a tiling Wayland compositor built on [wlroots](wlroots.md). It arranges windows in a tree of containers, decides which surface receives keyboard and pointer input, and controls display refresh policy.

## Patch topics

| Area | Topics |
| --- | --- |
| [Layout](#layout) | Long-side automatic splitting, split-wrapper cleanup, fullscreen split moves, floating window coordinates, and scratchpad swaps. |
| [Focus and input](#focus-and-input) | Exclusive focus preservation for Wayland layer-shell launchers, Xwayland override-redirect guards, and pointer-constraint warping. |
| [Adaptive sync](#adaptive-sync) | Automatic fullscreen VRR, per-window opt-in permission, and cursor refresh pacing. |

## Layout

### Splits and tiling

- <a name="long-side-autotiling"></a>[Long-side tiling](https://github.com/KogasaPls/sway/commit/1273c607b57bb3748693371ed1a4bc8f05ff44c9): Splits the focused container along its longer axis when a new window opens or a floating window returns to tiling, relying on [split normalization](#normalize-split-wrappers) once that split is no longer needed.
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/c845b47b84daadb8d6c47b5132e942d5aeb988bd).
- <a name="normalize-split-wrappers"></a>[Split normalization](https://github.com/KogasaPls/sway/commit/b3ec76a74b33b72c9d42ac2e3c1100766053262c): Removes empty or redundant wrapper containers after a move without flattening nested split groups, while preserving splits created explicitly with the `split` command.
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/1090f3810569233d1236d8df83df13f9907f5024).
- <a name="fullscreen-transaction-damage"></a>[Fullscreen transaction damage](https://github.com/KogasaPls/sway/commit/bace24acf839d51e75b56596509c2ae87a2afeb6): Keeps the visible fullscreen subtree on its layer while Sway arranges hidden containers, so an unrelated transaction can leave an unchanged fullscreen frame on screen.
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/a5721964fd4c53fbb515312753a55327cdf03a92).

### Moves and swaps

- <a name="fullscreen-split-move-crash"></a>[Fullscreen split moves](https://github.com/KogasaPls/sway/commit/0c7be67caed0637103a3b0a1130704854fc0ea38): Keeps a workspace-fullscreen split container intact when moving it to an empty workspace instead of unwrapping it and crashing during arrangement. Uses [split normalization](#normalize-split-wrappers). Upstream: [sway#9306](https://github.com/swaywm/sway/pull/9306).
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/3b01f87384be2f260d78faa2d6f013a7871ba306).
- <a name="floater-content-coords"></a>[Cross-output floating moves](https://github.com/KogasaPls/sway/commit/28c54e2b1c74bf46816a8c73431bc63e83baa1e8): Moves a floating window's content coordinates alongside its frame when moving between outputs so popups and later resizes use the new position. Upstream: [sway#9317](https://github.com/swaywm/sway/pull/9317).
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/f18149c29b8e8ed3763c89af27540dc449d53d35).
- <a name="swap-scratchpad-child-crash"></a>[Hidden scratchpad swaps](https://github.com/KogasaPls/sway/commit/2d5b4d22c753f0f74bad92da3e68ffbe2402b834): Rejects `swap` commands targeting a child inside a hidden scratchpad container before Sway can dereference a missing workspace and crash. Upstream: [sway#9311](https://github.com/swaywm/sway/pull/9311).
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/b2a29367a2b4a21741abe62a361dae8968997c16).
- <a name="fullscreen-output-scale"></a>[Fullscreen output scale](https://github.com/KogasaPls/sway/commit/f622e83b7bb0bb20d843377c10d3c8506e04ad2d): Sends the workspace output’s preferred scale to the fullscreen window even when an opaque child surface covers it, so the client can choose the right buffer scale.
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/ed7bd2c7b6ac13fcfb766995d6578e23a3dc1f0e).

## Focus and input

A launcher or prompt can request exclusive keyboard focus through Wayland layer-shell. Most of the patches in this group keep that focus intact as the pointer moves, outputs rearrange, or other surfaces appear.

- <a name="exclusive-layer-refocus"></a>[Exclusive-layer refocus](https://github.com/KogasaPls/sway/commit/82819726997f2d08c7aea3d67a35e31ac274c9c7): Leaves keyboard focus untouched when an exclusive layer already owns it instead of cycling focus on pointer motion, which could dismiss launchers such as `fuzzel`.
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/510a3d9dbfac7887a87b0a7a834ed5da1dc745bc).
- <a name="layer-focus-transfer-guard"></a>[Layer focus handoff](https://github.com/KogasaPls/sway/commit/8eff582e6eb3d8749a77b7fa3acfb7b973183aad): Transfers keyboard focus to another layer on surface destruction only when both layers requested exclusive keyboard input, keeping non-interactive panels on other outputs from stealing focus from a launcher. Upstream: [sway#9262](https://github.com/swaywm/sway/pull/9262).
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/86bf5ef97280623ea924c25496b0c7285932ade4).
- <a name="xwayland-or-focus-gate"></a>[Xwayland focus gate](https://github.com/KogasaPls/sway/commit/bf53ca9c606f626a07b75659244348939babf31a): Prevents a newly mapped X11 override-redirect window from taking keyboard focus away from another client or an exclusive layer; clicking the window still focuses it.
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/68ccefdc0f7194d0aa09530559466c3a27a486fb).
- <a name="exclusive-layer-derived"></a>[Derived layer exclusivity](https://github.com/KogasaPls/sway/commit/a06e2746c50870c28ff9a9ac2dd75842f9e9fd86): Computes keyboard exclusivity directly from the focused layer so rearranging an unrelated output cannot clear it. Builds on the [Xwayland focus gate](#xwayland-or-focus-gate) and [exclusive-layer refocus](#exclusive-layer-refocus). Upstream: [sway#9262](https://github.com/swaywm/sway/pull/9262).
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/fff6de8aabf6668bc7fbbf70c3580c928c29ebf8).
- <a name="no-constraint-hint-warp"></a>[Pointer-constraint warp suppression](https://github.com/KogasaPls/sway/commit/ce8e8d92653940a5222486dc7bdef29eb7a3df6e): Extends `mouse_warping none` to ignore a client's suggested cursor position when releasing a pointer constraint.
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/40fde3bba267c9aeb23f9fdd1e29d815be66228c).

## Adaptive sync

- <a name="adaptive-sync-auto"></a>[Automatic output policy](https://github.com/KogasaPls/sway/commit/99fd37b6ceb1978721356e0e0640fe3b5719672d): Adds `adaptive_sync auto` so Sway switches a capable display to variable refresh for a fullscreen window and returns the desktop to fixed refresh. Includes [cursor pacing](#vrr-cursor-pacing).
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/cd28daa03991605952a7d4cf1f4f217f4367b76f).
- <a name="adaptive-sync-opt-in"></a>[Per-window VRR permission](https://github.com/KogasaPls/sway/commit/2b45ba0684465c6f9304ac1571f4112cd427b144): Narrows `adaptive_sync auto` to fullscreen windows granted `allow_adaptive_sync yes` on the active workspace while the session is unlocked (`no` and `toggle` are also supported). See [Per-launch adaptive sync](../features/adaptive-sync.md) for matching Gamescope's launch tag.
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/aac8b84740a355f587423f7df45eb92a1fa45ac9).
- <a name="vrr-cursor-pacing"></a>[VRR cursor pacing](https://github.com/KogasaPls/sway/commit/623037d96067a66a4531b7a78de58848482e21b2): Briefly holds a hardware-cursor-only update (up to 1/30 s) after a content frame under VRR so it can travel with the next game frame instead of swinging the display's refresh rate. Requires the [wlroots scene-content query](wlroots.md#scene-content-changes).
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/7440bc1a37ea87469a2c3e5ecb401a0ee0b723e8).
- <a name="commit-timing"></a>[Surface commit timing](https://github.com/KogasaPls/sway/commit/cdcfe6c91ae55ee2c327d883161b78780eeae97a): Exposes `commit-timing-v1` so a Wayland client can specify the earliest time a surface update should appear.
  Available on a [standalone topic branch](https://github.com/KogasaPls/sway/tree/e0fa1ccaddb9a07850ff6970285c866833a6785b).

## Reference

### Source patch prerequisites

Each row lists direct dependencies in stack order. When applying commits by hand, include their dependencies too. A standalone topic branch already includes that chain and may start from an earlier upstream revision.

<details><summary>Layout</summary>

| Patch | Apply after |
| --- | --- |
| [`long-side-autotiling`](#long-side-autotiling) | [`normalize-split-wrappers`](#normalize-split-wrappers) |
| [`fullscreen-split-move-crash`](#fullscreen-split-move-crash) | [`normalize-split-wrappers`](#normalize-split-wrappers) |

</details>

<details><summary>Focus and input</summary>

| Patch | Apply after |
| --- | --- |
| [`exclusive-layer-derived`](#exclusive-layer-derived) | [`xwayland-or-focus-gate`](#xwayland-or-focus-gate), [`exclusive-layer-refocus`](#exclusive-layer-refocus), [`layer-focus-transfer-guard`](#layer-focus-transfer-guard) |

</details>

<details><summary>Adaptive sync</summary>

| Patch | Apply after |
| --- | --- |
| [`adaptive-sync-auto`](#adaptive-sync-auto) | [`vrr-cursor-pacing`](#vrr-cursor-pacing) |
| [`adaptive-sync-opt-in`](#adaptive-sync-opt-in) | [`adaptive-sync-auto`](#adaptive-sync-auto) |

</details>

## Source

Each `topic/*` branch linked above includes any other Sway patches its change requires.

- [Full patch series](https://github.com/KogasaPls/sway/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/sway/tree/f622e83b7bb0bb20d843377c10d3c8506e04ad2d)
- [Upstream base](https://github.com/swaywm/sway/commit/2dbdca1085c3334c05c970b89b99a22f07dca4da)

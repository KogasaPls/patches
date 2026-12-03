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

- <a name="long-side-autotiling"></a>[Long-side tiling](https://github.com/KogasaPls/sway/tree/topic/long-side-autotiling): Splits the focused container along its longer axis when a new window opens or a floating window returns to tiling, relying on [split normalization](#normalize-split-wrappers) once that split is no longer needed.
- <a name="normalize-split-wrappers"></a>[Split normalization](https://github.com/KogasaPls/sway/tree/topic/normalize-split-wrappers): Removes empty or redundant wrapper containers after a move without flattening nested split groups, while preserving splits created explicitly with the `split` command.

### Moves and swaps

- <a name="fullscreen-split-move-crash"></a>[Fullscreen split moves](https://github.com/KogasaPls/sway/tree/topic/fullscreen-split-move-crash): Keeps a workspace-fullscreen split container intact when moving it to an empty workspace instead of unwrapping it and crashing during arrangement. Uses [split normalization](#normalize-split-wrappers). Upstream: [sway#9306](https://github.com/swaywm/sway/pull/9306).
- <a name="floater-content-coords"></a>[Cross-output floating moves](https://github.com/KogasaPls/sway/tree/topic/floater-content-coords): Moves a floating window's content coordinates alongside its frame when moving between outputs so popups and later resizes use the new position. Upstream: [sway#9317](https://github.com/swaywm/sway/pull/9317).
- <a name="swap-scratchpad-child-crash"></a>[Hidden scratchpad swaps](https://github.com/KogasaPls/sway/tree/topic/swap-scratchpad-child-crash): Rejects `swap` commands targeting a child inside a hidden scratchpad container before Sway can dereference a missing workspace and crash. Upstream: [sway#9311](https://github.com/swaywm/sway/pull/9311).

## Focus and input

A launcher or prompt can request exclusive keyboard focus through Wayland layer-shell. Most of the patches in this group keep that focus intact as the pointer moves, outputs rearrange, or other surfaces appear.

- <a name="exclusive-layer-refocus"></a>[Exclusive-layer refocus](https://github.com/KogasaPls/sway/tree/topic/exclusive-layer-refocus): Leaves keyboard focus untouched when an exclusive layer already owns it instead of cycling focus on pointer motion, which could dismiss launchers such as `fuzzel`.
- <a name="layer-focus-transfer-guard"></a>[Layer focus handoff](https://github.com/KogasaPls/sway/tree/topic/layer-focus-transfer-guard): Transfers keyboard focus to another layer on surface destruction only when both layers requested exclusive keyboard input, keeping non-interactive panels on other outputs from stealing focus from a launcher. Upstream: [sway#9262](https://github.com/swaywm/sway/pull/9262).
- <a name="xwayland-or-focus-gate"></a>[Xwayland focus gate](https://github.com/KogasaPls/sway/tree/topic/xwayland-or-focus-gate): Prevents a newly mapped X11 override-redirect window from taking keyboard focus away from another client or an exclusive layer; clicking the window still focuses it.
- <a name="exclusive-layer-derived"></a>[Derived layer exclusivity](https://github.com/KogasaPls/sway/tree/topic/exclusive-layer-derived): Computes keyboard exclusivity directly from the focused layer so rearranging an unrelated output cannot clear it. Builds on the [Xwayland focus gate](#xwayland-or-focus-gate) and [exclusive-layer refocus](#exclusive-layer-refocus). Upstream: [sway#9262](https://github.com/swaywm/sway/pull/9262).
- <a name="no-constraint-hint-warp"></a>[Pointer-constraint warp suppression](https://github.com/KogasaPls/sway/tree/topic/no-constraint-hint-warp): Extends `mouse_warping none` to ignore a client's suggested cursor position when releasing a pointer constraint.

## Adaptive sync

- <a name="adaptive-sync-auto"></a>[Automatic output policy](https://github.com/KogasaPls/sway/tree/topic/adaptive-sync-auto): Adds `adaptive_sync auto` so Sway switches a capable display to variable refresh for a fullscreen window and returns the desktop to fixed refresh. Includes [cursor pacing](#vrr-cursor-pacing).
- <a name="adaptive-sync-opt-in"></a>[Per-window VRR permission](https://github.com/KogasaPls/sway/tree/topic/adaptive-sync-opt-in): Narrows `adaptive_sync auto` to fullscreen windows granted `allow_adaptive_sync yes` on the active workspace while the session is unlocked (`no` and `toggle` are also supported). See [Per-launch adaptive sync](../features/adaptive-sync.md) for matching Gamescope's launch tag.
- <a name="vrr-cursor-pacing"></a>[VRR cursor pacing](https://github.com/KogasaPls/sway/tree/topic/vrr-cursor-pacing): Briefly holds a hardware-cursor-only update (up to 1/30 s) after a content frame under VRR so it can travel with the next game frame instead of swinging the display's refresh rate. Requires the [wlroots scene-content query](wlroots.md#scene-content-changes).

## Source

Each `topic/*` branch linked above includes any other Sway patches its change requires.

- [Full patch series](https://github.com/KogasaPls/sway/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/sway/tree/23c8aaad15aa1f653fa3fe43a4aab25b8dc084d5)
- [Upstream base](https://github.com/swaywm/sway/commit/9bb430936ae6e7a96fca8294645709263aac362a)

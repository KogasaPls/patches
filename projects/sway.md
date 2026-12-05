# Sway

Sway is a tiling Wayland compositor built on [wlroots](wlroots.md). It arranges windows in a tree of containers, decides which surface receives keyboard and pointer input, and controls display refresh policy.

<a name="patch-topics"></a>
<a name="reference"></a>
<a name="source-patch-prerequisites"></a>
<a name="patch-application-order"></a>

To apply the full stack, follow the patch numbers across sections.

## Layout

### Splits and tiling

<a name="normalize-split-wrappers"></a>**1.** [**Split normalization**](https://github.com/KogasaPls/sway/commit/b3ec76a74b33b72c9d42ac2e3c1100766053262c) · *Change*\
After a move, Sway automatically removes empty or redundant wrapper containers while preserving nested split groups and explicitly created split containers. This cleanup has no configuration command.

<a name="long-side-autotiling"></a>**2.** [**Long-side tiling**](https://github.com/KogasaPls/sway/commit/1273c607b57bb3748693371ed1a4bc8f05ff44c9) · *Feature*\
On every workspace, a new tiled window or a window returning from floating splits the focused container along its longer axis. From the second window onward this takes precedence over `default_orientation`. Tabbed and stacked containers keep their layout. There is no configuration command for long-side tiling. Requires patch [1](#normalize-split-wrappers).

### Moves and swaps

<a name="fullscreen-split-move-crash"></a>**3.** [**Fullscreen split moves**](https://github.com/KogasaPls/sway/commit/0c7be67caed0637103a3b0a1130704854fc0ea38) · *Fix*\
Keeps a workspace-fullscreen split container intact when moving it to an empty workspace instead of unwrapping it and crashing during arrangement. Imported from [Alexander Schrab's PR #9306](https://github.com/swaywm/sway/pull/9306). Requires patch [1](#normalize-split-wrappers).

<a name="floater-content-coords"></a>**4.** [**Cross-output floating moves**](https://github.com/KogasaPls/sway/commit/28c54e2b1c74bf46816a8c73431bc63e83baa1e8) · *Fix*\
Moves a floating window's content coordinates alongside its frame when moving between outputs so popups and later resizes use the new position. Imported from [Zbyněk Lstibůrek's PR #9317](https://github.com/swaywm/sway/pull/9317).

<a name="swap-scratchpad-child-crash"></a>**5.** [**Hidden scratchpad swaps**](https://github.com/KogasaPls/sway/commit/2d5b4d22c753f0f74bad92da3e68ffbe2402b834) · *Fix*\
Rejects `swap` commands targeting a child inside a hidden scratchpad container before Sway can dereference a missing workspace and crash. Imported from [Martin Trojer's PR #9311](https://github.com/swaywm/sway/pull/9311).

## Focus and input

### Keyboard focus

<a name="xwayland-or-focus-gate"></a>**6.** [**Xwayland focus gate**](https://github.com/KogasaPls/sway/commit/bf53ca9c606f626a07b75659244348939babf31a) · *Fix*\
While a view has keyboard focus, an X11 override-redirect window can take focus on map only if the X server reports a client process ID matching that view’s. An unknown PID keeps focus on the current view. An exclusive keyboard layer also keeps focus. Clicking the window can still focus it. The map-time rule has no configuration command.

<a name="exclusive-layer-refocus"></a>**8.** [**Exclusive-layer refocus**](https://github.com/KogasaPls/sway/commit/82819726997f2d08c7aea3d67a35e31ac274c9c7) · *Fix*\
Launchers such as `fuzzel` can request exclusive keyboard focus through Wayland layer-shell. Sway avoids redundant refocusing on pointer motion so the launcher keeps the keyboard and stays open.

<a name="layer-focus-transfer-guard"></a>**9.** [**Layer focus handoff**](https://github.com/KogasaPls/sway/commit/8eff582e6eb3d8749a77b7fa3acfb7b973183aad) · *Fix*\
When a layer surface unmaps, Sway updates only the seats that focused it. For an exclusive surface, Sway can hand off keyboard focus to a mapped overlay on another output if the overlay belongs to the same client and also requests exclusive focus. Adapted from the second commit of [Mark Stosberg's PR #9262](https://github.com/swaywm/sway/pull/9262).

<a name="exclusive-layer-derived"></a>**10.** [**Derived layer exclusivity**](https://github.com/KogasaPls/sway/commit/a06e2746c50870c28ff9a9ac2dd75842f9e9fd86) · *Fix*\
Computes keyboard exclusivity directly from the focused layer so rearranging an unrelated output cannot clear it. Adapted from the first commit of [Mark Stosberg's PR #9262](https://github.com/swaywm/sway/pull/9262). Requires patches [6](#xwayland-or-focus-gate), [8](#exclusive-layer-refocus) and [9](#layer-focus-transfer-guard).

### Pointer constraints

<a name="no-constraint-hint-warp"></a>**7.** [**Pointer-constraint warp suppression**](https://github.com/KogasaPls/sway/commit/ce8e8d92653940a5222486dc7bdef29eb7a3df6e) · *Change*\
With `mouse_warping none`, Sway ignores a client’s suggested cursor position when releasing a pointer constraint. The default `mouse_warping output` keeps upstream behavior. Constraint hints have no separate setting.

## Adaptive sync

<a name="vrr-cursor-pacing"></a>**11.** [**VRR cursor pacing**](https://github.com/KogasaPls/sway/commit/623037d96067a66a4531b7a78de58848482e21b2) · *Fix*\
While adaptive sync is active on an output, Sway can defer a hardware-cursor-only refresh for up to 1/30 s after the last content frame. This fixed interval lets the next game frame carry the cursor update and reduces extra refreshes that can cause brightness swings. Requires [the wlroots scene-content query](wlroots.md#scene-content-changes).

<a name="adaptive-sync-auto"></a>**12.** [**Automatic output policy**](https://github.com/KogasaPls/sway/commit/99fd37b6ceb1978721356e0e0640fe3b5719672d) · *Feature*\
Adds `adaptive_sync auto` so Sway switches a capable display to variable refresh for a fullscreen window and returns the desktop to fixed refresh. A client's output configuration test, such as `wlr-randr --dryrun`, succeeds when the configuration would apply with a fallback that turns adaptive sync off, because the apply succeeds the same way. Requires patch [11](#vrr-cursor-pacing).

<a name="adaptive-sync-opt-in"></a>**13.** [**Per-window VRR permission**](https://github.com/KogasaPls/sway/commit/2b45ba0684465c6f9304ac1571f4112cd427b144) · *Feature*\
Narrows `adaptive_sync auto` to fullscreen windows on the active workspace with `allow_adaptive_sync yes` while the session is unlocked. The `no` and `toggle` values revoke or flip permission. See [Per-launch adaptive sync](../features/adaptive-sync.md) for matching Gamescope's launch tag. Requires patch [12](#adaptive-sync-auto).

## Fullscreen rendering

<a name="fullscreen-transaction-damage"></a>**15.** [**Fullscreen transaction damage**](https://github.com/KogasaPls/sway/commit/bace24acf839d51e75b56596509c2ae87a2afeb6) · *Fix*\
Keeps the visible fullscreen subtree on its layer while Sway arranges hidden containers, so an unrelated transaction can leave an unchanged fullscreen frame on screen.

<a name="fullscreen-output-scale"></a>**16.** [**Fullscreen output scale**](https://github.com/KogasaPls/sway/commit/f622e83b7bb0bb20d843377c10d3c8506e04ad2d) · *Fix*\
Sends the workspace output’s preferred scale to the fullscreen window even when an opaque child surface covers it, so the client can choose the right buffer scale.

## Surface timing

<a name="commit-timing"></a>**14.** [**Surface commit timing**](https://github.com/KogasaPls/sway/commit/cdcfe6c91ae55ee2c327d883161b78780eeae97a) · *Feature*\
Exposes `commit-timing-v1` so a Wayland client can specify the earliest time a surface update may appear. Requires [timestamped surface commit support in wlroots](wlroots.md#timed-surface-commits).

## Source

Each “Requires” list names direct patch prerequisites. A patch can depend on another patch’s code or need its edits to apply the diff cleanly. A standalone topic includes those patches and their prerequisites, so it can also change unrelated behavior.

To use a single change, look for its standalone topic branch under `topic/` in the [fork's branch list](https://github.com/KogasaPls/sway/branches). It includes the change's prerequisites from this repository and may start from an earlier upstream revision.

- [Full patch series](https://github.com/KogasaPls/sway/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/sway/tree/f622e83b7bb0bb20d843377c10d3c8506e04ad2d)
- [Upstream base](https://github.com/swaywm/sway/commit/2dbdca1085c3334c05c970b89b99a22f07dca4da)

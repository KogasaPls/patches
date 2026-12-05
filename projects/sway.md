# Sway

Sway is a tiling Wayland compositor built on [wlroots](wlroots.md). It arranges windows in a tree of containers, decides which surface receives keyboard and pointer input, and controls display refresh policy.

<a name="patch-topics"></a>
<a name="source-patch-prerequisites"></a>
<a name="patch-application-order"></a>
<a name="surface-timing"></a>

To apply the full stack, follow the patch numbers across sections.

## Layout

### Splits and tiling

<a name="normalize-split-wrappers"></a>**1.** [**Split normalization**](https://github.com/KogasaPls/sway/commit/b3ec76a74b33b72c9d42ac2e3c1100766053262c) · *Change*\
After a move, Sway automatically removes empty or redundant wrapper containers while preserving nested split groups and explicitly created split containers. This cleanup has no configuration command.

<a name="long-side-autotiling"></a>**2.** [**Long-side tiling**](https://github.com/KogasaPls/sway/commit/42acb2d27370f23fb5fe832e941a9466d80d4145) · *Feature*\
On every workspace, a new tiled window or a window returning from floating splits the focused container along its longer axis. From the second window onward this takes precedence over `default_orientation`. Tabbed and stacked containers keep their layout. An explicit `split h` or `split v` on an empty workspace or its only tiled window sets the axis for the next tiled sibling. The workspace clears that choice when its last tiled window leaves. There is no configuration command for long-side tiling. Requires patch [1](#normalize-split-wrappers).

### Moves and swaps

<a name="fullscreen-split-move-crash"></a>**3.** [**Fullscreen split moves**](https://github.com/KogasaPls/sway/commit/8f6a803d70d404d6aac9d65005cd4a642df3631a) · *Fix*\
Keeps a workspace-fullscreen split container intact when moving it to an empty workspace instead of unwrapping it and crashing during arrangement. Imported from [Alexander Schrab's PR #9306](https://github.com/swaywm/sway/pull/9306). Requires patch [1](#normalize-split-wrappers).

<a name="floater-content-coords"></a>**4.** [**Cross-output floating moves**](https://github.com/KogasaPls/sway/commit/6ee003f21d05ca4281a8689d3a75569526235605) · *Fix*\
Moves a floating window's content coordinates alongside its frame when moving between outputs so popups and later resizes use the new position. Imported from [Zbyněk Lstibůrek's PR #9317](https://github.com/swaywm/sway/pull/9317).

<a name="swap-scratchpad-child-crash"></a>**5.** [**Hidden scratchpad swaps**](https://github.com/KogasaPls/sway/commit/4d5029ce68ece057fa1ed4f9fd097d602bd9bcad) · *Fix*\
Rejects `swap` commands targeting a child inside a hidden scratchpad container before Sway can dereference a missing workspace and crash. Imported from [Martin Trojer's PR #9311](https://github.com/swaywm/sway/pull/9311).

## Focus and input

### Keyboard focus

<a name="xwayland-or-focus-gate"></a>**6.** [**Xwayland focus gate**](https://github.com/KogasaPls/sway/commit/7d6cdfdf13fc499231839cadc3ec18c8c8b67652) · *Fix*\
While a view has keyboard focus, an X11 override-redirect window can take focus on map only if the X server reports a client process ID matching that view’s. An unknown PID keeps focus on the current view. An exclusive keyboard layer also keeps focus. Clicking the window can still focus it. The map-time rule has no configuration command.

<a name="exclusive-layer-refocus"></a>**8.** [**Exclusive-layer refocus**](https://github.com/KogasaPls/sway/commit/38d13925feea80fb1e534296eb11a8d71be1a483) · *Fix*\
Launchers such as `fuzzel` can request exclusive keyboard focus through Wayland layer-shell. Sway avoids redundant refocusing on pointer motion so the launcher keeps the keyboard and stays open.

<a name="layer-focus-transfer-guard"></a>**9.** [**Layer focus handoff**](https://github.com/KogasaPls/sway/commit/d822bfb0dc62c265c3795344aeb2f9e4bf071d5e) · *Fix*\
When a layer surface unmaps, Sway updates only the seats that focused it. For an exclusive surface, Sway can hand off keyboard focus to a mapped overlay on another output if the overlay belongs to the same client and also requests exclusive focus. Adapted from the second commit of [Mark Stosberg's PR #9262](https://github.com/swaywm/sway/pull/9262).

<a name="exclusive-layer-derived"></a>**10.** [**Derived layer exclusivity**](https://github.com/KogasaPls/sway/commit/2291518f4438553229925681e52f8085a833a384) · *Fix*\
Computes keyboard exclusivity directly from the focused layer so rearranging an unrelated output cannot clear it. Adapted from the first commit of [Mark Stosberg's PR #9262](https://github.com/swaywm/sway/pull/9262). Requires patches [6](#xwayland-or-focus-gate), [8](#exclusive-layer-refocus) and [9](#layer-focus-transfer-guard).

### Pointer constraints

<a name="no-constraint-hint-warp"></a>**7.** [**Pointer-constraint warp suppression**](https://github.com/KogasaPls/sway/commit/c12aa4f4d6e4165ac0a570fb31d2fb349b0691c4) · *Change*\
With `mouse_warping none`, Sway ignores a client’s suggested cursor position when releasing a pointer constraint. The default `mouse_warping output` keeps upstream behavior. Constraint hints have no separate setting.

<a name="pointer-warp-v1"></a>**16.** [**Client pointer warps**](https://github.com/KogasaPls/sway/commit/f90f9bb34b35ce90f91d7fc3a7a2b1711d3724de) · *Feature*\
Implements `wp_pointer_warp_v1`. The client holding the active pointer lock can warp the pointer even under `mouse_warping none`. Without that lock, a warp requires `mouse_warping output` or `mouse_warping container`. Every warp needs pointer focus, a valid serial issued to the client, and an uncovered destination on its surface inside any active confinement region. This raises Sway’s `wayland-protocols` build requirement to 1.45. Requires patch [7](#no-constraint-hint-warp).

## Adaptive sync

<a name="vrr-cursor-pacing"></a>**11.** [**VRR cursor pacing**](https://github.com/KogasaPls/sway/commit/99752000adfe891f1d24e34af020fd169ef45022) · *Fix*\
While adaptive sync is active on an output, Sway can defer a hardware-cursor-only refresh for up to 1/30 s after the last content frame. This fixed interval lets the next game frame carry the cursor update and reduces extra refreshes that can cause brightness swings. Requires [the wlroots scene-content query](wlroots.md#scene-content-changes).

<a name="adaptive-sync-auto"></a>**12.** [**Automatic output policy**](https://github.com/KogasaPls/sway/commit/bf49925e7c73f7efa958bb28bf5b4abd3cb74cf6) · *Feature*\
Adds `adaptive_sync auto` so Sway switches a capable display to variable refresh for a fullscreen window and returns the desktop to fixed refresh. A client's output configuration test, such as `wlr-randr --dryrun`, succeeds when the configuration would apply with a fallback that turns adaptive sync off, because the apply succeeds the same way. Requires patch [11](#vrr-cursor-pacing).

<a name="adaptive-sync-opt-in"></a>**13.** [**Per-window VRR permission**](https://github.com/KogasaPls/sway/commit/f7e7e89b74c46cf2c4351928997dcd517027c043) · *Feature*\
Narrows `adaptive_sync auto` to fullscreen windows on the active workspace with `allow_adaptive_sync yes` while the session is unlocked. The `no` and `toggle` values revoke or flip permission. See [Per-launch adaptive sync](../features/adaptive-sync.md) for matching Gamescope's launch tag. Requires patch [12](#adaptive-sync-auto).

## Fullscreen rendering

<a name="fullscreen-transaction-damage"></a>**14.** [**Fullscreen transaction damage**](https://github.com/KogasaPls/sway/commit/31ebf6e60e9801f1e86b452930cf1f00dfc8da90) · *Fix*\
Keeps the visible fullscreen subtree on its layer while Sway arranges hidden containers, so an unrelated transaction can leave an unchanged fullscreen frame on screen.

<a name="fullscreen-output-scale"></a>**15.** [**Fullscreen output scale**](https://github.com/KogasaPls/sway/commit/fc9c6e6da3f700e71d562820918714bdd3eb920a) · *Fix*\
Sends the workspace output’s preferred scale to the fullscreen window even when an opaque child surface covers it, so the client can choose the right buffer scale.

## Build and tests

<a name="meson-tests"></a>**17.** [**Headless tests in Meson**](https://github.com/KogasaPls/sway/commit/298815ce6952f3cc54ca6d7b11f0416ad71d9556) · *Change*\
Runs the adaptive-sync and fullscreen-damage tests against the configured Sway build with `meson test`. Meson reports a test as skipped when a required tool is missing. Requires patches [13](#adaptive-sync-opt-in) and [14](#fullscreen-transaction-damage).

## Reference

### Retired patches

- <a name="commit-timing"></a><!-- patch-stack:retired -->`commit-timing`: Advertised `wp_commit_timing_manager_v1` so clients could set the earliest presentation time for a surface update. The stack retired the global because none of its clients set a commit timestamp. The patch is on [`archive/commit-timing-pacing`](https://github.com/KogasaPls/sway/tree/archive/commit-timing-pacing).

## Source

Each “Requires” list names direct patch prerequisites. A patch can depend on another patch’s code or need its edits to apply the diff cleanly. A standalone topic includes those patches and their prerequisites, so it can also change unrelated behavior.

To use a single change, look for its standalone topic branch under `topic/` in the [fork's branch list](https://github.com/KogasaPls/sway/branches). It includes the change's prerequisites from this repository and may start from an earlier upstream revision.

- [Full patch series](https://github.com/KogasaPls/sway/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/sway/tree/298815ce6952f3cc54ca6d7b11f0416ad71d9556)
- [Upstream base](https://github.com/swaywm/sway/commit/2dbdca1085c3334c05c970b89b99a22f07dca4da)

# Sway

Sway is a tiling Wayland compositor built on [wlroots](wlroots.md). It arranges windows in a tree of containers, decides which surface receives keyboard and pointer input, and controls display refresh policy.

<a name="patch-topics"></a>
<a name="source-patch-prerequisites"></a>
<a name="patch-application-order"></a>
<a name="surface-timing"></a>

To apply the full stack, follow the patch numbers across sections.

## Layout

### Splits and tiling

<a name="normalize-split-wrappers"></a>**1.** [**Split normalization**](https://github.com/KogasaPls/sway/commit/0ca99b63e19461ce3e25d252f49797a1c68f3fc3) · *Change*\
After a move, Sway removes empty or redundant wrapper containers while preserving nested groups and explicit splits. A split left alone by a sibling’s move can still be undone with `split none`. This cleanup has no configuration command.

<a name="long-side-autotiling"></a>**2.** [**Long-side tiling**](https://github.com/KogasaPls/sway/commit/a0ffcbc071f48928561f86f1bdeae5bda7ba9c9e) · *Feature*

When a new tiled window joins a focused window or a one-child group, Sway chooses the longer axis of that target. If the existing row or column already runs that way, the new window joins it. A multi-child group keeps its layout and gets a sibling. A window returning from floating uses the long axis only when the last tiled focus was a window. If focus was on a group, the window joins that group.

Long-side tiling takes precedence over `default_orientation` after the first window. It leaves tabbed, stacked and fullscreen layouts alone. An explicit `split h` or `split v` on an empty workspace or its only tiled window sets the axis for the next tiled sibling. The workspace clears that choice when its last tiled window leaves. Long-side tiling has no configuration command.

Requires patch [1](#normalize-split-wrappers).

### Moves and swaps

<a name="fullscreen-split-move-crash"></a>**3.** [**Fullscreen split moves**](https://github.com/KogasaPls/sway/commit/f8c17cff3bcf129762cf84de1be6af8bd99ab3ac) · *Fix*\
Keeps a workspace-fullscreen split container intact when moving it to an empty workspace instead of unwrapping it and crashing during arrangement. Imported from [Alexander Schrab's PR #9306](https://github.com/swaywm/sway/pull/9306). Requires patch [1](#normalize-split-wrappers).

<a name="floater-content-coords"></a>**4.** [**Cross-output floating moves**](https://github.com/KogasaPls/sway/commit/a493dd29139b5ef658f8dc50f7b6b4ddea20d470) · *Fix*\
Moves a floating window's content coordinates alongside its frame when moving between outputs so popups and later resizes use the new position. Imported from [Zbyněk Lstibůrek's PR #9317](https://github.com/swaywm/sway/pull/9317).

<a name="swap-scratchpad-child-crash"></a>**5.** [**Hidden scratchpad swaps**](https://github.com/KogasaPls/sway/commit/9a2adbce538d3ffc14fa4ac02a87411e460721a5) · *Fix*\
Rejects `swap` commands targeting a child inside a hidden scratchpad container before Sway can dereference a missing workspace and crash. Imported from [Martin Trojer's PR #9311](https://github.com/swaywm/sway/pull/9311).

## Focus and input

### Keyboard focus

<a name="xwayland-or-focus-gate"></a>**6.** [**Xwayland focus gate**](https://github.com/KogasaPls/sway/commit/b78e67aafedbc991de2a000625816c5d50422ab6) · *Fix*\
While a view has keyboard focus, an X11 override-redirect window can take focus on map only if the X server reports a client process ID matching that view’s. An unknown PID keeps focus on the current view. An exclusive keyboard layer also keeps focus. Clicking the window can still focus it. The map-time rule has no configuration command.

<a name="exclusive-layer-refocus"></a>**8.** [**Exclusive-layer refocus**](https://github.com/KogasaPls/sway/commit/ca3f12aed300b74bcc65fb44bc90487f1bb75d2a) · *Fix*\
Launchers such as `fuzzel` can request exclusive keyboard focus through Wayland layer-shell. Sway avoids redundant refocusing on pointer motion so the launcher keeps the keyboard and stays open.

<a name="layer-focus-transfer-guard"></a>**9.** [**Layer focus handoff**](https://github.com/KogasaPls/sway/commit/c8f05089f7d83c4ad5e56ade3d0af0792a43aa24) · *Fix*\
When a layer surface unmaps, Sway updates only the seats that focused it. For an exclusive surface, Sway can hand off keyboard focus to a mapped overlay on another output if the overlay belongs to the same client and also requests exclusive focus. Adapted from the second commit of [Mark Stosberg's PR #9262](https://github.com/swaywm/sway/pull/9262).

<a name="exclusive-layer-derived"></a>**10.** [**Derived layer exclusivity**](https://github.com/KogasaPls/sway/commit/8130ad63b4f7237bf4bdf9f8c4ec5ddabb3f405b) · *Fix*\
Computes keyboard exclusivity directly from the focused layer. Rearranging another output or moving the pointer over an interactive panel preserves an exclusive launcher’s keyboard focus. Adapted from the first commit of [Mark Stosberg's PR #9262](https://github.com/swaywm/sway/pull/9262). Requires patches [6](#xwayland-or-focus-gate), [8](#exclusive-layer-refocus) and [9](#layer-focus-transfer-guard).

### Pointer constraints

<a name="no-constraint-hint-warp"></a>**7.** [**Pointer-constraint warp suppression**](https://github.com/KogasaPls/sway/commit/45f9ad76f950e58b9f02e5328aae368022aeed07) · *Change*\
With `mouse_warping none`, Sway ignores a client’s suggested cursor position when releasing a pointer constraint. The default `mouse_warping output` keeps upstream behavior. Constraint hints have no separate setting.

<a name="pointer-warp-v1"></a>**16.** [**Client pointer warps**](https://github.com/KogasaPls/sway/commit/edeff2dbb3bdc8c48b1396dfe15b6d01fe385db3) · *Feature*\
Implements `wp_pointer_warp_v1`. The client holding the active pointer lock can warp the pointer even under `mouse_warping none`. Without that lock, a warp requires `mouse_warping output` or `mouse_warping container`. Every warp needs pointer focus, a valid serial issued to the client, and an uncovered destination on its surface inside any active confinement region. During a drag, Sway checks the target against the current surface position. This raises Sway’s `wayland-protocols` build requirement to 1.45. Requires patch [7](#no-constraint-hint-warp).

### Key bindings

<a name="notify-release"></a>**18.** [**Key-release notifications**](https://github.com/KogasaPls/sway/commit/aea7459d2cbeba03475bd36c075b32a27e391df4) · *Feature*\
Adds `--notify-release` to `bindsym` and `bindcode` for a press binding with one keyboard key. The command runs once on press. Subscribers to binding events over IPC then receive a `release` event when that key is released, even if other keys, modifiers, focus, lock state or the binding mode change first. Removing the keyboard or the binding also ends the press. A shortcut portal can use one such binding for a hold-to-talk action.

## Adaptive sync

<a name="vrr-cursor-pacing"></a>**11.** [**VRR cursor pacing**](https://github.com/KogasaPls/sway/commit/bc7902975014cc135ca65847c101d098fb8186f1) · *Fix*\
Under adaptive sync, Sway can defer a hardware cursor update until the next content frame or 1/30 s after the last one. This reduces extra refreshes that can cause brightness swings. On an idle output, Sway sets the repaint timer for that deadline to avoid checking the scene every refresh. A frame callback request can bring the timer forward, and new content can repaint immediately. Requires [the wlroots scene-content query](wlroots.md#scene-content-changes).

<a name="adaptive-sync-auto"></a>**12.** [**Automatic output policy**](https://github.com/KogasaPls/sway/commit/0fefe32b8be5b91215cd05c630bd9d62ed35d138) · *Feature*\
Adds `adaptive_sync auto` so Sway switches a capable display to variable refresh for a fullscreen window and returns the desktop to fixed refresh. A global fullscreen change takes effect when Sway arranges the new scene. A configuration test such as `wlr-randr --dryrun` succeeds if the configuration would apply with adaptive sync turned off as a fallback. Requires patch [11](#vrr-cursor-pacing).

<a name="adaptive-sync-opt-in"></a>**13.** [**Per-window VRR permission**](https://github.com/KogasaPls/sway/commit/59051141a82c132cd735115915b29513903c13de) · *Feature*\
Narrows `adaptive_sync auto` to permitted fullscreen windows on the active workspace while the session is unlocked. Grant permission with `allow_adaptive_sync yes`, revoke it with `no` or flip it with `toggle`. Permission follows the window between outputs and expires when it unmaps. See [Per-launch adaptive sync](../features/adaptive-sync.md) for matching Gamescope’s launch tag. Requires patch [12](#adaptive-sync-auto).

## Fullscreen rendering

<a name="fullscreen-transaction-damage"></a>**14.** [**Fullscreen transaction damage**](https://github.com/KogasaPls/sway/commit/5fec492ff4eda37ee36879598d709c20413a9b46) · *Fix*\
Keeps the visible fullscreen subtree on its layer while Sway arranges hidden containers, so an unrelated transaction can leave an unchanged fullscreen frame on screen.

<a name="fullscreen-output-scale"></a>**15.** [**Fullscreen output scale**](https://github.com/KogasaPls/sway/commit/c6ea1a6e26d6d0a00088f1caeb69315a7bd10d05) · *Fix*\
Sends the workspace output’s preferred scale to the fullscreen window even when an opaque child surface covers it, so the client can choose the right buffer scale.

## Build and tests

<a name="meson-tests"></a>**17.** [**Policy and headless session tests in Meson**](https://github.com/KogasaPls/sway/commit/bbeeabfe523c8ae2aa1f597f5fa6e944f7fe5650) · *Change*\
Runs the adaptive-sync policy test without starting a compositor. The policy test and fullscreen-damage logger use the wlroots dependency selected when Meson configured Sway. `meson test` also runs two headless session tests for adaptive sync and fullscreen damage, skipping each when its prerequisites are missing. Requires patches [13](#adaptive-sync-opt-in) and [14](#fullscreen-transaction-damage).

## Reference

### Retired patches

- <a name="commit-timing"></a><!-- patch-stack:retired -->`commit-timing`: Advertised `wp_commit_timing_manager_v1` so clients could set the earliest presentation time for a surface update. The stack retired the global because none of its clients set a commit timestamp. The patch is on [`archive/commit-timing-pacing`](https://github.com/KogasaPls/sway/tree/archive/commit-timing-pacing).

## Source

Each “Requires” list names direct patch prerequisites. A patch can depend on another patch’s code or need its edits to apply the diff cleanly. A standalone topic includes those patches and their prerequisites, so it can also change unrelated behavior.

To use a single change, look for its standalone topic branch under `topic/` in the [fork's branch list](https://github.com/KogasaPls/sway/branches). It includes the change's prerequisites from this repository and may start from an earlier upstream revision.

- [Full patch series](https://github.com/KogasaPls/sway/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/sway/tree/aea7459d2cbeba03475bd36c075b32a27e391df4)
- [Upstream base](https://github.com/swaywm/sway/commit/80c60d57d48a7e33f2cf4607c92d14dfe9e967a3)

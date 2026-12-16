# Sway

Sway is a tiling Wayland compositor built on [wlroots](wlroots.md). It arranges windows in a tree of containers, decides which surface receives keyboard and pointer input, and controls display refresh policy.

<a name="patch-topics"></a>
<a name="source-patch-prerequisites"></a>
<a name="patch-application-order"></a>
<a name="surface-timing"></a>

To apply the full stack, follow the patch numbers across sections.

## Layout

### Splits and tiling

<a name="normalize-split-wrappers"></a>**1.** [**Split normalization**](https://github.com/KogasaPls/sway/commit/b6466046c35efe33c805e38bcee36cb0820e56ce) · *Change*\
After a move, Sway removes empty or redundant wrapper containers while preserving nested groups and explicit splits. A split left alone by a sibling’s move can still be undone with `split none`. This cleanup has no configuration command.

<a name="long-side-autotiling"></a>**2.** [**Long-side tiling**](https://github.com/KogasaPls/sway/commit/6cf1babb36c22838d9cff9847e4a089a14bbbbd2) · *Feature*

When a new tiled window joins a focused window or a one-child group, Sway chooses the longer axis of that target. If the existing row or column already runs that way, the new window joins it. A multi-child group keeps its layout and gets a sibling. A window returning from floating uses the long axis only when the last tiled focus was a window. If focus was on a group, the window joins that group.

Long-side tiling takes precedence over `default_orientation` after the first window. It leaves tabbed, stacked and fullscreen layouts alone. An explicit `split h` or `split v` on an empty workspace or its only tiled window sets the axis for the next tiled sibling. The workspace clears that choice when its last tiled window leaves. Long-side tiling has no configuration command.

Requires patch [1](#normalize-split-wrappers).

### Moves and swaps

<a name="fullscreen-split-move-crash"></a>**3.** [**Fullscreen split moves**](https://github.com/KogasaPls/sway/commit/ef56a46873ed7c874df03f96af441d71ab85a134) · *Fix*\
Keeps a workspace-fullscreen split container intact when moving it to an empty workspace instead of unwrapping it and crashing during arrangement. Imported from [Alexander Schrab's PR #9306](https://github.com/swaywm/sway/pull/9306). Requires patch [1](#normalize-split-wrappers).

<a name="floater-content-coords"></a>**4.** [**Cross-output floating moves**](https://github.com/KogasaPls/sway/commit/7eb4ee67d16ec6700e0f2cab8200eb9a4dbbdb95) · *Fix*\
Moves a floating window's content coordinates alongside its frame when moving between outputs so popups and later resizes use the new position. Imported from [Zbyněk Lstibůrek's PR #9317](https://github.com/swaywm/sway/pull/9317).

<a name="swap-scratchpad-child-crash"></a>**5.** [**Hidden scratchpad swaps**](https://github.com/KogasaPls/sway/commit/9770f3a8ec52819292549fd7b3fdce5e1bae9452) · *Fix*\
Rejects `swap` commands targeting a child inside a hidden scratchpad container before Sway can dereference a missing workspace and crash. Imported from [Martin Trojer's PR #9311](https://github.com/swaywm/sway/pull/9311).

## Focus and input

### Keyboard focus

<a name="xwayland-or-focus-gate"></a>**6.** [**Xwayland focus gate**](https://github.com/KogasaPls/sway/commit/07324e2d133526c1dc992469dba42f6828f13d5e) · *Fix*\
While a view has keyboard focus, an X11 override-redirect window can take focus on map only if the X server reports a client process ID matching that view’s. An unknown PID keeps focus on the current view. An exclusive keyboard layer also keeps focus. Clicking the window can still focus it. The map-time rule has no configuration command.

<a name="exclusive-layer-refocus"></a>**8.** [**Exclusive-layer refocus**](https://github.com/KogasaPls/sway/commit/7e298b3fd303a226c1b2502b9818dcd983faf5e2) · *Fix*\
Launchers such as `fuzzel` can request exclusive keyboard focus through Wayland layer-shell. Sway avoids redundant refocusing on pointer motion so the launcher keeps the keyboard and stays open.

<a name="layer-focus-transfer-guard"></a>**9.** [**Layer focus handoff**](https://github.com/KogasaPls/sway/commit/3e8aa4b2339abfc9cf44ef78414d4782bd372959) · *Fix*\
When a layer surface unmaps, Sway updates only the seats that focused it. For an exclusive surface, Sway can hand off keyboard focus to a mapped overlay on another output if the overlay belongs to the same client and also requests exclusive focus. Adapted from the second commit of [Mark Stosberg's PR #9262](https://github.com/swaywm/sway/pull/9262).

<a name="exclusive-layer-derived"></a>**10.** [**Derived layer exclusivity**](https://github.com/KogasaPls/sway/commit/d53740beba561a212f612a99434e628d2e55ab30) · *Fix*\
Computes keyboard exclusivity directly from the focused layer. Rearranging another output or moving the pointer over an interactive panel preserves an exclusive launcher’s keyboard focus. Adapted from the first commit of [Mark Stosberg's PR #9262](https://github.com/swaywm/sway/pull/9262). Requires patches [6](#xwayland-or-focus-gate), [8](#exclusive-layer-refocus) and [9](#layer-focus-transfer-guard).

### Pointer constraints

<a name="no-constraint-hint-warp"></a>**7.** [**Pointer-constraint warp suppression**](https://github.com/KogasaPls/sway/commit/4ff1c1ff8e6c0d6103b9c47589e1b2f00715cabf) · *Change*\
With `mouse_warping none`, Sway ignores a client’s suggested cursor position when releasing a pointer constraint. The default `mouse_warping output` keeps upstream behavior. Constraint hints have no separate setting.

<a name="pointer-warp-v1"></a>**16.** [**Client pointer warps**](https://github.com/KogasaPls/sway/commit/61e319ce7080accc9417f4d6878ef2c67516355e) · *Feature*\
Implements `wp_pointer_warp_v1`. The client holding the active pointer lock can warp the pointer even under `mouse_warping none`. Without that lock, a warp requires `mouse_warping output` or `mouse_warping container`. Every warp needs pointer focus, a valid serial issued to the client, and an uncovered destination on its surface inside any active confinement region. During a drag, Sway checks the target against the current surface position. This raises Sway’s `wayland-protocols` build requirement to 1.45. Requires patch [7](#no-constraint-hint-warp).

### Key bindings

<a name="notify-release"></a>**18.** [**Key-release notifications**](https://github.com/KogasaPls/sway/commit/61e2b82fa855464d0514228089b186794944cadc) · *Feature*\
Adds `--notify-release` to `bindsym` and `bindcode` for a press binding with one keyboard key. The command runs once on press. Subscribers to binding events over IPC then receive a `release` event when that key is released, even if other keys, modifiers, focus, lock state or the binding mode change first. Removing the keyboard or the binding also ends the press. A shortcut portal can use one such binding for a hold-to-talk action.

## Adaptive sync

<a name="vrr-cursor-pacing"></a>**11.** [**VRR cursor pacing**](https://github.com/KogasaPls/sway/commit/52ca0a2293e5b3685179ccbed29ea55804bde3b7) · *Fix*\
Under adaptive sync, Sway can defer a hardware cursor update until the next content frame or 1/30 s after the last one. This reduces extra refreshes that can cause brightness swings. On an idle output, Sway sets the repaint timer for that deadline to avoid checking the scene every refresh. A frame callback request can bring the timer forward, and new content can repaint immediately. Requires [the wlroots scene-content query](wlroots.md#scene-content-changes).

<a name="adaptive-sync-auto"></a>**12.** [**Automatic output policy**](https://github.com/KogasaPls/sway/commit/1580d707b02cd9d0864b8c58094981fa0991b08e) · *Feature*\
Adds `adaptive_sync auto` so Sway switches a capable display to variable refresh for a fullscreen window and returns the desktop to fixed refresh. A global fullscreen change takes effect when Sway arranges the new scene. A configuration test such as `wlr-randr --dryrun` succeeds if the configuration would apply with adaptive sync turned off as a fallback. Requires patch [11](#vrr-cursor-pacing).

<a name="adaptive-sync-opt-in"></a>**13.** [**Per-window VRR permission**](https://github.com/KogasaPls/sway/commit/c7f78138363ee99a590ae8cfbd6ed6d3e58f5758) · *Feature*\
Narrows `adaptive_sync auto` to permitted fullscreen windows on the active workspace while the session is unlocked. Grant permission with `allow_adaptive_sync yes`, revoke it with `no` or flip it with `toggle`. Permission follows the window between outputs and expires when it unmaps. See [Per-launch adaptive sync](../features/adaptive-sync.md) for matching Gamescope’s launch tag. Requires patch [12](#adaptive-sync-auto).

## Fullscreen rendering

<a name="fullscreen-transaction-damage"></a>**14.** [**Fullscreen transaction damage**](https://github.com/KogasaPls/sway/commit/53fc550151a8738f085f9216d0f229dd8fb233e3) · *Fix*\
Keeps the visible fullscreen subtree on its layer while Sway arranges hidden containers, so an unrelated transaction can leave an unchanged fullscreen frame on screen.

<a name="fullscreen-output-scale"></a>**15.** [**Fullscreen output scale**](https://github.com/KogasaPls/sway/commit/33af7c968346d17770bb07b52d99f92ab0db31e3) · *Fix*\
Sends the workspace output’s preferred scale to the fullscreen window even when an opaque child surface covers it, so the client can choose the right buffer scale.

## Build and tests

<a name="meson-tests"></a>**17.** [**Policy and headless session tests in Meson**](https://github.com/KogasaPls/sway/commit/0440d9d2e4f9d95562970d960b29fbb6727dc68f) · *Change*\
Runs the adaptive-sync policy test without starting a compositor. The policy test and fullscreen-damage logger use the wlroots dependency selected when Meson configured Sway. `meson test` also runs two headless session tests for adaptive sync and fullscreen damage, skipping each when its prerequisites are missing. Requires patches [13](#adaptive-sync-opt-in) and [14](#fullscreen-transaction-damage).

<a name="libinput-tap-map-lrn"></a>**19.** [**libinput 1.33 tap map**](https://github.com/KogasaPls/sway/commit/fa67d8e8e52e5a16981b87f5115d7d2c161a9808) · *Fix*\
Lets Sway build against libinput 1.33, whose new `lrn` tap button map otherwise fails Sway’s strict switch warnings. With libinput 1.33, `tap_button_map lrn` maps one and two finger taps to left and right click and makes a three finger tap send no button, and IPC reports the map as `lrn`. Older libinput builds as before.

## Reference

### Retired patches

- <a name="commit-timing"></a><!-- patch-stack:retired -->`commit-timing`: Advertised `wp_commit_timing_manager_v1` so clients could set the earliest presentation time for a surface update. The stack retired the global because none of its clients set a commit timestamp. The patch is on [`archive/commit-timing-pacing`](https://github.com/KogasaPls/sway/tree/archive/commit-timing-pacing).

## Source

Each “Requires” list names direct patch prerequisites. A patch can depend on another patch’s code or need its edits to apply the diff cleanly. A standalone topic includes those patches and their prerequisites, so it can also change unrelated behavior.

To use a single change, look for its standalone topic branch under `topic/` in the [fork's branch list](https://github.com/KogasaPls/sway/branches). It includes the change's prerequisites from this repository and may start from an earlier upstream revision.

- [Full patch series](https://github.com/KogasaPls/sway/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/sway/tree/fa67d8e8e52e5a16981b87f5115d7d2c161a9808)
- [Upstream base](https://github.com/swaywm/sway/commit/31fd3b959903d3794d2d1616450fc14237d30216)

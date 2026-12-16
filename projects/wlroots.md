# wlroots

wlroots is the Wayland compositor library [Sway](sway.md) uses to accept client buffers, compose a scene, and drive displays.

<a name="patch-topics"></a>
<a name="source-patch-prerequisites"></a>
<a name="patch-application-order"></a>

To apply the full stack, follow the patch numbers across sections.

<a name="commit-timing"></a>
## Frame scheduling

### Buffer synchronization

In upstream wlroots, one window’s unfinished GPU work can hold up redraws even on other monitors. These patches move the readiness check to that window’s update. The desktop can repaint with the window’s previous frame while the application is still drawing, and a finished frame can join the repaint without an extra wait for the compositor’s own previous draw.

<a name="environment-flag-defaults"></a>**1.** [**Default-enabled environment flags**](https://github.com/KogasaPls/wlroots/commit/c6f7f8cc6ba79569ad18cb425228b94b5efbbf6c) · *Change*\
Allows internal boolean environment helpers to specify a caller-chosen default when a variable is unset or unrecognized, which fence deferral uses to default on.

<a name="committed-sync-points"></a>**2.** [**Committed sync-point retention**](https://github.com/KogasaPls/wlroots/commit/2b56896848c3eb1b5cc11a358d6de99e17591faf) · *Fix*\
Keeps committed acquire and release points attached to queued buffers even if the client destroys or recreates its per-surface `linux-drm-syncobj-v1` object.

<a name="explicit-buffer-acquires"></a>**3.** [**Explicit acquire deferral**](https://github.com/KogasaPls/wlroots/commit/b6a75e93012bdad30afd5d0cd6dcb366583c54f5) · *Change*

By default, wlroots waits for an explicit acquire fence to signal before applying a surface update. Upstream waits only until the fence exists. Set `WLR_COMMIT_FENCE_DEFERRAL=0` at compositor startup to restore upstream scheduling.

Each surface can have eight attachments waiting on fences at once. The waits can account for up to 256 MiB of estimated buffer storage and 64 fence descriptors per client, or 512 MiB and 512 descriptors across the display. Reusing the same buffer on one surface counts its storage once while those waits overlap.

Ready buffers can queue behind a wait without using that budget. A separate limit counts cached updates blocked by fences, including updates without a buffer. It allows 32 per surface, 512 per client and 4096 per display.

Under pressure, wlroots can discard a superseded attachment and mark the update with `WLR_SURFACE_STATE_BUFFER_DISCARDED`. For a synchronized transaction it retires the discarded waits together and keeps the displayed child positions and stacking until the replacement applies. If the transaction exceeds the budget and cannot be discarded as a unit, wlroots can disconnect the client with an implementation error.

Requires patches [1](#environment-flag-defaults) and [2](#committed-sync-points).

<a name="implicit-buffer-acquires"></a>**4.** [**Implicit DMA-BUF fence deferral**](https://github.com/KogasaPls/wlroots/commit/eba94823334ab6fd1e9b0d9981e49466d429bf32) · *Change*\
When a DMA-BUF has no explicit acquire point, wlroots keeps the previous frame on screen until the implicit fences signal. If inspection, wait setup or the wait itself fails, wlroots discards an independent attachment. For a synchronized update, the same failure can disconnect the client with an implementation error. Kernels without sync-file export skip implicit deferral. Requires patch [3](#explicit-buffer-acquires).

<a name="renderer-owned-fences"></a>**5.** [**Renderer fence exclusion**](https://github.com/KogasaPls/wlroots/commit/50df505c276fe3c50fbeb1fdccc3ba3b9e2c0209) · *Fix*\
Skips the implicit wait when the only pending fence on a client DMA-BUF came from the compositor’s previous render pass. Only the Vulkan renderer supplies its fence through the new `wlr_renderer_impl.get_submit_sync_file` hook. Requires patch [4](#implicit-buffer-acquires).

## Output updates

<a name="scene-updates"></a>
### Scene damage

<a name="scene-content-changes"></a>**6.** [**Scene-content query**](https://github.com/KogasaPls/wlroots/commit/34ba0d6e76c42e5c3e97d98e5cf55e9975bf0649) · *Feature*\
Adds `wlr_scene_output_content_changed()` so Sway can distinguish a content frame from a cursor-only update during [VRR cursor pacing](sway.md#vrr-cursor-pacing). A scene gamma lookup table stays pending until applied. If a late commit restores an older hardware table, wlroots schedules a frame to reapply the current one.

<a name="fractional-damage-bounds"></a>**10.** [**Fractional-scale damage clipping**](https://github.com/KogasaPls/wlroots/commit/96d616e5be156a70a83ecb0aaef1e1d012540dfa) · *Fix*\
Clips filter padding to the drawn buffer. At fractional scale, recoloring a rectangle visible only on a neighboring output avoids a repaint on this one, even when rounding reaches its last pixel. Moving a rectangle or changing its opacity still repaints exposed content at the edge. Requires patch [8](#output-image-description).

### Output color

<a name="output-image-description"></a>**8.** [**Output color-change notifications**](https://github.com/KogasaPls/wlroots/commit/f576f73c661f8a494cb748b1e8237d4522695dbd) · *Fix*\
Recomputes the preferred color image description for surfaces visible on an output when its color state changes in place. A fully covered parent can miss the update. [Gamescope follows the visible plane](gamescope.md#nested-connector-timing) so a child covering the window can supply the new preference.

### Hardware cursors

<a name="disabled-cursor-plane"></a>**7.** [**Disabled cursor-plane omission**](https://github.com/KogasaPls/wlroots/commit/7be984a674aac77e9f6fdedfd0d263e9122ec2a7) · *Fix*\
Leaves an already-disabled DRM cursor plane out of non-modeset atomic commits while the cursor stays hidden, avoiding `-EBUSY` flip failures under adaptive sync on `amdgpu`.

<a name="prescaled-cursor-buffer"></a>**9.** [**Pre-scaled cursor dimensions**](https://github.com/KogasaPls/wlroots/commit/c5fcff8d9abf44736e39fd5d11be890c43c48844) · *Fix*\
At fractional scale, keeps a full cursor buffer at its pixel size when both viewport dimensions match the nearest logical sizes. At 1.5×, a 64×64-pixel cursor with a 43×43 logical viewport then fits a 64×64 hardware cursor plane. A cropped source or a different requested size keeps its viewport scaling.

## Client compatibility

<a name="xdg-foreign-dead-handle"></a>**11.** [**Non-toplevel surface export**](https://github.com/KogasaPls/wlroots/commit/70aa31491e86d2629685b09971902e230fd3e800) · *Change*\
Answers an `xdg-foreign` export of a surface that is not an `xdg_toplevel`, such as a layer surface, with a handle that names nothing. Upstream follows the protocol and disconnects the client with a fatal error, which closes an application that exports an overlay surface as the parent window of a portal request. The client stays connected, and importing the handle reports `destroyed` at once. Passing a child that is not a toplevel to `set_parent_of` remains an error.

## Reference

### Runtime switches

#### Environment variables

| Setting | Effect | Patch |
| --- | --- | --- |
| `WLR_COMMIT_FENCE_DEFERRAL=0` | Restore upstream fence scheduling. wlroots reads this setting once per process. | [Explicit acquire deferral](#explicit-buffer-acquires) |

### Retired patches

- <a name="monotonic-nanoseconds"></a><!-- patch-stack:retired -->`monotonic-nanoseconds`: Read the monotonic clock in nanoseconds for `commit-timing-v1`. Imported from [Sergio Gómez’s wlroots merge request !4617](https://gitlab.freedesktop.org/wlroots/wlroots/-/merge_requests/4617) without changes. The helper retired with the timer because no client in the stack set a commit timestamp. The series is on [`archive/commit-timing-pacing`](https://github.com/KogasaPls/wlroots/tree/archive/commit-timing-pacing).
- <a name="timed-surface-commits"></a><!-- patch-stack:retired -->`timed-surface-commits`: Held timestamped surface commits until their exact targets and kept them queued if the client destroyed the timer object. Adapted from [Sergio Gómez’s wlroots merge request !4617](https://gitlab.freedesktop.org/wlroots/wlroots/-/merge_requests/4617). Retired because no client in the stack set a commit timestamp. The series is on [`archive/commit-timing-pacing`](https://github.com/KogasaPls/wlroots/tree/archive/commit-timing-pacing).
- <a name="timer-primary-output"></a><!-- patch-stack:retired -->`timer-primary-output`: Associated each scene timer with the surface’s primary output for diagnostics. Adapted from [Sergio Gómez’s wlroots merge request !4617](https://gitlab.freedesktop.org/wlroots/wlroots/-/merge_requests/4617) with a separate destroy listener for each timer. Retired with the timer because no client in the stack set a commit timestamp. The series is on [`archive/commit-timing-pacing`](https://github.com/KogasaPls/wlroots/tree/archive/commit-timing-pacing).

## Source

Each “Requires” list names direct patch prerequisites. A patch can depend on another patch’s code or need its edits to apply the diff cleanly. Apply a patch with its listed prerequisites and their prerequisites.

- [Full patch series](https://github.com/KogasaPls/wlroots/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/wlroots/tree/70aa31491e86d2629685b09971902e230fd3e800)
- [Upstream base](https://gitlab.freedesktop.org/wlroots/wlroots/-/commit/7fc0a1069adbe95246dbabda8700ea6f708cc506)

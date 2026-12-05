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

<a name="environment-flag-defaults"></a>**1.** [**Default-enabled environment flags**](https://github.com/KogasaPls/wlroots/commit/1812523ec520114babcbbb597f943dae4ca8670f) · *Change*\
Allows internal boolean environment helpers to specify a caller-chosen default when a variable is unset or unrecognized, which fence deferral uses to default on.

<a name="committed-sync-points"></a>**2.** [**Committed sync-point retention**](https://github.com/KogasaPls/wlroots/commit/92d4461b4e3b1567e1c15652eca68ef6b312fcb2) · *Fix*\
Keeps committed acquire and release points attached to queued buffers even if the client destroys or recreates its per-surface `linux-drm-syncobj-v1` object.

<a name="explicit-buffer-acquires"></a>**3.** [**Explicit acquire deferral**](https://github.com/KogasaPls/wlroots/commit/ad374845b4b256188bcff07a3b502d5ca2232464) · *Change*\
By default, wlroots waits for a client’s explicit acquire fence to signal before applying the surface update. Upstream waits only until the fence exists. Deferral keeps synchronized subsurfaces paired with their parent commit. Set `WLR_COMMIT_FENCE_DEFERRAL=0` at compositor startup to restore upstream fence scheduling. A surface may hold eight deferred buffers. The limits per client are 256 MiB and 64 fence descriptors, with 512 MiB and 512 descriptors across all clients. Over budget, wlroots can discard a buffer, mark the update with `WLR_SURFACE_STATE_BUFFER_DISCARDED`, and leave the previous frame on screen. If a synchronized transaction fits neither the budget nor the rules for discarding a whole transaction, wlroots disconnects the client with an implementation error. Requires patches [1](#environment-flag-defaults) and [2](#committed-sync-points).

<a name="implicit-buffer-acquires"></a>**4.** [**Implicit DMA-BUF fence deferral**](https://github.com/KogasaPls/wlroots/commit/a5a647f294c9a2e99af012098aee5f9720c24e73) · *Change*\
When a DMA-BUF has no explicit acquire point, wlroots keeps the previous buffer on screen until its implicit fences signal. If the fences cannot be read or the wait fails, wlroots drops the new buffer. Kernels without sync-file export skip implicit deferral. Requires patch [3](#explicit-buffer-acquires).

<a name="renderer-owned-fences"></a>**5.** [**Renderer fence exclusion**](https://github.com/KogasaPls/wlroots/commit/9984fe5181ebd20168f61c3845903c021c17f14d) · *Fix*\
Skips the implicit wait when the only pending fence on a client DMA-BUF came from the compositor’s previous render pass. Only the Vulkan renderer supplies its fence through the new `wlr_renderer_impl.get_submit_sync_file` hook. Requires patch [4](#implicit-buffer-acquires).

## Output updates

<a name="scene-updates"></a>
### Scene damage

<a name="scene-content-changes"></a>**6.** [**Scene-content query**](https://github.com/KogasaPls/wlroots/commit/a71ca0dbfa0bd434c9c23e3a418ffea5d1133fd0) · *Feature*\
Adds `wlr_scene_output_content_changed()` so Sway can distinguish a content frame from a cursor-only update during [VRR cursor pacing](sway.md#vrr-cursor-pacing). A gamma lookup-table change stays pending until an output commit applies it, including when a previously prepared output state is rejected or abandoned.

<a name="fractional-damage-bounds"></a>**10.** [**Fractional-scale damage clipping**](https://github.com/KogasaPls/wlroots/commit/79527358810b388e81f4ff42d7259dac60c1c78d) · *Fix*\
Clips filter padding to the drawn buffer. When an output’s physical size does not divide evenly by its scale, a change wholly on its neighbor no longer schedules a repaint just because rounding reaches its last pixel. Edge pixels still repaint when content spanning the boundary changes or is uncovered. Requires patch [8](#output-image-description).

### Output color

<a name="output-image-description"></a>**8.** [**Output color-change notifications**](https://github.com/KogasaPls/wlroots/commit/394ef3c7602e0308a0a6dc67ae910acab74dc494) · *Fix*\
Recomputes the preferred color image description for surfaces on an output when its color state changes in place, letting a fullscreen window learn that HDR turned on without moving between displays.

### Hardware cursors

<a name="disabled-cursor-plane"></a>**7.** [**Disabled cursor-plane omission**](https://github.com/KogasaPls/wlroots/commit/8b836d15dc9be31f621d70a2a553d31a868c0a79) · *Fix*\
Leaves an already-disabled DRM cursor plane out of non-modeset atomic commits while the cursor stays hidden, avoiding `-EBUSY` flip failures under adaptive sync on `amdgpu`.

<a name="prescaled-cursor-buffer"></a>**9.** [**Pre-scaled cursor dimensions**](https://github.com/KogasaPls/wlroots/commit/e26acbfec6fde7a4d7db7049a1a97c7f37ff40ce) · *Fix*\
Keeps a pre-scaled cursor buffer at its exact pixel size. At 1.5× scale, expressing a 64×64-pixel buffer as 43×43 logical pixels would round back to 65×65 output pixels, exceeding the 64×64 hardware cursor plane. Keeping the original size preserves direct scanout on `amdgpu`.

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
- [Cataloged revision](https://github.com/KogasaPls/wlroots/tree/79527358810b388e81f4ff42d7259dac60c1c78d)
- [Upstream base](https://gitlab.freedesktop.org/wlroots/wlroots/-/commit/e80d121ff070bd7337efc02ddbd138a989b71ab8)

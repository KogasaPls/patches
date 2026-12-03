# wlroots

wlroots is the Wayland compositor library [Sway](sway.md) uses to accept client buffers, compose a scene, and drive displays.

## Patch topics

<details><summary>

### Frame scheduling ###

Deferring surface commits on explicit and implicit GPU fences, plus `commit-timing-v1` presentation deadlines.

</summary>

A client can commit a buffer while the GPU is still writing to it, and can also ask that an update appear no earlier than a target timestamp. wlroots waits for both conditions before applying the update while continuing to display the previous frame.

#### Buffer synchronization

[Default-enabled environment flags](#environment-flag-defaults), [Committed sync-point retention](#committed-sync-points), [Explicit acquire deferral](#explicit-buffer-acquires), [Implicit DMA-BUF fence deferral](#implicit-buffer-acquires), [Renderer fence exclusion](#renderer-owned-fences)

#### Commit timing

[Monotonic nanosecond clock](#monotonic-nanoseconds), [Timestamped surface commits](#timed-surface-commits), [Timer output tracking](#timer-primary-output)

</details>

<details><summary>

### Output updates ###

Scene-versus-cursor damage queries, HDR output notifications, fractional-scale damage bounds, and hardware cursors.

</summary>

#### Scene updates

[Scene-content query](#scene-content-changes), [Output color-change notifications](#output-image-description), [Fractional-scale damage clipping](#fractional-damage-bounds)

#### Hardware cursors

[Disabled cursor-plane omission](#disabled-cursor-plane), [Pre-scaled cursor dimensions](#prescaled-cursor-buffer)

</details>

<a name="reference"></a>
<a name="source-patch-prerequisites"></a>
<a name="patches"></a>
## Patch application order

| Position | Patch | Change | Direct prerequisites |
| --- | --- | --- | --- |
| 1 | <a name="environment-flag-defaults"></a>[Default-enabled environment flags](https://github.com/KogasaPls/wlroots/commit/1812523ec520114babcbbb597f943dae4ca8670f) | Allows internal boolean environment helpers to specify a caller-chosen default when a variable is unset or unrecognized, which fence deferral uses to default on. | — |
| 2 | <a name="committed-sync-points"></a>[Committed sync-point retention](https://github.com/KogasaPls/wlroots/commit/92d4461b4e3b1567e1c15652eca68ef6b312fcb2) | Keeps committed acquire and release points attached to queued buffers even if the client destroys or recreates its per-surface `linux-drm-syncobj-v1` object. | — |
| 3 | <a name="explicit-buffer-acquires"></a>[Explicit acquire deferral](https://github.com/KogasaPls/wlroots/commit/4eb259ed613c3c977b1b4e83ef9212bb972ac202) | Holds a surface update until the client's explicit acquire fence signals, keeping synchronized child subsurfaces paired with the parent commit they belong to. | [1. Default-enabled environment flags](#environment-flag-defaults), [2. Committed sync-point retention](#committed-sync-points) |
| 4 | <a name="implicit-buffer-acquires"></a>[Implicit DMA-BUF fence deferral](https://github.com/KogasaPls/wlroots/commit/a533d84cd74c63ee879135eb518429b55695ea49) | Defers applying an attached DMA-BUF with an unsignaled implicit fence when no explicit acquire point is supplied, keeping the previous buffer on screen while waiting. | [3. Explicit acquire deferral](#explicit-buffer-acquires) |
| 5 | <a name="renderer-owned-fences"></a>[Renderer fence exclusion](https://github.com/KogasaPls/wlroots/commit/a7c919c6ac33d6f9c6c5f372af62d1f214abbf38) | Skips that implicit wait when the only pending fence on a client DMA-BUF came from the compositor's own previous render pass. | [4. Implicit DMA-BUF fence deferral](#implicit-buffer-acquires) |
| 6 | <a name="scene-content-changes"></a>[Scene-content query](https://github.com/KogasaPls/wlroots/commit/d788abf1c57ca49330c62ad31068a1c9b0e535fe) | Adds `wlr_scene_output_content_changed()` to report scene damage and pending gamma changes so Sway can distinguish a content frame from a cursor-only update during [VRR cursor pacing](sway.md#vrr-cursor-pacing). | — |
| 7 | <a name="disabled-cursor-plane"></a>[Disabled cursor-plane omission](https://github.com/KogasaPls/wlroots/commit/e306f108f3f96eb18a7e5fc5eda497a846c031ed) | Leaves an already-disabled DRM cursor plane out of non-modeset atomic commits while the cursor stays hidden, avoiding `-EBUSY` flip failures under adaptive sync on `amdgpu`. | — |
| 8 | <a name="output-image-description"></a>[Output color-change notifications](https://github.com/KogasaPls/wlroots/commit/b1ff72165a03ed8d4703f118c446de3f59f3baeb) | Recomputes the preferred color image description for surfaces on an output when its color state changes in place, letting a fullscreen window learn that HDR turned on without moving between displays. | — |
| 9 | <a name="monotonic-nanoseconds"></a>[Monotonic nanosecond clock](https://github.com/KogasaPls/wlroots/commit/70135457f8a1e876c3712e89988a210b627b5f0c) | Provides the nanosecond monotonic clock helper used to compare `commit-timing-v1` targets against the current time. | — |
| 10 | <a name="timed-surface-commits"></a>[Timestamped surface commits](https://github.com/KogasaPls/wlroots/commit/c48017f6176370c33fe97362c5464b8b70433434) | Implements `commit-timing-v1`, holding a surface commit until its requested presentation time while preserving queue order even if a later commit specifies an earlier deadline. Pending acquire fences still gate presentation. | [4. Implicit DMA-BUF fence deferral](#implicit-buffer-acquires), [6. Scene-content query](#scene-content-changes), [9. Monotonic nanosecond clock](#monotonic-nanoseconds) |
| 11 | <a name="timer-primary-output"></a>[Timer output tracking](https://github.com/KogasaPls/wlroots/commit/f9ac624a94a30220f232e4bb7a2a1f5af51c2f4b) | Associates each scene commit timer with the surface's primary output for diagnostics while still enforcing deadlines before an output is assigned. | [10. Timestamped surface commits](#timed-surface-commits) |
| 12 | <a name="prescaled-cursor-buffer"></a>[Pre-scaled cursor dimensions](https://github.com/KogasaPls/wlroots/commit/527a9c95452f56ad11466dd2273a4e20b44e05cb) | Keeps a cursor buffer's exact pixel dimensions when fractional scaling would otherwise round them off by a pixel. Fixes a 64px cursor at 1.5x scale being scaled to 65 logical pixels, too large for `amdgpu`'s cursor plane hence preventing direct scanout. | — |
| 13 | <a name="fractional-damage-bounds"></a>[Fractional-scale damage clipping](https://github.com/KogasaPls/wlroots/commit/e23f666fe79116dcb13144e0638bcc239936dd58) | Clips damage to the affected output or drawn buffer when applying fractional-scale rounding and filter padding, so redraws near a display edge do not wake an adjacent monitor. | [8. Output color-change notifications](#output-image-description) |

## Source

- [Full patch series](https://github.com/KogasaPls/wlroots/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/wlroots/tree/e23f666fe79116dcb13144e0638bcc239936dd58)
- [Upstream base](https://gitlab.freedesktop.org/wlroots/wlroots/-/commit/e80d121ff070bd7337efc02ddbd138a989b71ab8)

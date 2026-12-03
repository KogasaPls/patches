# wlroots

wlroots is the Wayland compositor library [Sway](sway.md) uses to accept client buffers, compose a scene, and drive displays.

## Patch topics

| Area | Topics |
| --- | --- |
| [Frame scheduling](#frame-scheduling) | Deferring surface commits on explicit and implicit GPU fences, plus `commit-timing-v1` presentation deadlines. |
| [Output updates](#output-updates) | Scene-versus-cursor damage queries, HDR output notifications, fractional-scale damage bounds, and hardware cursors. |

## Frame scheduling

A client can commit a buffer while the GPU is still writing to it, and can also ask that an update appear no earlier than a target timestamp. wlroots waits for both conditions before applying the update while continuing to display the previous frame.

### Buffer synchronization

- <a name="explicit-buffer-acquires"></a>[Explicit acquire deferral](https://github.com/KogasaPls/wlroots/commit/4eb259ed613c3c977b1b4e83ef9212bb972ac202): Holds a surface update until the client's explicit acquire fence signals, keeping synchronized child subsurfaces paired with the parent commit they belong to.
- <a name="committed-sync-points"></a>[Committed sync-point retention](https://github.com/KogasaPls/wlroots/commit/92d4461b4e3b1567e1c15652eca68ef6b312fcb2): Keeps committed acquire and release points attached to queued buffers even if the client destroys or recreates its per-surface `linux-drm-syncobj-v1` object.
- <a name="implicit-buffer-acquires"></a>[Implicit DMA-BUF fence deferral](https://github.com/KogasaPls/wlroots/commit/a533d84cd74c63ee879135eb518429b55695ea49): Defers applying an attached DMA-BUF with an unsignaled implicit fence when no explicit acquire point is supplied, keeping the previous buffer on screen while waiting.
- <a name="renderer-owned-fences"></a>[Renderer fence exclusion](https://github.com/KogasaPls/wlroots/commit/a7c919c6ac33d6f9c6c5f372af62d1f214abbf38): Skips that implicit wait when the only pending fence on a client DMA-BUF came from the compositor's own previous render pass.
- <a name="environment-flag-defaults"></a>[Default-enabled environment flags](https://github.com/KogasaPls/wlroots/commit/1812523ec520114babcbbb597f943dae4ca8670f): Allows internal boolean environment helpers to specify a caller-chosen default when a variable is unset or unrecognized, which fence deferral uses to default on.

### Commit timing

- <a name="timed-surface-commits"></a>[Timestamped surface commits](https://github.com/KogasaPls/wlroots/commit/c48017f6176370c33fe97362c5464b8b70433434): Implements `commit-timing-v1`, holding a surface commit until its requested presentation time while preserving queue order even if a later commit specifies an earlier deadline. Pending acquire fences still gate presentation.
- <a name="monotonic-nanoseconds"></a>[Monotonic nanosecond clock](https://github.com/KogasaPls/wlroots/commit/70135457f8a1e876c3712e89988a210b627b5f0c): Provides the nanosecond monotonic clock helper used to compare `commit-timing-v1` targets against the current time.
- <a name="timer-primary-output"></a>[Timer output tracking](https://github.com/KogasaPls/wlroots/commit/f9ac624a94a30220f232e4bb7a2a1f5af51c2f4b): Associates each scene commit timer with the surface's primary output for diagnostics while still enforcing deadlines before an output is assigned.

## Output updates

### Scene updates

- <a name="scene-content-changes"></a>[Scene-content query](https://github.com/KogasaPls/wlroots/commit/d788abf1c57ca49330c62ad31068a1c9b0e535fe): Adds `wlr_scene_output_content_changed()` to report scene damage and pending gamma changes so Sway can distinguish a content frame from a cursor-only update during [VRR cursor pacing](sway.md#vrr-cursor-pacing).
- <a name="fractional-damage-bounds"></a>[Fractional-scale damage clipping](https://github.com/KogasaPls/wlroots/commit/e23f666fe79116dcb13144e0638bcc239936dd58): Clips damage to the affected output or drawn buffer when applying fractional-scale rounding and filter padding, so redraws near a display edge do not wake an adjacent monitor.
- <a name="output-image-description"></a>[Output color-change notifications](https://github.com/KogasaPls/wlroots/commit/b1ff72165a03ed8d4703f118c446de3f59f3baeb): Recomputes the preferred color image description for surfaces on an output when its color state changes in place, letting a fullscreen window learn that HDR turned on without moving between displays.

### Hardware cursors

- <a name="prescaled-cursor-buffer"></a>[Pre-scaled cursor dimensions](https://github.com/KogasaPls/wlroots/commit/527a9c95452f56ad11466dd2273a4e20b44e05cb): Keeps a cursor buffer's exact pixel dimensions when fractional scaling would otherwise round them off by a pixel. Fixes a 64px cursor at 1.5x scale being scaled to 65 logical pixels, too large for `amdgpu`'s cursor plane hence preventing direct scanout.
- <a name="disabled-cursor-plane"></a>[Disabled cursor-plane omission](https://github.com/KogasaPls/wlroots/commit/e306f108f3f96eb18a7e5fc5eda497a846c031ed): Leaves an already-disabled DRM cursor plane out of non-modeset atomic commits while the cursor stays hidden, avoiding `-EBUSY` flip failures under adaptive sync on `amdgpu`.

## Reference

### Source patch prerequisites

Each row lists direct dependencies in stack order. When applying commits by hand, include their dependencies too. A standalone topic branch already includes that chain and may start from an earlier upstream revision.

<details><summary>Frame scheduling</summary>

| Patch | Apply after |
| --- | --- |
| [`explicit-buffer-acquires`](#explicit-buffer-acquires) | [`environment-flag-defaults`](#environment-flag-defaults), [`committed-sync-points`](#committed-sync-points) |
| [`implicit-buffer-acquires`](#implicit-buffer-acquires) | [`explicit-buffer-acquires`](#explicit-buffer-acquires) |
| [`renderer-owned-fences`](#renderer-owned-fences) | [`implicit-buffer-acquires`](#implicit-buffer-acquires) |
| [`timed-surface-commits`](#timed-surface-commits) | [`implicit-buffer-acquires`](#implicit-buffer-acquires), [`scene-content-changes`](#scene-content-changes), [`monotonic-nanoseconds`](#monotonic-nanoseconds) |
| [`timer-primary-output`](#timer-primary-output) | [`timed-surface-commits`](#timed-surface-commits) |

</details>

<details><summary>Output updates</summary>

| Patch | Apply after |
| --- | --- |
| [`fractional-damage-bounds`](#fractional-damage-bounds) | [`output-image-description`](#output-image-description) |

</details>

## Source

- [Full patch series](https://github.com/KogasaPls/wlroots/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/wlroots/tree/e23f666fe79116dcb13144e0638bcc239936dd58)
- [Upstream base](https://gitlab.freedesktop.org/wlroots/wlroots/-/commit/e80d121ff070bd7337efc02ddbd138a989b71ab8)

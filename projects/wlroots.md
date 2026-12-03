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

- <a name="explicit-buffer-acquires"></a>[Explicit acquire deferral](https://github.com/KogasaPls/wlroots/commit/a86cf0d419c28a093cc32d56f0cd766aeceb5fc8): Holds a surface update until the client's explicit acquire fence signals, keeping synchronized child subsurfaces paired with the parent commit they belong to.
- <a name="committed-sync-points"></a>[Committed sync-point retention](https://github.com/KogasaPls/wlroots/commit/f6844aa7a796e3d5c20d9219cf113edbec43492c): Keeps committed acquire and release points attached to queued buffers even if the client destroys or recreates its per-surface `linux-drm-syncobj-v1` object.
- <a name="implicit-buffer-acquires"></a>[Implicit DMA-BUF fence deferral](https://github.com/KogasaPls/wlroots/commit/975be4c7f0d9430eadb518976f365d8062d18de7): Defers applying an attached DMA-BUF with an unsignaled implicit fence when no explicit acquire point is supplied, keeping the previous buffer on screen while waiting.
- <a name="renderer-owned-fences"></a>[Renderer fence exclusion](https://github.com/KogasaPls/wlroots/commit/aacd599a38a5289420221a2edd4cf52c40427350): Skips that implicit wait when the only pending fence on a client DMA-BUF came from the compositor's own previous render pass.
- <a name="environment-flag-defaults"></a>[Default-enabled environment flags](https://github.com/KogasaPls/wlroots/commit/ae39fa83a76238b2d8d51ca6e331543d34ac098b): Allows internal boolean environment helpers to specify a caller-chosen default when a variable is unset or unrecognized, which fence deferral uses to default on.

### Commit timing

- <a name="timed-surface-commits"></a>[Timestamped surface commits](https://github.com/KogasaPls/wlroots/commit/85f5655c13b2687f24418ff0e273f373c5252a0e): Implements `commit-timing-v1`, holding a surface commit until its requested presentation time while preserving queue order even if a later commit specifies an earlier deadline. Pending acquire fences still gate presentation.
- <a name="monotonic-nanoseconds"></a>[Monotonic nanosecond clock](https://github.com/KogasaPls/wlroots/commit/6838938ccb679de3eb6e54ce562c0b035eb39f8e): Provides the nanosecond monotonic clock helper used to compare `commit-timing-v1` targets against the current time.
- <a name="timer-primary-output"></a>[Timer output tracking](https://github.com/KogasaPls/wlroots/commit/e6f447e2b81f579f6fadffee57c46ac744ae1baf): Associates each scene commit timer with the surface's primary output for diagnostics while still enforcing deadlines before an output is assigned.

## Output updates

### Scene updates

- <a name="scene-content-changes"></a>[Scene-content query](https://github.com/KogasaPls/wlroots/commit/77e7f2b11a30db32c08580e842605cc0fa58fad5): Adds `wlr_scene_output_content_changed()` to report scene damage and pending gamma changes so Sway can distinguish a content frame from a cursor-only update during [VRR cursor pacing](sway.md#vrr-cursor-pacing).
- <a name="fractional-damage-bounds"></a>[Fractional-scale damage clipping](https://github.com/KogasaPls/wlroots/commit/d8539842f4ec7fdd8f5008c6b7bd8ac389131efc): Clips damage to the affected output or drawn buffer when applying fractional-scale rounding and filter padding, so redraws near a display edge do not wake an adjacent monitor.
- <a name="output-image-description"></a>[Output color-change notifications](https://github.com/KogasaPls/wlroots/commit/41b121a71b73f9dd24ce25b1322569d2fb75992d): Recomputes the preferred color image description for surfaces on an output when its color state changes in place, letting a fullscreen window learn that HDR turned on without moving between displays.

### Hardware cursors

- <a name="prescaled-cursor-buffer"></a>[Pre-scaled cursor dimensions](https://github.com/KogasaPls/wlroots/commit/1a7dc9f1ae36e61b0eb42154e249b297123cf904): Keeps a cursor buffer's exact pixel dimensions when fractional scaling would otherwise round them off by a pixel. Fixes a 64px cursor at 1.5x scale being scaled to 65 logical pixels, too large for `amdgpu`'s cursor plane hence preventing direct scanout.
- <a name="disabled-cursor-plane"></a>[Disabled cursor-plane omission](https://github.com/KogasaPls/wlroots/commit/c6c32583d979d8492093449f7521324140335f21): Leaves an already-disabled DRM cursor plane out of non-modeset atomic commits while the cursor stays hidden, avoiding `-EBUSY` flip failures under adaptive sync on `amdgpu`.

## Source

- [Full patch series](https://github.com/KogasaPls/wlroots/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/wlroots/tree/d8539842f4ec7fdd8f5008c6b7bd8ac389131efc)
- [Upstream base](https://gitlab.freedesktop.org/wlroots/wlroots/-/commit/e80d121ff070bd7337efc02ddbd138a989b71ab8)

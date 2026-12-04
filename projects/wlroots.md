# wlroots

wlroots is the Wayland compositor library [Sway](sway.md) uses to accept client buffers, compose a scene, and drive displays.

<a name="patch-topics"></a>
<a name="reference"></a>
<a name="source-patch-prerequisites"></a>
<a name="patch-application-order"></a>

To apply the full stack, follow the patch numbers across sections.

## Frame scheduling

### Buffer synchronization

In upstream wlroots, one window’s unfinished GPU work can hold up redraws even on other monitors. These patches move the readiness check to that window’s update. The desktop can repaint with the window’s previous frame while the application is still drawing, and a finished frame can join the repaint without an extra wait for the compositor’s own previous draw.

<a name="environment-flag-defaults"></a>**1.** [**Default-enabled environment flags**](https://github.com/KogasaPls/wlroots/commit/1812523ec520114babcbbb597f943dae4ca8670f) · *Change*\
Allows internal boolean environment helpers to specify a caller-chosen default when a variable is unset or unrecognized, which fence deferral uses to default on.

<a name="committed-sync-points"></a>**2.** [**Committed sync-point retention**](https://github.com/KogasaPls/wlroots/commit/92d4461b4e3b1567e1c15652eca68ef6b312fcb2) · *Fix*\
Keeps committed acquire and release points attached to queued buffers even if the client destroys or recreates its per-surface `linux-drm-syncobj-v1` object.

<a name="explicit-buffer-acquires"></a>**3.** [**Explicit acquire deferral**](https://github.com/KogasaPls/wlroots/commit/4eb259ed613c3c977b1b4e83ef9212bb972ac202) · *Change*\
When a client submits a buffer the GPU is still writing, wlroots holds the surface update until the client's explicit acquire fence signals. Synchronized child subsurfaces stay paired with their parent commit. Requires patches [1](#environment-flag-defaults) and [2](#committed-sync-points).

<a name="implicit-buffer-acquires"></a>**4.** [**Implicit DMA-BUF fence deferral**](https://github.com/KogasaPls/wlroots/commit/a533d84cd74c63ee879135eb518429b55695ea49) · *Change*\
Defers applying an attached DMA-BUF with an unsignaled implicit fence when no explicit acquire point is supplied, keeping the previous buffer on screen while waiting. Requires patch [3](#explicit-buffer-acquires).

<a name="renderer-owned-fences"></a>**5.** [**Renderer fence exclusion**](https://github.com/KogasaPls/wlroots/commit/a7c919c6ac33d6f9c6c5f372af62d1f214abbf38) · *Fix*\
Skips that implicit wait when the only pending fence on a client DMA-BUF came from the compositor's own previous render pass. Requires patch [4](#implicit-buffer-acquires).

### Commit timing

<a name="monotonic-nanoseconds"></a>**9.** [**Monotonic nanosecond clock**](https://github.com/KogasaPls/wlroots/commit/70135457f8a1e876c3712e89988a210b627b5f0c) · *Change*\
Provides the nanosecond monotonic clock helper used to compare `commit-timing-v1` targets against the current time.

<a name="timed-surface-commits"></a>**10.** [**Timestamped surface commits**](https://github.com/KogasaPls/wlroots/commit/c48017f6176370c33fe97362c5464b8b70433434) · *Feature*\
Implements `commit-timing-v1`. wlroots keeps the current surface contents while waiting for the earliest permitted presentation time and any pending acquire fences. Commits stay in queue order even if a later one specifies an earlier time. Requires patches [4](#implicit-buffer-acquires), [6](#scene-content-changes) and [9](#monotonic-nanoseconds).

<a name="timer-primary-output"></a>**11.** [**Timer output tracking**](https://github.com/KogasaPls/wlroots/commit/f9ac624a94a30220f232e4bb7a2a1f5af51c2f4b) · *Change*\
Associates each scene commit timer with the surface's primary output for diagnostics. The earliest permitted commit time still applies before an output is assigned. Requires patch [10](#timed-surface-commits).

## Output updates

<a name="scene-updates"></a>
### Scene damage

<a name="scene-content-changes"></a>**6.** [**Scene-content query**](https://github.com/KogasaPls/wlroots/commit/d788abf1c57ca49330c62ad31068a1c9b0e535fe) · *Feature*\
Adds `wlr_scene_output_content_changed()` to report scene damage and pending gamma changes so Sway can distinguish a content frame from a cursor-only update during [VRR cursor pacing](sway.md#vrr-cursor-pacing).

<a name="fractional-damage-bounds"></a>**13.** [**Fractional-scale damage clipping**](https://github.com/KogasaPls/wlroots/commit/e23f666fe79116dcb13144e0638bcc239936dd58) · *Fix*\
Clips damage to the affected output or drawn buffer when applying fractional-scale rounding and filter padding, so redraws near a display edge do not wake an adjacent monitor. Requires patch [8](#output-image-description).

### Output color

<a name="output-image-description"></a>**8.** [**Output color-change notifications**](https://github.com/KogasaPls/wlroots/commit/b1ff72165a03ed8d4703f118c446de3f59f3baeb) · *Fix*\
Recomputes the preferred color image description for surfaces on an output when its color state changes in place, letting a fullscreen window learn that HDR turned on without moving between displays.

### Hardware cursors

<a name="disabled-cursor-plane"></a>**7.** [**Disabled cursor-plane omission**](https://github.com/KogasaPls/wlroots/commit/e306f108f3f96eb18a7e5fc5eda497a846c031ed) · *Fix*\
Leaves an already-disabled DRM cursor plane out of non-modeset atomic commits while the cursor stays hidden, avoiding `-EBUSY` flip failures under adaptive sync on `amdgpu`.

<a name="prescaled-cursor-buffer"></a>**12.** [**Pre-scaled cursor dimensions**](https://github.com/KogasaPls/wlroots/commit/527a9c95452f56ad11466dd2273a4e20b44e05cb) · *Fix*\
Keeps a pre-scaled cursor buffer at its exact pixel size. At 1.5× scale, expressing a 64×64-pixel buffer as 43×43 logical pixels would round back to 65×65 output pixels, exceeding the 64×64 hardware cursor plane. Keeping the original size preserves direct scanout on `amdgpu`.

## Source

- [Full patch series](https://github.com/KogasaPls/wlroots/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/wlroots/tree/e23f666fe79116dcb13144e0638bcc239936dd58)
- [Upstream base](https://gitlab.freedesktop.org/wlroots/wlroots/-/commit/e80d121ff070bd7337efc02ddbd138a989b71ab8)

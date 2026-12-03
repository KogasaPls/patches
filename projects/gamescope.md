<a name="patches-in-this-fork"></a>
# Gamescope

Gamescope is Valve's game compositor. In nested Wayland mode, a game presents frames to Gamescope, and Gamescope presents them in a window managed by the host desktop.

<a name="index"></a>
<a name="bug-fixes"></a>
## Patch topics

| Area | Topics |
| --- | --- |
| [Frame timing](#frame-timing) | Variable refresh, presentation timestamps, and hints sent to the host desktop. |
| [Rendering and scanout](#rendering-and-scanout) | When buffers can be reused, which images the host can display directly, and how Vulkan clients present them. |
| [Color and capture](#color-and-capture) | HDR on the display, SDR screenshots and recordings, and PipeWire stream handling. |
| [Windows and processes](#windows-and-processes) | The outer desktop window, client windows inside it, and session shutdown. |
| [Input and clipboard](#input-and-clipboard) | Keyboard and pointer routing, cursor confinement, and clipboard or input bridges with the host. |
| [Build and tests](#build-and-tests) | Floating-point compiler flags, downstream helper tests, and startup checks. |

<a name="frame-presentation"></a>
## Frame timing

<a name="frame-delivery-and-adaptive-sync"></a>
<a name="nested-wayland-backend"></a>
### Variable refresh

- <a name="adaptive-sync-launch-tag"></a>[Per-launch adaptive sync](https://github.com/KogasaPls/gamescope/blob/71a176aad3d0350567cde8de8e4cc3acae4d0ac3/src/Backends/WaylandBackend.cpp#L2281): With `--adaptive-sync`, Gamescope tags its outer Wayland window when creating it so a host supporting toplevel tagging can match the `adaptive-sync` tag in a [per-window VRR rule](../features/adaptive-sync.md).
- <a name="adaptive-sync-fifo-cap"></a>[FIFO frame pacing](https://github.com/KogasaPls/gamescope/blob/6d04d5b61e8be0e01f7dd7388a1705116eae4143/src/vrr_fifo_latch.hpp): While variable refresh is active, Gamescope takes at most one queued FIFO frame per window in each refresh cycle.

### Presentation feedback

Wayland presentation feedback records when the host desktop displayed a submitted frame or whether it discarded the frame.

- <a name="nested-feedback-content-plane"></a>[Content-plane feedback](https://github.com/KogasaPls/gamescope/commit/5ced89f88d9531beaa95a71a3978a05f9282960a): Gamescope requests presentation feedback on the surface carrying the game image, so upscaled and letterboxed games still receive timestamps and adaptive-sync reports when the image is not on the outer window's main surface.
- <a name="nested-host-frame-log"></a>[Host frame logging](https://github.com/KogasaPls/gamescope/commit/f3f65ec2e0a02417409e19913593f3cfd8499484): Setting `GAMESCOPE_HOST_FRAME_LOG` writes submissions and host presentation results to a CSV file so frame intervals and submission-to-display latency can be measured.
- <a name="presentation-feedback-cancel"></a>[Feedback cancellation](https://github.com/KogasaPls/gamescope/commit/48a565b62a8e60f8fde6420f8fd6c1e46a179d7d): Destroying a plane cancels its outstanding Wayland presentation-feedback requests so late callbacks cannot access freed memory.

### Host presentation hints

- <a name="content-type"></a>[Game content type](https://github.com/KogasaPls/gamescope/commit/7b020395eb99e3e46116d78d345611551e3b0a4c): Gamescope marks its outer window as game content through `wp_content_type_v1` so the host desktop can use that hint when choosing scheduling or refresh policy.
- <a name="tearing-hints"></a>[Fullscreen tearing hints](https://github.com/KogasaPls/gamescope/commit/1c80190fa1702b963e3024be9b04dbb4e5d764a2): For fullscreen frames, Gamescope forwards the client's tearing preference through `wp_tearing_control_v1`, allowing `--immediate-flips` to take effect on supporting Wayland hosts.

## Rendering and scanout

### Buffer synchronization and reuse

An image that Gamescope has finished rendering can still be in use by the host. Before writing to that buffer again, Gamescope has to wait for the host to release it.

- <a name="nested-host-syncobj"></a>[Explicit host synchronization](https://github.com/KogasaPls/gamescope/commit/7c20678bd11bc56288e9ace54fb285ecb805226f): On hosts supporting DRM synchronization objects, Gamescope passes per-frame acquire and release points that mark when the host can read the buffer and when Gamescope can reuse it.
- <a name="output-ring-gate"></a>[Output buffer backpressure](https://github.com/KogasaPls/gamescope/blob/22be1f8ff954c5332cc38307af04659161224c49/src/output_ring.hpp): If the host still holds every composited output buffer, Gamescope skips rendering a new composited frame so it does not overwrite an image the host is still displaying.

### Direct scanout and compositing

- <a name="nested-scanout-feedback"></a>[Scanout format feedback](https://github.com/KogasaPls/gamescope/blob/77f8af1e812c2ba00f3b2b587f62dc077380ab7a/src/dmabuf_feedback_helpers.hpp): The client supplying the visible buffer receives the host's per-surface scanout formats so it can allocate images eligible for direct scanout.
- <a name="modifier-max-extent"></a>[Format modifier size checks](https://github.com/KogasaPls/gamescope/blob/ee3f2a91f3ca4bd934c3accfe6ca356d0dabda3e/src/rendervulkan.cpp#L2311): Before allocating a scanout buffer, Gamescope checks the Vulkan image size limit for each DRM format modifier and skips modifiers too small for the requested dimensions.
  Adapts [njdom24's PR #2049](https://github.com/ValveSoftware/gamescope/pull/2049).
- <a name="null-fb-present"></a>[Framebuffer fallback](https://github.com/KogasaPls/gamescope/commit/faf87392b07f362c9a37d36a7e8bc7a291f6dcea): Gamescope composites layers that lack a backend framebuffer and handles their textures safely when they reach the presentation path.

### Vulkan compatibility

- <a name="rendervulkan-private-booleans"></a>[Mesa image import](https://github.com/KogasaPls/gamescope/commit/0ca1692e347fcb712d87ca7eb4698d1396451bdc): Gamescope matches Mesa's private window-system integration (WSI) structure layout so the driver reads initialized synchronization and scanout flags when importing images.
  Based on [HansKristian-Work's PR #2247](https://github.com/ValveSoftware/gamescope/pull/2247).
- <a name="wsi-flagged-queues"></a>[Vulkan queue dispatch](https://github.com/KogasaPls/gamescope/commit/20afc18cb860647bdacaa5b883a96e1b5a6618d5): The Vulkan WSI layer registers and tears down queues created with flags so clients keep a valid dispatch table on their first presentation.
  Backports [briansperling's vkroots PR #17](https://github.com/Joshua-Ashton/vkroots/pull/17).

## Color and capture

<a name="color-and-output"></a>
### Display color and HDR

For nested HDR, Gamescope negotiates color capabilities with the host desktop and advertises supported formats to the game. For washed-out or clipped colors in an SDR recording of an HDR game, see [HDR capture tone mapping](#capture-tonemap).

- <a name="color-manager-gate"></a>[Host color capabilities](https://github.com/KogasaPls/gamescope/commit/fe74f5e03d97298e88effbf9cacb2553529812a1): Gamescope checks the host's advertised color-management features individually so nested HDR works on desktops implementing only the subset Gamescope needs.
  Available on a [standalone topic branch](https://github.com/KogasaPls/gamescope/tree/95fcad39b993ced0682ecb5c74ed7be3102ebc2a).
- <a name="hdr-offer-from-host"></a>[HDR10 for Vulkan and DXVK](https://github.com/KogasaPls/gamescope/blob/51d71546f934bb57f42c053d9a60ab006f89c5a7/src/hdr_client_offer.hpp): When HDR is enabled and the host accepts HDR10, Gamescope offers HDR10 to Vulkan and DXVK clients even if the host initially prefers SDR.
- <a name="content-driven-hdr"></a>[Content-driven HDR](https://github.com/KogasaPls/gamescope/commit/8fc32a4189c5fd9e1a3c12b5acf0a3b64714a8df): Nested Wayland output follows the content's HDR state and requests a fresh frame when the transfer function changes.
- <a name="image-description-ready"></a>[Image description readiness](https://github.com/KogasaPls/gamescope/commit/5282d1493a1274cffcfeb64e32e27809a29f6e86): Gamescope waits for the host to accept a Wayland color description before using it and continues presenting if the host rejects it.
- <a name="image-description-leak"></a>[Image description cleanup](https://github.com/KogasaPls/gamescope/commit/9ded776738cac5898f51b05b64a1ab826a1d17c2): Destroying a Wayland plane releases its current color image description.
- <a name="atomic-output-globals"></a>[Atomic output state](https://github.com/KogasaPls/gamescope/commit/a015cd08273887753aaef51aafbb891706da4774): The input, capture, and display-timing threads read output dimensions, refresh rate, and HDR state atomically as those values change.

<a name="capture-and-screenshots"></a>
### Recording and screenshots

Gamescope can present a game in HDR at its full resolution and refresh rate while producing PipeWire recordings or screenshots at independent settings.

- <a name="pipewire-capture-pacing"></a>[PipeWire capture pacing](https://github.com/KogasaPls/gamescope/blob/f8ab0d742156de8e335adcc8d425847857ead128/src/pipewire_capture_pacing.hpp): PipeWire capture follows the recording client's negotiated frame rate independently of the display refresh rate.
- <a name="pipewire-capture-limits"></a>[Capture size and rate limits](https://github.com/KogasaPls/gamescope/commit/635a714126da666f18afc1cc653e8dc3e5930a14): The `--pipewire-capture-size` and `--pipewire-capture-fps` options cap the stream's dimensions and frame rate while the game keeps its own display resolution and refresh rate.
- <a name="capture-tonemap"></a>[HDR capture tone mapping](https://github.com/KogasaPls/gamescope/commit/f417e8efd5a020be86175d87ec4d1797ef33a4d0): For HDR content, console variables set the SDR white level and BT.2390 highlight roll-off used in PipeWire recordings and screenshots.

### PipeWire buffers and streams

- <a name="pipewire-device-local"></a>[Device-local capture buffers](https://github.com/KogasaPls/gamescope/blob/f4eb0c7c831c96e9416ad34819d63620d6660c2d/src/pipewire_device_local.hpp): With `gamescope_pipewire_device_local=1`, direct PipeWire DMA-BUF capture prefers GPU-local textures and falls back to host-visible memory when needed.
- <a name="pipewire-async-capture"></a>[Asynchronous capture](https://github.com/KogasaPls/gamescope/commit/b34f0dab2676abf168dcf747536d0a00d1029526): The PipeWire worker publishes completed capture frames asynchronously so Gamescope can keep processing display events while the GPU finishes the copy.
- <a name="pipewire-failed-buffers"></a>[Capture buffer validation](https://github.com/KogasaPls/gamescope/commit/2bda9189369ecffd261ef6d73398e2f70a59e00f): If an individual capture buffer fails to initialize, Gamescope withholds it so the stream can continue using the remaining buffers.
  Adapts [Danielslay86's PR #2460](https://github.com/ValveSoftware/gamescope/pull/2460).
- <a name="pipewire-reconnect"></a>[Stream reconnection](https://github.com/KogasaPls/gamescope/commit/46ea4d10dff8f0a7511b7ea6a273ef4ee7d0eae7): When a PipeWire stream fails or is removed, Gamescope recreates it under the original node name so consumers looking it up by name can reconnect.
  Adapts [unsound-mint's PR #2522](https://github.com/ValveSoftware/gamescope/pull/2522).
- <a name="pipewire-shutdown"></a>[Stream shutdown](https://github.com/KogasaPls/gamescope/commit/9e0f3604eb6f2bb5be13291228cd0579564deb09): Gamescope stops the PipeWire thread before tearing down the backend so a late format renegotiation cannot touch a destroyed backend.

<a name="desktop-integration"></a>
## Windows and processes

<a name="window-management"></a>
<a name="compatibility-with-specific-software"></a>
### The outer window

The desktop manages Gamescope as a single outer window. A launcher and the game it starts share that window as their individual client windows open and close.

- <a name="track-app-size"></a>[Window size tracking](https://github.com/KogasaPls/gamescope/commit/dcbe598807d346d2178e9c29841e5d42a19eba67): With `--track-app-size`, the floating outer window resizes to match the focused client window (implying `--max-scale 1`).
- <a name="keep-toplevel-mapped"></a>[Launcher handoff](https://github.com/KogasaPls/gamescope/commit/b9d3470c772138e75a2c75723745494022aab49c): Gamescope keeps its outer window mapped with a black frame when no client window is focused, preserving its tile in a tiling desktop between a launcher closing and the game opening.
- <a name="fullscreen-null-connector"></a>[Fullscreen shortcut guard](https://github.com/KogasaPls/gamescope/commit/5cc92837e791916003b6382575579b4865c1266f): After an output connector is destroyed, Gamescope ignores fullscreen shortcuts for it instead of crashing on the input thread.

### Client windows

- <a name="ewmh-maximize-desktop"></a>[X11 maximization](https://github.com/KogasaPls/gamescope/commit/48ff8110537f31137c4edbd0521df7fe16bab8b1): Maximized X11 desktop windows fill the output even when they supply size hints and have no Gamescope app ID.
  Carries the desktop-window part of [eerii's PR #2533](https://github.com/ValveSoftware/gamescope/pull/2533).
- <a name="subsurface-scale"></a>[Fractional-scale positioning](https://github.com/KogasaPls/gamescope/commit/8c59708a73744b7be0b9fa18b4af8d895532da93): Fractional-scale coordinate conversion preserves negative subsurface positions so layers extending above or left of the output stay in place.
- <a name="icon-validation"></a>[X11 icon validation](https://github.com/KogasaPls/gamescope/commit/88d86057475d746ecfcc45371ad2ee849b66dd2f): Gamescope validates X11 window-icon records before reading them and chooses the largest valid icon within the size limit.
- <a name="format32-long"></a>[X11 property encoding](https://github.com/KogasaPls/gamescope/commit/bee771b7a5d3eba20d5fdbf4269dd7e7f49e97aa): Format-32 X11 properties are passed to Xlib as arrays of `long`, fixing element spacing and out-of-bounds scalar reads on 64-bit Linux (LP64).

### Process lifetime

- <a name="exit-when-empty"></a>[Empty-window timeout](https://github.com/KogasaPls/gamescope/commit/d7570dd8036e2ec9ba1dc7759342527edac4f8d4): With `--exit-when-empty`, Gamescope starts a grace period once the last displayable window closes and exits if none returns, even when a launcher leaves helper processes running.
- <a name="proc-stat-parse"></a>[Child process tracking](https://github.com/KogasaPls/gamescope/commit/29b0d89a4e97ba25dd17be441108a9b9c131745f): Process tracking handles executable names containing spaces or parentheses and distinguishes zombie processes from multithreaded processes still running.
  Uses part of [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files).
- <a name="ordered-shutdown"></a>[Ordered shutdown](https://github.com/KogasaPls/gamescope/commit/5d7df171bdf7edeec0bd48e2c3c2a52b32a34a9d): On shutdown, Gamescope asks launched processes to exit while Xwayland is still running; a timeout or a second termination signal forces immediate exit.
  Adapts [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files).
  Available on a [standalone topic branch](https://github.com/KogasaPls/gamescope/tree/b61100d310101fa29f8daf9b7c8c240e0cef0a00).
- <a name="wayland-error-shutdown"></a>[Host disconnect handling](https://github.com/KogasaPls/gamescope/commit/c9d68dc6d0438e85cf5321a505d02415c8984aa1): If the host Wayland connection drops, Gamescope starts an orderly shutdown and releases host-held buffers so clients can keep presenting during the grace period.
  Adapts [adamsjo95's PR #2393](https://github.com/ValveSoftware/gamescope/pull/2393).

<a name="keyboard-pointer-and-clipboard"></a>
## Input and clipboard

### Keyboard and pointer events

- <a name="held-button-focus"></a>[Pointer focus during drags](https://github.com/KogasaPls/gamescope/commit/050734ee892e7dd995e11db2b401a8e32dbd7fa9): The surface that receives a button press keeps pointer focus until the last held button is released, so drags and popups receive their matching release event.
- <a name="pointer-focus-churn"></a>[Input focus recovery](https://github.com/KogasaPls/gamescope/commit/7a00a44d12b9d6233e39ebde2da96c66b7fcd6b7): Gamescope keeps relative pointer motion flowing across host lock changes and releases any held buttons or keys when input focus leaves.
- <a name="modifier-forwarding"></a>[Keyboard modifier translation](https://github.com/KogasaPls/gamescope/commit/936b4900e77fdace53d8c4c8f146777ab228a944): Gamescope matches keyboard modifiers and layouts by name when the host and nested keymaps assign them different numeric indexes.
  Extends [bjornmp's PR #2273](https://github.com/ValveSoftware/gamescope/pull/2273).
  Available on a [standalone topic branch](https://github.com/KogasaPls/gamescope/tree/c832bbe222768e0c7f7555bd2677a0b3d4c2b6ee).
- <a name="wayland-client-buffer"></a>[Wayland event buffering](https://github.com/KogasaPls/gamescope/blob/32def89bbd86ee96518786d53d38d6bd2aeafab0/src/wlserver.cpp#L2045): The Wayland event buffer can grow during input bursts so a temporarily busy Xwayland client stays connected (requires Wayland 1.23).
  Similar changes landed in [Sway #8532](https://github.com/swaywm/sway/pull/8532) and [labwc #3400](https://github.com/labwc/labwc/pull/3400/files).

### Cursor scaling and confinement

- <a name="cursor-surface-scale"></a>[Fractional cursor scaling](https://github.com/KogasaPls/gamescope/commit/f7a4e10c954d01bff5b4596dda56b96e1b301342): At fractional scales, Gamescope scales the host cursor and hotspot together, reuses the cursor surface, and retains each cursor buffer until the host releases it.
  Adapts [connormclaud's PR #2441](https://github.com/ValveSoftware/gamescope/pull/2441).
  Available on a [standalone topic branch](https://github.com/KogasaPls/gamescope/tree/2c4a77ff3386736bf38f78a2216f8bd6c3115738).
- <a name="confine-region"></a>[Pointer confinement regions](https://github.com/KogasaPls/gamescope/commit/64b60b4c40bc93a7c3c74bd34f7815d6810f7763): Pointer confinement ignores empty regions and clamps the pointer to a valid point when confinement starts or motion begins outside the region.
  Available on a [standalone topic branch](https://github.com/KogasaPls/gamescope/tree/27eddd795d7c00e8a0db9a23aae010d64dac4be0).
- <a name="confine-forced-grab"></a>[Visible cursor confinement](https://github.com/KogasaPls/gamescope/commit/ff964219b87c53fdbfe7ca79bea9771456791d63): On Wayland, `--force-grab-cursor` confines a visible cursor to the nested window and locks it only for relative input, leaving the host free to draw the visible cursor on its own hardware plane.

### Host clipboard and automation

- <a name="host-selection-sync"></a>[Clipboard and primary selection](https://github.com/KogasaPls/gamescope/blob/951b214661a3c7c366532f71d8e95f8c99ad1a91/src/Backends/WaylandSelection.cpp): Host applications and nested clients share clipboard and primary-selection text through Wayland data control (requires `wayland-protocols` 1.39 or newer at build time).
- <a name="host-xtest-mouse"></a>[Host XTEST input](https://github.com/KogasaPls/gamescope/blob/0995b619d14568d46638026c39f520295fdffbc6/src/Backends/HostXTestInput.hpp): An experimental XTEST bridge forwards relative motion and key events from host XTEST clients while Gamescope is focused. Enable it at startup with `GAMESCOPE_WAYLAND_XTEST_MOUSE=1` (requires XTEST, RECORD, and XI2).

## Build and tests

- <a name="fast-math-scope"></a>[Fast-math compiler scope](https://github.com/KogasaPls/gamescope/commit/5b849900b25c834d960fbf49629d68bf9c5df4f4): The build restricts fast-math compiler flags to the color lookup-table code so the rest of the compositor and renderer keep standard IEEE floating-point behavior.
  Adapts [sharkautarch's PR #1494](https://github.com/ValveSoftware/gamescope/pull/1494).
- <a name="patch-tests"></a>[Meson patch tests](https://github.com/KogasaPls/gamescope/commit/6370022f4a576ee6cec7643661f5fe8800c21dbc): Meson builds downstream helper tests as a separate target and runs the linked Gamescope binary with `--version` to catch startup failures.

## Reference

<a name="new-options"></a>
### Runtime switches

#### Launch options

| Setting | Effect | Patch |
| --- | --- | --- |
| `--adaptive-sync` | Send the launch tag when the host supports toplevel tagging. | [Per-launch adaptive sync](#adaptive-sync-launch-tag) |
| `--exit-when-empty[=seconds]` | Set the grace period after the last window closes. The default with the option enabled is 30 seconds. | [Empty-window timeout](#exit-when-empty) |
| `--force-grab-cursor` | Confine the host pointer in visible-cursor mode and lock it in relative mode. | [Visible cursor confinement](#confine-forced-grab) |
| `--pipewire-capture-fps FPS` | Cap capture cadence independently of display refresh. | [Capture size and rate limits](#pipewire-capture-limits) |
| `--pipewire-capture-size WIDTHxHEIGHT` | Bound the capture size while preserving aspect ratio. | [Capture size and rate limits](#pipewire-capture-limits) |
| `--track-app-size` | Follow the focused app's window size. | [Window size tracking](#track-app-size) |

#### Environment variables

| Setting | Effect | Patch |
| --- | --- | --- |
| `GAMESCOPE_HOST_FRAME_LOG` | Write presentation timing to a new CSV file at the supplied path. | [Host frame logging](#nested-host-frame-log) |
| `GAMESCOPE_WAYLAND_XTEST_MOUSE=1` | Enable the XTEST input bridge at startup. | [Host XTEST input](#host-xtest-mouse) |
| `gamescope_pipewire_device_local=1` | Prefer device-local memory for DMA-BUF capture in builds with scripting support. | [Device-local capture buffers](#pipewire-device-local) |

#### Console variables

| Setting | Effect | Patch |
| --- | --- | --- |
| `capture_hdr_peak_nits` | Set the source peak for BT.2390 highlight roll-off. Zero disables roll-off. | [HDR capture tone mapping](#capture-tonemap) |
| `capture_sdr_white_nits` | Set the luminance mapped to white. The default is 500 nits. | [HDR capture tone mapping](#capture-tonemap) |
| `capture_tonemap_operator` | Choose luma (1), independent channels (2), or maximum channel (3, the default). | [HDR capture tone mapping](#capture-tonemap) |
| `shutdown_grace_period_ms <ms>` | Set the shutdown grace period in milliseconds. The default is 10000 and zero exits immediately. | [Ordered shutdown](#ordered-shutdown) |
| `track_app_size_debug 1` | Log viewport changes. | [Window size tracking](#track-app-size) |
| `wayland_explicit_sync` | Use host DRM synchronization objects when available. Enabled by default. | [Explicit host synchronization](#nested-host-syncobj) |
| `wayland_output_ring_backpressure 0` | Allow reuse when the host holds every output buffer. | [Output buffer backpressure](#output-ring-gate) |

### Source patch prerequisites

Each row lists direct dependencies in stack order. When applying commits by hand, include their dependencies too. A standalone topic branch already includes that chain and may start from an earlier upstream revision.

<details><summary>Frame timing</summary>

| Patch | Apply after |
| --- | --- |
| [`adaptive-sync-launch-tag`](#adaptive-sync-launch-tag) | [`host-selection-sync`](#host-selection-sync) |
| [`adaptive-sync-fifo-cap`](#adaptive-sync-fifo-cap) | [`patch-tests`](#patch-tests) |
| [`nested-feedback-content-plane`](#nested-feedback-content-plane) | [`patch-tests`](#patch-tests), [`host-xtest-mouse`](#host-xtest-mouse) |
| [`nested-host-frame-log`](#nested-host-frame-log) | [`nested-host-syncobj`](#nested-host-syncobj) |
| [`content-type`](#content-type) | [`tearing-hints`](#tearing-hints) |
| [`tearing-hints`](#tearing-hints) | [`image-description-leak`](#image-description-leak), [`color-manager-gate`](#color-manager-gate), [`track-app-size`](#track-app-size) |

</details>

<details><summary>Rendering and scanout</summary>

| Patch | Apply after |
| --- | --- |
| [`nested-host-syncobj`](#nested-host-syncobj) | [`keep-toplevel-mapped`](#keep-toplevel-mapped), [`adaptive-sync-launch-tag`](#adaptive-sync-launch-tag), [`nested-scanout-feedback`](#nested-scanout-feedback), [`nested-feedback-content-plane`](#nested-feedback-content-plane) |
| [`output-ring-gate`](#output-ring-gate) | [`patch-tests`](#patch-tests), [`subsurface-scale`](#subsurface-scale), [`content-driven-hdr`](#content-driven-hdr), [`track-app-size`](#track-app-size) |
| [`nested-scanout-feedback`](#nested-scanout-feedback) | [`patch-tests`](#patch-tests), [`confine-region`](#confine-region), [`hdr-offer-from-host`](#hdr-offer-from-host) |

</details>

<details><summary>Color and capture</summary>

| Patch | Apply after |
| --- | --- |
| [`color-manager-gate`](#color-manager-gate) | [`patch-tests`](#patch-tests), [`icon-validation`](#icon-validation), [`image-description-ready`](#image-description-ready), [`cursor-surface-scale`](#cursor-surface-scale) |
| [`hdr-offer-from-host`](#hdr-offer-from-host) | [`patch-tests`](#patch-tests), [`format32-long`](#format32-long), [`color-manager-gate`](#color-manager-gate), [`host-xtest-mouse`](#host-xtest-mouse) |
| [`atomic-output-globals`](#atomic-output-globals) | [`patch-tests`](#patch-tests) |
| [`pipewire-capture-pacing`](#pipewire-capture-pacing) | [`patch-tests`](#patch-tests) |
| [`pipewire-capture-limits`](#pipewire-capture-limits) | [`pipewire-capture-pacing`](#pipewire-capture-pacing), [`pipewire-shutdown`](#pipewire-shutdown), [`track-app-size`](#track-app-size) |
| [`capture-tonemap`](#capture-tonemap) | [`patch-tests`](#patch-tests), [`pipewire-reconnect`](#pipewire-reconnect), [`pipewire-device-local`](#pipewire-device-local), [`hdr-offer-from-host`](#hdr-offer-from-host) |
| [`pipewire-device-local`](#pipewire-device-local) | [`pipewire-failed-buffers`](#pipewire-failed-buffers), [`pipewire-capture-limits`](#pipewire-capture-limits) |
| [`pipewire-async-capture`](#pipewire-async-capture) | [`pipewire-capture-limits`](#pipewire-capture-limits) |
| [`pipewire-failed-buffers`](#pipewire-failed-buffers) | [`pipewire-reconnect`](#pipewire-reconnect) |
| [`pipewire-reconnect`](#pipewire-reconnect) | [`pipewire-capture-pacing`](#pipewire-capture-pacing) |
| [`pipewire-shutdown`](#pipewire-shutdown) | [`pipewire-reconnect`](#pipewire-reconnect) |

</details>

<details><summary>Windows and processes</summary>

| Patch | Apply after |
| --- | --- |
| [`track-app-size`](#track-app-size) | [`patch-tests`](#patch-tests), [`null-fb-present`](#null-fb-present), [`pipewire-shutdown`](#pipewire-shutdown) |
| [`keep-toplevel-mapped`](#keep-toplevel-mapped) | [`track-app-size`](#track-app-size) |
| [`subsurface-scale`](#subsurface-scale) | [`patch-tests`](#patch-tests) |
| [`icon-validation`](#icon-validation) | [`patch-tests`](#patch-tests) |
| [`exit-when-empty`](#exit-when-empty) | [`patch-tests`](#patch-tests), [`ordered-shutdown`](#ordered-shutdown), [`track-app-size`](#track-app-size), [`keep-toplevel-mapped`](#keep-toplevel-mapped) |
| [`proc-stat-parse`](#proc-stat-parse) | [`patch-tests`](#patch-tests) |
| [`ordered-shutdown`](#ordered-shutdown) | [`patch-tests`](#patch-tests), [`proc-stat-parse`](#proc-stat-parse) |
| [`wayland-error-shutdown`](#wayland-error-shutdown) | [`ordered-shutdown`](#ordered-shutdown) |

</details>

<details><summary>Input and clipboard</summary>

| Patch | Apply after |
| --- | --- |
| [`pointer-focus-churn`](#pointer-focus-churn) | [`held-button-focus`](#held-button-focus), [`presentation-feedback-cancel`](#presentation-feedback-cancel), [`wayland-error-shutdown`](#wayland-error-shutdown), [`output-ring-gate`](#output-ring-gate), [`content-type`](#content-type) |
| [`modifier-forwarding`](#modifier-forwarding) | [`patch-tests`](#patch-tests) |
| [`cursor-surface-scale`](#cursor-surface-scale) | [`subsurface-scale`](#subsurface-scale) |
| [`confine-region`](#confine-region) | [`patch-tests`](#patch-tests) |
| [`confine-forced-grab`](#confine-forced-grab) | [`host-xtest-mouse`](#host-xtest-mouse) |
| [`host-selection-sync`](#host-selection-sync) | [`patch-tests`](#patch-tests), [`content-type`](#content-type) |
| [`host-xtest-mouse`](#host-xtest-mouse) | [`patch-tests`](#patch-tests), [`modifier-forwarding`](#modifier-forwarding), [`wayland-client-buffer`](#wayland-client-buffer), [`pointer-focus-churn`](#pointer-focus-churn), [`host-selection-sync`](#host-selection-sync) |

</details>

## Source

- [Full patch series](https://github.com/KogasaPls/gamescope/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/gamescope/tree/f3f65ec2e0a02417409e19913593f3cfd8499484)
- [Upstream base](https://github.com/ValveSoftware/gamescope/commit/8a180a3fa99629c9dde57173d12328dc08d1b2fb)

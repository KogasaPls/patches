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

- <a name="adaptive-sync-launch-tag"></a>[Per-launch adaptive sync](https://github.com/KogasaPls/gamescope/blob/cebf00c69fbaac99f96088930095c443e16527b4/src/Backends/WaylandBackend.cpp#L2272): With `--adaptive-sync`, Gamescope tags its outer Wayland window when creating it so a host supporting toplevel tagging can match the `adaptive-sync` tag in a [per-window VRR rule](../features/adaptive-sync.md).
- <a name="adaptive-sync-fifo-cap"></a>[FIFO frame pacing](https://github.com/KogasaPls/gamescope/blob/78575f7c33cde582779bb0b537184667c688b303/src/vrr_fifo_latch.hpp): While variable refresh is active, Gamescope takes at most one queued FIFO frame per window in each refresh cycle.

### Presentation feedback

Wayland presentation feedback records when the host desktop displayed a submitted frame or whether it discarded the frame.

- <a name="adaptive-sync-presentation-feedback"></a>[Guest presentation timestamps under VRR](https://github.com/KogasaPls/gamescope/blob/8e55d625f02a95ce5c49aa84613db5a3d178bbf4/src/steamcompmgr.cpp#L8556): When a frame becomes ready between timer ticks under variable refresh, Gamescope gives the guest a current presentation estimate and reports a refresh interval of zero.
- <a name="source-frame-present-timing"></a>[Presentation timing for generated frames](https://github.com/KogasaPls/gamescope/blob/849732072bc2f911311acf84b6e8e3c30e6d3861/layer/gamescope_frame_generation.h): A frame generator can give the Vulkan layer a relative target for each interpolated frame. Gamescope measures each target from the last application frame, so a sequence of generated frames shares one timing reference.
- <a name="nested-producer-targets"></a>[Scheduled presentation on nested Wayland](https://github.com/KogasaPls/gamescope/blob/5c8f2083ecf9b6c21b8e818c3e59c9e145666e39/src/Utils/PresentTiming.h#L57): When a producer supplies a presentation target, Gamescope uses the host's refresh feedback to hold the image until the appropriate refresh. A deferred FIFO image keeps its place only while the window still has a latch available for that refresh.
- <a name="nested-feedback-content-plane"></a>[Content-plane feedback](https://github.com/KogasaPls/gamescope/commit/eab7ad7a4f202f950b21e63496e97a15b6e15612): Gamescope requests presentation feedback on the surface carrying the game image, so upscaled and letterboxed games still receive timestamps and adaptive-sync reports when the image is not on the outer window's main surface.
- <a name="nested-host-frame-log"></a>[Guest and host frame logging](https://github.com/KogasaPls/gamescope/commit/44bea2a8d12287e1d56b7bdb9123dd55beec1036): Gamescope records host submissions and presentation results in one CSV file and can record incoming guest frames in another. Matching frame IDs connect a guest buffer commit to the host presentation for timing analysis.
- <a name="presentation-feedback-cancel"></a>[Feedback cancellation](https://github.com/KogasaPls/gamescope/commit/2a73322785dcb343bfa0d6336f29ac2d48518863): Destroying a plane cancels its outstanding Wayland presentation-feedback requests so late callbacks cannot access freed memory.

### Host presentation hints

- <a name="content-type"></a>[Game content type](https://github.com/KogasaPls/gamescope/commit/9a3432650d4bd4dec0345492f26a9f1f50d037c8): Gamescope marks its outer window as game content through `wp_content_type_v1` so the host desktop can use that hint when choosing scheduling or refresh policy.
- <a name="tearing-hints"></a>[Fullscreen tearing hints](https://github.com/KogasaPls/gamescope/commit/4644cf44d32ed5132628536641428ba1a63e8451): For fullscreen frames, Gamescope forwards the client's tearing preference through `wp_tearing_control_v1`, allowing `--immediate-flips` to take effect on supporting Wayland hosts.

## Rendering and scanout

### Buffer synchronization and reuse

An image that Gamescope has finished rendering can still be in use by the host. Before writing to that buffer again, Gamescope has to wait for the host to release it.

- <a name="child-framebuffer-lock"></a>[Framebuffer references during a surface-tree repaint](https://github.com/KogasaPls/gamescope/blob/8ac3677b54bc3ca0da43c6b4819730b58a47597e/src/backend.cpp#L84): Gamescope reuses the Wayland lock when a repaint takes or releases a client framebuffer reference. Other threads acquire the lock before touching the buffer, so repainting a child surface can proceed without locking the same mutex twice.
- <a name="nested-host-syncobj"></a>[Explicit host synchronization](https://github.com/KogasaPls/gamescope/commit/8b7b28dd235d3d5b67a25c225f8fdf07251c7951): On hosts supporting DRM synchronization objects, Gamescope passes per-frame acquire and release points that mark when the host can read the buffer and when Gamescope can reuse it.
- <a name="output-ring-gate"></a>[Output buffer backpressure](https://github.com/KogasaPls/gamescope/blob/010b1d42cc32dfc8c5e36e0bf58fdd82aad80de3/src/output_ring.hpp): If the host still holds every composited output buffer, Gamescope skips rendering a new composited frame so it does not overwrite an image the host is still displaying.

### Direct scanout and compositing

- <a name="nested-scanout-feedback"></a>[Scanout format feedback](https://github.com/KogasaPls/gamescope/blob/2754804e269da4515d9dd2d01e739d882b69ad50/src/dmabuf_feedback_helpers.hpp): The client supplying the visible buffer receives the host's per-surface scanout formats so it can allocate images eligible for direct scanout.
- <a name="modifier-max-extent"></a>[Format modifier size checks](https://github.com/KogasaPls/gamescope/blob/256291ad37be22d9bcbc0975bffa556517e66fb3/src/rendervulkan.cpp#L2311): Before allocating a scanout buffer, Gamescope checks the Vulkan image size limit for each DRM format modifier and skips modifiers too small for the requested dimensions.
  Adapts [njdom24's PR #2049](https://github.com/ValveSoftware/gamescope/pull/2049).
- <a name="null-fb-present"></a>[Framebuffer fallback](https://github.com/KogasaPls/gamescope/commit/9ebb42fca8273c23606c38cbbf22b46e91bb1ba4): Gamescope composites layers that lack a backend framebuffer and handles their textures safely when they reach the presentation path.

### Vulkan compatibility

- <a name="rendervulkan-private-booleans"></a>[Mesa image import](https://github.com/KogasaPls/gamescope/commit/cdaa2379e6af93373eb75f9174d8273555d0758d): Gamescope matches Mesa's private window-system integration (WSI) structure layout so the driver reads initialized synchronization and scanout flags when importing images.
  Based on [HansKristian-Work's PR #2247](https://github.com/ValveSoftware/gamescope/pull/2247).
- <a name="wsi-flagged-queues"></a>[Vulkan queue dispatch](https://github.com/KogasaPls/gamescope/commit/87892b447532b6a7d418450599670a05846739f9): The Vulkan WSI layer registers and tears down queues created with flags so clients keep a valid dispatch table on their first presentation.
  Backports [briansperling's vkroots PR #17](https://github.com/Joshua-Ashton/vkroots/pull/17).

## Color and capture

<a name="color-and-output"></a>
### Display color and HDR

For nested HDR, Gamescope negotiates color capabilities with the host desktop and advertises supported formats to the game. For washed-out or clipped colors in an SDR recording of an HDR game, see [HDR capture tone mapping](#capture-tonemap).

- <a name="color-manager-gate"></a>[Host color capabilities](https://github.com/KogasaPls/gamescope/commit/e66ab1d863004ae675bc3c4b0a326956029e6896): Gamescope checks the host's advertised color-management features individually so nested HDR works on desktops implementing only the subset Gamescope needs.
  Available on a [standalone topic branch](https://github.com/KogasaPls/gamescope/tree/4a6c751638ad825fa4205f2b4ff900336a3222d0).
- <a name="hdr-offer-from-host"></a>[HDR10 for Vulkan and DXVK](https://github.com/KogasaPls/gamescope/blob/19c1dd7fdd61d9b35238ccab5fe983d04e684b63/src/hdr_client_offer.hpp): When HDR is enabled and the host accepts HDR10, Gamescope offers HDR10 to Vulkan and DXVK clients even if the host initially prefers SDR.
- <a name="content-driven-hdr"></a>[Content-driven HDR](https://github.com/KogasaPls/gamescope/commit/0228620cc0ce9c3f3b211d317dd6716c30fecb93): Nested Wayland output follows the content's HDR state and requests a fresh frame when the transfer function changes.
- <a name="image-description-ready"></a>[Image description readiness](https://github.com/KogasaPls/gamescope/commit/25ea8407b4a4590483de503a78475679e675cb8d): Gamescope waits for the host to accept a Wayland color description before using it and continues presenting if the host rejects it.
- <a name="image-description-leak"></a>[Image description cleanup](https://github.com/KogasaPls/gamescope/commit/bdf5dc321a27327507faec495ad663fc68b11e54): Destroying a Wayland plane releases its current color image description.
- <a name="atomic-output-globals"></a>[Atomic output state](https://github.com/KogasaPls/gamescope/commit/c811abc05f3cab01d91d75bb385849a70d68cf75): The input, capture, and display-timing threads read output dimensions, refresh rate, and HDR state atomically as those values change.

<a name="capture-and-screenshots"></a>
### Recording and screenshots

Gamescope can present a game in HDR at its full resolution and refresh rate while producing PipeWire recordings or screenshots at independent settings.

- <a name="pipewire-capture-pacing"></a>[PipeWire capture pacing](https://github.com/KogasaPls/gamescope/blob/7555824c1c396ce2f3c351e828cad02b5204a1ae/src/pipewire_capture_pacing.hpp): PipeWire capture follows the recording client's negotiated frame rate independently of the display refresh rate.
- <a name="pipewire-capture-limits"></a>[Capture size and rate limits](https://github.com/KogasaPls/gamescope/commit/7c76ad8dd5e52edaa165120a4a99811a6f23b929): The `--pipewire-capture-size` and `--pipewire-capture-fps` options cap the stream's dimensions and frame rate while the game keeps its own display resolution and refresh rate.
- <a name="capture-tonemap"></a>[HDR capture tone mapping](https://github.com/KogasaPls/gamescope/commit/d3e8a66cc97e7cfec7dda4a34cb7b02dc7893b42): For HDR content, console variables set the SDR white level and BT.2390 highlight roll-off used in PipeWire recordings and screenshots.

### PipeWire buffers and streams

- <a name="pipewire-device-local"></a>[Device-local capture buffers](https://github.com/KogasaPls/gamescope/blob/9e9ae1d9fdefceff5bd0ed0b7610db755c90a52b/src/pipewire_device_local.hpp): With `gamescope_pipewire_device_local=1`, direct PipeWire DMA-BUF capture prefers GPU-local textures and falls back to host-visible memory when needed.
- <a name="pipewire-async-capture"></a>[Asynchronous capture](https://github.com/KogasaPls/gamescope/commit/c71adaaabbd2222cc7b202fe65fcb4ecd31a2086): The PipeWire worker publishes completed capture frames asynchronously so Gamescope can keep processing display events while the GPU finishes the copy.
- <a name="pipewire-failed-buffers"></a>[Capture buffer validation](https://github.com/KogasaPls/gamescope/commit/e092a80f58f40417c288543e5ceb23b465c46660): If an individual capture buffer fails to initialize, Gamescope withholds it so the stream can continue using the remaining buffers.
  Adapts [Danielslay86's PR #2460](https://github.com/ValveSoftware/gamescope/pull/2460).
- <a name="pipewire-reconnect"></a>[Stream reconnection](https://github.com/KogasaPls/gamescope/commit/40f74235367103bdeb564029378e175348e60210): When a PipeWire stream fails or is removed, Gamescope recreates it under the original node name so consumers looking it up by name can reconnect.
  Adapts [unsound-mint's PR #2522](https://github.com/ValveSoftware/gamescope/pull/2522).
- <a name="pipewire-shutdown"></a>[Stream shutdown](https://github.com/KogasaPls/gamescope/commit/3f82127b253f9fc068b0b6fb834037ca0f17669d): Gamescope stops the PipeWire thread before tearing down the backend so a late format renegotiation cannot touch a destroyed backend.

<a name="desktop-integration"></a>
## Windows and processes

<a name="window-management"></a>
<a name="compatibility-with-specific-software"></a>
### The outer window

The desktop manages Gamescope as a single outer window. A launcher and the game it starts share that window as their individual client windows open and close.

- <a name="track-app-size"></a>[Window size tracking](https://github.com/KogasaPls/gamescope/commit/262217a4e094e16d8fa247e9d2a75077565d95be): With `--track-app-size`, the floating outer window resizes to match the focused client window (implying `--max-scale 1`).
- <a name="keep-toplevel-mapped"></a>[Launcher handoff](https://github.com/KogasaPls/gamescope/commit/a6714ed10bacea59147750e8dd23d35d70f39e8c): Gamescope keeps its outer window mapped with a black frame when no client window is focused, preserving its tile in a tiling desktop between a launcher closing and the game opening.
- <a name="fullscreen-null-connector"></a>[Fullscreen shortcut guard](https://github.com/KogasaPls/gamescope/commit/67433766e6731075f0331652815d38fa27b46e42): After an output connector is destroyed, Gamescope ignores fullscreen shortcuts for it instead of crashing on the input thread.

### Client windows

- <a name="ewmh-maximize-desktop"></a>[X11 maximization](https://github.com/KogasaPls/gamescope/commit/a91179e8f42b322c80cacce7170ab5d5a359d47c): Maximized X11 desktop windows fill the output even when they supply size hints and have no Gamescope app ID.
  Carries the desktop-window part of [eerii's PR #2533](https://github.com/ValveSoftware/gamescope/pull/2533).
- <a name="subsurface-scale"></a>[Fractional-scale positioning](https://github.com/KogasaPls/gamescope/commit/509b54fc3f827985eb51182824f3baf39b5890b5): Fractional-scale coordinate conversion preserves negative subsurface positions so layers extending above or left of the output stay in place.
- <a name="icon-validation"></a>[X11 icon validation](https://github.com/KogasaPls/gamescope/commit/a2b21349a683f4988fc66ceb6d707c5c5adb5190): Gamescope validates X11 window-icon records before reading them and chooses the largest valid icon within the size limit.
- <a name="format32-long"></a>[X11 property encoding](https://github.com/KogasaPls/gamescope/commit/8a6312d386614401fb1cac56830310bd948239cf): Format-32 X11 properties are passed to Xlib as arrays of `long`, fixing element spacing and out-of-bounds scalar reads on 64-bit Linux (LP64).

### Process lifetime

- <a name="exit-when-empty"></a>[Empty-window timeout](https://github.com/KogasaPls/gamescope/commit/cb54137af68d932ac430a7a897bf91ebf554756b): With `--exit-when-empty`, Gamescope starts a grace period once the last displayable window closes and exits if none returns, even when a launcher leaves helper processes running.
- <a name="proc-stat-parse"></a>[Child process tracking](https://github.com/KogasaPls/gamescope/commit/446b092da4b41fa2e78737a86dcf5124b36183e9): Process tracking handles executable names containing spaces or parentheses and distinguishes zombie processes from multithreaded processes still running.
  Uses part of [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files).
- <a name="ordered-shutdown"></a>[Ordered shutdown](https://github.com/KogasaPls/gamescope/commit/4c82aa58c1c72b309e0b10ef94d79b6b6b58bb97): On shutdown, Gamescope asks launched processes to exit while Xwayland is still running; a timeout or a second termination signal forces immediate exit.
  Adapts [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files).
  Available on a [standalone topic branch](https://github.com/KogasaPls/gamescope/tree/ea979ca27b2d5066dde082a2b8df2e8b4a5a1ea4).
- <a name="wayland-error-shutdown"></a>[Host disconnect handling](https://github.com/KogasaPls/gamescope/commit/edf506b6963b9ebc2ad78cf0ce92b2e72c046d96): If the host Wayland connection drops, Gamescope starts an orderly shutdown and releases host-held buffers so clients can keep presenting during the grace period.
  Adapts [adamsjo95's PR #2393](https://github.com/ValveSoftware/gamescope/pull/2393).

<a name="keyboard-pointer-and-clipboard"></a>
## Input and clipboard

### Keyboard and pointer events

- <a name="held-button-focus"></a>[Pointer focus during drags](https://github.com/KogasaPls/gamescope/commit/1f3ff285a2b0c61e626a9e5df0d49fb77af5d86c): The surface that receives a button press keeps pointer focus until the last held button is released, so drags and popups receive their matching release event.
- <a name="pointer-focus-churn"></a>[Input focus recovery](https://github.com/KogasaPls/gamescope/commit/9ce82011bbd3e02bdabd584e5c06ed462069494f): Gamescope keeps relative pointer motion flowing across host lock changes and releases any held buttons or keys when input focus leaves.
- <a name="modifier-forwarding"></a>[Keyboard modifier translation](https://github.com/KogasaPls/gamescope/commit/571593b9cb2bd653711ddd0e1488c3ee7af77055): Gamescope matches keyboard modifiers and layouts by name when the host and nested keymaps assign them different numeric indexes.
  Extends [bjornmp's PR #2273](https://github.com/ValveSoftware/gamescope/pull/2273).
  Available on a [standalone topic branch](https://github.com/KogasaPls/gamescope/tree/5f0eb37b3b12ed7714d2033025c2881605fe1d6e).
- <a name="wayland-client-buffer"></a>[Wayland event buffering](https://github.com/KogasaPls/gamescope/blob/96df21c91bf46657985ede1d87a9d50ff3db62c1/src/wlserver.cpp#L2045): The Wayland event buffer can grow during input bursts so a temporarily busy Xwayland client stays connected (requires Wayland 1.23).
  Similar changes landed in [Sway #8532](https://github.com/swaywm/sway/pull/8532) and [labwc #3400](https://github.com/labwc/labwc/pull/3400/files).

### Cursor scaling and confinement

- <a name="cursor-surface-scale"></a>[Fractional cursor scaling](https://github.com/KogasaPls/gamescope/commit/55e6bf92a055fcd14cce17d304a7fcb53d16ad44): At fractional scales, Gamescope scales the host cursor and hotspot together, reuses the cursor surface, and retains each cursor buffer until the host releases it.
  Adapts [connormclaud's PR #2441](https://github.com/ValveSoftware/gamescope/pull/2441).
  Available on a [standalone topic branch](https://github.com/KogasaPls/gamescope/tree/ff71d33bcf4a581161b92bbcad7b95863f4266db).
- <a name="confine-region"></a>[Pointer confinement regions](https://github.com/KogasaPls/gamescope/commit/23a3892afc391115373a62e4d7684e1214c59971): Pointer confinement ignores empty regions and clamps the pointer to a valid point when confinement starts or motion begins outside the region.
  Available on a [standalone topic branch](https://github.com/KogasaPls/gamescope/tree/5313a2e665e3d39a7554741908ae35bb8a3f18ea).
- <a name="confine-forced-grab"></a>[Visible cursor confinement](https://github.com/KogasaPls/gamescope/commit/fb45bf621cf982a515e272cc99dbad91f741f6e8): On Wayland, `--force-grab-cursor` confines a visible cursor to the nested window and locks it only for relative input, leaving the host free to draw the visible cursor on its own hardware plane.

### Host clipboard and automation

- <a name="host-selection-sync"></a>[Clipboard and primary selection](https://github.com/KogasaPls/gamescope/blob/82b3efba0fd8f90b46145b0356094e57a14c70bf/src/Backends/WaylandSelection.cpp): Host applications and nested clients share clipboard and primary-selection text through Wayland data control (requires `wayland-protocols` 1.39 or newer at build time).
- <a name="host-xtest-mouse"></a>[Host XTEST input](https://github.com/KogasaPls/gamescope/blob/56f366ab4325e69ebf3047357ec73206dfc6f7be/src/Backends/HostXTestInput.hpp): An experimental XTEST bridge forwards relative motion and key events from host XTEST clients while Gamescope is focused. Enable it at startup with `GAMESCOPE_WAYLAND_XTEST_MOUSE=1` (requires XTEST, RECORD, and XI2).

## Build and tests

- <a name="fast-math-scope"></a>[Fast-math compiler scope](https://github.com/KogasaPls/gamescope/commit/5d3d600c1e2910f292f86743be6ac0b7c9a4db9c): The build restricts fast-math compiler flags to the color lookup-table code so the rest of the compositor and renderer keep standard IEEE floating-point behavior.
  Adapts [sharkautarch's PR #1494](https://github.com/ValveSoftware/gamescope/pull/1494).
- <a name="patch-tests"></a>[Meson patch tests](https://github.com/KogasaPls/gamescope/commit/5a125c15fca6bf6a3edbc80dfaff07ab1e074eef): Meson builds downstream helper tests as a separate target and runs the linked Gamescope binary with `--version` to catch startup failures.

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
| `GAMESCOPE_GUEST_FRAME_LOG` | Write guest buffer receipt times and frame IDs to a new CSV file at the supplied path. | [Guest and host frame logging](#nested-host-frame-log) |
| `GAMESCOPE_HOST_FRAME_LOG` | Write host submission and presentation timing to a new CSV file at the supplied path. | [Guest and host frame logging](#nested-host-frame-log) |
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
| [`nested-producer-targets`](#nested-producer-targets) | [`adaptive-sync-fifo-cap`](#adaptive-sync-fifo-cap), [`adaptive-sync-presentation-feedback`](#adaptive-sync-presentation-feedback), [`nested-feedback-content-plane`](#nested-feedback-content-plane) |
| [`nested-feedback-content-plane`](#nested-feedback-content-plane) | [`host-xtest-mouse`](#host-xtest-mouse) |
| [`nested-host-frame-log`](#nested-host-frame-log) | [`nested-producer-targets`](#nested-producer-targets), [`nested-host-syncobj`](#nested-host-syncobj) |
| [`content-type`](#content-type) | [`tearing-hints`](#tearing-hints) |
| [`tearing-hints`](#tearing-hints) | [`image-description-leak`](#image-description-leak), [`source-frame-present-timing`](#source-frame-present-timing), [`color-manager-gate`](#color-manager-gate), [`track-app-size`](#track-app-size) |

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
- [Cataloged revision](https://github.com/KogasaPls/gamescope/tree/44bea2a8d12287e1d56b7bdb9123dd55beec1036)
- [Upstream base](https://github.com/ValveSoftware/gamescope/commit/b1cc416f924d26bd65b773b4bc44e93bbf89ed83)

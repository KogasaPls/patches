<a name="patches-in-this-fork"></a>
# Gamescope

Gamescope is Valve's game compositor. In nested Wayland mode, a game presents frames to Gamescope, and Gamescope presents them in a window managed by the host desktop.

<a name="index"></a>
<a name="bug-fixes"></a>
<a name="patch-topics"></a>
<a name="source-patch-prerequisites"></a>
## Patch application order

1. <a name="patch-tests"></a>[**Meson patch tests**](https://github.com/KogasaPls/gamescope/commit/5a125c15fca6bf6a3edbc80dfaff07ab1e074eef)<a name="build-and-tests"></a>. Meson builds downstream helper tests as a separate target and runs the linked Gamescope binary with `--version` to catch startup failures.

2. <a name="rendervulkan-private-booleans"></a>[**Mesa image import**](https://github.com/KogasaPls/gamescope/commit/cdaa2379e6af93373eb75f9174d8273555d0758d)<a name="rendering-and-scanout"></a><a name="vulkan-compatibility"></a>. Gamescope matches Mesa's private window-system integration (WSI) structure layout so the driver reads initialized synchronization and scanout flags when importing images. Adapted from [HansKristian-Work's PR #2247](https://github.com/ValveSoftware/gamescope/pull/2247) (also updates the image-create structure).

3. <a name="held-button-focus"></a>[**Pointer focus during drags**](https://github.com/KogasaPls/gamescope/commit/1f3ff285a2b0c61e626a9e5df0d49fb77af5d86c)<a name="keyboard-pointer-and-clipboard"></a><a name="input-and-clipboard"></a><a name="keyboard-and-pointer-events"></a>. The surface that receives a button press keeps pointer focus until the last held button is released, so drags and popups receive their matching release event.

4. <a name="confine-region"></a>[**Pointer confinement regions**](https://github.com/KogasaPls/gamescope/commit/23a3892afc391115373a62e4d7684e1214c59971)<a name="cursor-scaling-and-confinement"></a>. Pointer confinement ignores empty regions and clamps the pointer to a valid point when confinement starts or motion begins outside the region. Requires patch [1](#patch-tests).

5. <a name="presentation-feedback-cancel"></a>[**Feedback cancellation**](https://github.com/KogasaPls/gamescope/commit/2a73322785dcb343bfa0d6336f29ac2d48518863)<a name="frame-presentation"></a><a name="frame-timing"></a><a name="presentation-feedback"></a>. Destroying a plane cancels its outstanding Wayland presentation-feedback requests so late callbacks cannot access freed memory.

6. <a name="modifier-forwarding"></a>[**Keyboard modifier translation**](https://github.com/KogasaPls/gamescope/commit/571593b9cb2bd653711ddd0e1488c3ee7af77055). Gamescope matches keyboard modifiers and layouts by name when the host and nested keymaps assign them different numeric indexes. Adapted from [bjornmp's PR #2273](https://github.com/ValveSoftware/gamescope/pull/2273) (includes downstream fixes). Requires patch [1](#patch-tests).

7. <a name="format32-long"></a>[**X11 property encoding**](https://github.com/KogasaPls/gamescope/commit/8a6312d386614401fb1cac56830310bd948239cf)<a name="desktop-integration"></a><a name="windows-and-processes"></a><a name="client-windows"></a>. Format-32 X11 properties are passed to Xlib as arrays of `long`, fixing element spacing and out-of-bounds scalar reads on 64-bit Linux (LP64).

8. <a name="fullscreen-null-connector"></a>[**Fullscreen shortcut guard**](https://github.com/KogasaPls/gamescope/commit/67433766e6731075f0331652815d38fa27b46e42)<a name="window-management"></a><a name="compatibility-with-specific-software"></a><a name="the-outer-window"></a>. After an output connector is destroyed, Gamescope ignores fullscreen shortcuts for it instead of crashing on the input thread.

9. <a name="fast-math-scope"></a>[**Fast-math compiler scope**](https://github.com/KogasaPls/gamescope/commit/5d3d600c1e2910f292f86743be6ac0b7c9a4db9c). The build restricts fast-math compiler flags to the color lookup-table code so the rest of the compositor and renderer keep standard IEEE floating-point behavior. Adapted from [sharkautarch's PR #1494](https://github.com/ValveSoftware/gamescope/pull/1494).

10. <a name="icon-validation"></a>[**X11 icon validation**](https://github.com/KogasaPls/gamescope/commit/a2b21349a683f4988fc66ceb6d707c5c5adb5190). Gamescope validates X11 window-icon records before reading them and chooses the largest valid icon within the size limit. Requires patch [1](#patch-tests).

11. <a name="atomic-output-globals"></a>[**Atomic output state**](https://github.com/KogasaPls/gamescope/commit/c811abc05f3cab01d91d75bb385849a70d68cf75)<a name="color-and-capture"></a><a name="color-and-output"></a><a name="display-color-and-hdr"></a>. The input, capture, and display-timing threads read output dimensions, refresh rate, and HDR state atomically as those values change. Requires patch [1](#patch-tests).

12. <a name="null-fb-present"></a>[**Framebuffer fallback**](https://github.com/KogasaPls/gamescope/commit/9ebb42fca8273c23606c38cbbf22b46e91bb1ba4)<a name="direct-scanout-and-compositing"></a>. Gamescope composites layers that lack a backend framebuffer and handles their textures safely when they reach the presentation path.

13. <a name="subsurface-scale"></a>[**Fractional-scale positioning**](https://github.com/KogasaPls/gamescope/commit/509b54fc3f827985eb51182824f3baf39b5890b5). Fractional-scale coordinate conversion preserves negative subsurface positions so layers extending above or left of the output stay in place. Requires patch [1](#patch-tests).

14. <a name="image-description-leak"></a>[**Image description cleanup**](https://github.com/KogasaPls/gamescope/commit/bdf5dc321a27327507faec495ad663fc68b11e54). Destroying a Wayland plane releases its current color image description.

15. <a name="image-description-ready"></a>[**Image description readiness**](https://github.com/KogasaPls/gamescope/commit/25ea8407b4a4590483de503a78475679e675cb8d). Gamescope waits for the host to accept a Wayland color description before using it and continues presenting if the host rejects it.

16. <a name="pipewire-capture-pacing"></a>[**PipeWire capture pacing**](https://github.com/KogasaPls/gamescope/blob/7555824c1c396ce2f3c351e828cad02b5204a1ae/src/pipewire_capture_pacing.hpp)<a name="capture-and-screenshots"></a><a name="recording-and-screenshots"></a>. PipeWire capture follows the recording client's negotiated frame rate independently of the display refresh rate. Requires patch [1](#patch-tests).

17. <a name="wayland-client-buffer"></a>[**Wayland event buffering**](https://github.com/KogasaPls/gamescope/blob/96df21c91bf46657985ede1d87a9d50ff3db62c1/src/wlserver.cpp#L2045). The Wayland event buffer can grow during input bursts so a temporarily busy Xwayland client stays connected (requires Wayland 1.23). Related work on event buffering landed in [Sway #8532](https://github.com/swaywm/sway/pull/8532) and [labwc #3400](https://github.com/labwc/labwc/pull/3400/files).

18. <a name="modifier-max-extent"></a>[**Format modifier size checks**](https://github.com/KogasaPls/gamescope/blob/256291ad37be22d9bcbc0975bffa556517e66fb3/src/rendervulkan.cpp#L2311). Before allocating a scanout buffer, Gamescope checks the Vulkan image size limit for each DRM format modifier and skips modifiers too small for the requested dimensions. Adapted from [njdom24's PR #2049](https://github.com/ValveSoftware/gamescope/pull/2049).

19. <a name="ewmh-maximize-desktop"></a>[**X11 maximization**](https://github.com/KogasaPls/gamescope/commit/a91179e8f42b322c80cacce7170ab5d5a359d47c). Maximized X11 desktop windows fill the output even when they supply size hints and have no Gamescope app ID. Adapted from [eerii's PR #2533](https://github.com/ValveSoftware/gamescope/pull/2533) (desktop-window changes only).

20. <a name="cursor-surface-scale"></a>[**Fractional cursor scaling**](https://github.com/KogasaPls/gamescope/commit/55e6bf92a055fcd14cce17d304a7fcb53d16ad44). At fractional scales, Gamescope scales the host cursor and hotspot together, reuses the cursor surface, and retains each cursor buffer until the host releases it. Adapted from [connormclaud's PR #2441](https://github.com/ValveSoftware/gamescope/pull/2441). Requires patch [13](#subsurface-scale).

21. <a name="pipewire-reconnect"></a>[**Stream reconnection**](https://github.com/KogasaPls/gamescope/commit/40f74235367103bdeb564029378e175348e60210)<a name="pipewire-buffers-and-streams"></a>. When a PipeWire stream fails or is removed, Gamescope recreates it under the original node name so consumers looking it up by name can reconnect. Adapted from [unsound-mint's PR #2522](https://github.com/ValveSoftware/gamescope/pull/2522). Requires patch [16](#pipewire-capture-pacing).

22. <a name="pipewire-failed-buffers"></a>[**Capture buffer validation**](https://github.com/KogasaPls/gamescope/commit/e092a80f58f40417c288543e5ceb23b465c46660). If an individual capture buffer fails to initialize, Gamescope withholds it so the stream can continue using the remaining buffers. Adapted from [Danielslay86's PR #2460](https://github.com/ValveSoftware/gamescope/pull/2460). Requires patch [21](#pipewire-reconnect).

23. <a name="pipewire-shutdown"></a>[**Stream shutdown**](https://github.com/KogasaPls/gamescope/commit/3f82127b253f9fc068b0b6fb834037ca0f17669d). Gamescope stops the PipeWire thread before tearing down the backend so a late format renegotiation cannot touch a destroyed backend. Requires patch [21](#pipewire-reconnect).

24. <a name="proc-stat-parse"></a>[**Child process tracking**](https://github.com/KogasaPls/gamescope/commit/446b092da4b41fa2e78737a86dcf5124b36183e9)<a name="process-lifetime"></a>. Process tracking handles executable names containing spaces or parentheses and distinguishes zombie processes from multithreaded processes still running. Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files) (process-tracking changes only). Requires patch [1](#patch-tests).

25. <a name="ordered-shutdown"></a>[**Ordered shutdown**](https://github.com/KogasaPls/gamescope/commit/4c82aa58c1c72b309e0b10ef94d79b6b6b58bb97). On shutdown, Gamescope asks launched processes to exit while Xwayland is still running; a timeout or a second termination signal forces immediate exit. Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files). Requires patches [1](#patch-tests) and [24](#proc-stat-parse).

26. <a name="wayland-error-shutdown"></a>[**Host disconnect handling**](https://github.com/KogasaPls/gamescope/commit/edf506b6963b9ebc2ad78cf0ce92b2e72c046d96). If the host Wayland connection drops, Gamescope starts an orderly shutdown and releases host-held buffers so clients can keep presenting during the grace period. Adapted from [adamsjo95's PR #2393](https://github.com/ValveSoftware/gamescope/pull/2393). Requires patch [25](#ordered-shutdown).

27. <a name="wsi-flagged-queues"></a>[**Vulkan queue dispatch**](https://github.com/KogasaPls/gamescope/commit/87892b447532b6a7d418450599670a05846739f9). The Vulkan WSI layer registers and tears down queues created with flags so clients keep a valid dispatch table on their first presentation. Backported from [briansperling's vkroots PR #17](https://github.com/Joshua-Ashton/vkroots/pull/17).

28. <a name="adaptive-sync-fifo-cap"></a>[**FIFO frame pacing**](https://github.com/KogasaPls/gamescope/blob/78575f7c33cde582779bb0b537184667c688b303/src/vrr_fifo_latch.hpp)<a name="frame-delivery-and-adaptive-sync"></a><a name="nested-wayland-backend"></a><a name="variable-refresh"></a>. While variable refresh is active, Gamescope takes at most one queued FIFO frame per window in each refresh cycle. Requires patch [1](#patch-tests).

29. <a name="adaptive-sync-presentation-feedback"></a>[**Guest presentation timestamps under VRR**](https://github.com/KogasaPls/gamescope/blob/8e55d625f02a95ce5c49aa84613db5a3d178bbf4/src/steamcompmgr.cpp#L8556). When a frame becomes ready between timer ticks under variable refresh, Gamescope gives the guest a current presentation estimate and reports a refresh interval of zero.

30. <a name="child-framebuffer-lock"></a>[**Framebuffer references during a surface-tree repaint**](https://github.com/KogasaPls/gamescope/blob/8ac3677b54bc3ca0da43c6b4819730b58a47597e/src/backend.cpp#L84)<a name="buffer-synchronization-and-reuse"></a>. Gamescope reuses the Wayland lock when a repaint takes or releases a client framebuffer reference. Other threads acquire the lock before touching the buffer, so repainting a child surface can proceed without locking the same mutex twice.

31. <a name="source-frame-present-timing"></a>[**Presentation timing for generated frames**](https://github.com/KogasaPls/gamescope/blob/849732072bc2f911311acf84b6e8e3c30e6d3861/layer/gamescope_frame_generation.h). A frame generator can give the Vulkan layer a relative target for each interpolated frame. Gamescope measures each target from the last application frame, so a sequence of generated frames shares one timing reference.

32. <a name="color-manager-gate"></a>[**Host color capabilities**](https://github.com/KogasaPls/gamescope/commit/e66ab1d863004ae675bc3c4b0a326956029e6896). Gamescope checks the host's advertised color-management features individually so nested HDR works on desktops implementing only the subset Gamescope needs. Requires patches [1](#patch-tests), [10](#icon-validation), [15](#image-description-ready) and [20](#cursor-surface-scale).

33. <a name="content-driven-hdr"></a>[**Content-driven HDR**](https://github.com/KogasaPls/gamescope/commit/0228620cc0ce9c3f3b211d317dd6716c30fecb93). Nested Wayland output follows the content's HDR state and requests a fresh frame when the transfer function changes.

34. <a name="track-app-size"></a>[**Window size tracking**](https://github.com/KogasaPls/gamescope/commit/262217a4e094e16d8fa247e9d2a75077565d95be). With `--track-app-size`, the floating outer window resizes to match the focused client window (implying `--max-scale 1`). Requires patches [1](#patch-tests), [12](#null-fb-present) and [23](#pipewire-shutdown).

35. <a name="output-ring-gate"></a>[**Output buffer backpressure**](https://github.com/KogasaPls/gamescope/blob/010b1d42cc32dfc8c5e36e0bf58fdd82aad80de3/src/output_ring.hpp). If the host still holds every composited output buffer, Gamescope skips rendering a new composited frame so it does not overwrite an image the host is still displaying. Requires patches [1](#patch-tests), [13](#subsurface-scale), [33](#content-driven-hdr) and [34](#track-app-size).

36. <a name="keep-toplevel-mapped"></a>[**Launcher handoff**](https://github.com/KogasaPls/gamescope/commit/a6714ed10bacea59147750e8dd23d35d70f39e8c). A launcher and the game it starts share one outer window. Gamescope keeps that window mapped with a black frame while no client has focus, preserving its tile between the launcher closing and the game opening. Requires patch [34](#track-app-size).

37. <a name="exit-when-empty"></a>[**Empty-window timeout**](https://github.com/KogasaPls/gamescope/commit/cb54137af68d932ac430a7a897bf91ebf554756b). With `--exit-when-empty`, Gamescope starts a grace period once the last displayable window closes and exits if none returns, even when a launcher leaves helper processes running. Requires patches [1](#patch-tests), [25](#ordered-shutdown), [34](#track-app-size) and [36](#keep-toplevel-mapped).

38. <a name="tearing-hints"></a>[**Fullscreen tearing hints**](https://github.com/KogasaPls/gamescope/commit/4644cf44d32ed5132628536641428ba1a63e8451)<a name="host-presentation-hints"></a>. For fullscreen frames, Gamescope forwards the client's tearing preference through `wp_tearing_control_v1`, allowing `--immediate-flips` to take effect on supporting Wayland hosts. Requires patches [14](#image-description-leak), [31](#source-frame-present-timing), [32](#color-manager-gate) and [34](#track-app-size).

39. <a name="content-type"></a>[**Game content type**](https://github.com/KogasaPls/gamescope/commit/9a3432650d4bd4dec0345492f26a9f1f50d037c8). Gamescope marks its outer window as game content through `wp_content_type_v1` so the host desktop can use that hint when choosing scheduling or refresh policy. Requires patch [38](#tearing-hints).

40. <a name="pointer-focus-churn"></a>[**Input focus recovery**](https://github.com/KogasaPls/gamescope/commit/9ce82011bbd3e02bdabd584e5c06ed462069494f). Gamescope keeps relative pointer motion flowing across host lock changes and releases any held buttons or keys when input focus leaves. Requires patches [3](#held-button-focus), [5](#presentation-feedback-cancel), [26](#wayland-error-shutdown), [35](#output-ring-gate) and [39](#content-type).

41. <a name="host-selection-sync"></a>[**Clipboard and primary selection**](https://github.com/KogasaPls/gamescope/blob/82b3efba0fd8f90b46145b0356094e57a14c70bf/src/Backends/WaylandSelection.cpp)<a name="host-clipboard-and-automation"></a>. Host applications and nested clients share clipboard and primary-selection text through Wayland data control (requires `wayland-protocols` 1.39 or newer at build time). Requires patches [1](#patch-tests) and [39](#content-type).

42. <a name="host-xtest-mouse"></a>[**Host XTEST input**](https://github.com/KogasaPls/gamescope/blob/56f366ab4325e69ebf3047357ec73206dfc6f7be/src/Backends/HostXTestInput.hpp). An experimental XTEST bridge forwards relative motion and key events from host XTEST clients while Gamescope is focused. Enable it at startup with `GAMESCOPE_WAYLAND_XTEST_MOUSE=1` (requires XTEST, RECORD, and XI2). Requires patches [1](#patch-tests), [6](#modifier-forwarding), [17](#wayland-client-buffer), [40](#pointer-focus-churn) and [41](#host-selection-sync).

43. <a name="adaptive-sync-launch-tag"></a>[**Per-launch adaptive sync**](https://github.com/KogasaPls/gamescope/blob/cebf00c69fbaac99f96088930095c443e16527b4/src/Backends/WaylandBackend.cpp#L2272). With `--adaptive-sync`, Gamescope tags its outer Wayland window when creating it so a host supporting toplevel tagging can match the `adaptive-sync` tag in a [per-window VRR rule](../features/adaptive-sync.md). Requires patch [41](#host-selection-sync).

44. <a name="pipewire-capture-limits"></a>[**Capture size and rate limits**](https://github.com/KogasaPls/gamescope/commit/7c76ad8dd5e52edaa165120a4a99811a6f23b929). The `--pipewire-capture-size` and `--pipewire-capture-fps` options cap the stream's dimensions and frame rate while the game keeps its own display resolution and refresh rate. Requires patches [16](#pipewire-capture-pacing), [23](#pipewire-shutdown) and [34](#track-app-size).

45. <a name="pipewire-device-local"></a>[**Device-local capture buffers**](https://github.com/KogasaPls/gamescope/blob/9e9ae1d9fdefceff5bd0ed0b7610db755c90a52b/src/pipewire_device_local.hpp). With `gamescope_pipewire_device_local=1`, direct PipeWire DMA-BUF capture prefers GPU-local textures and falls back to host-visible memory when needed. Requires patches [22](#pipewire-failed-buffers) and [44](#pipewire-capture-limits).

46. <a name="pipewire-async-capture"></a>[**Asynchronous capture**](https://github.com/KogasaPls/gamescope/commit/c71adaaabbd2222cc7b202fe65fcb4ecd31a2086). The PipeWire worker publishes completed capture frames asynchronously so Gamescope can keep processing display events while the GPU finishes the copy. Requires patch [44](#pipewire-capture-limits).

47. <a name="hdr-offer-from-host"></a>[**HDR10 for Vulkan and DXVK**](https://github.com/KogasaPls/gamescope/blob/19c1dd7fdd61d9b35238ccab5fe983d04e684b63/src/hdr_client_offer.hpp). When HDR is enabled and the host accepts HDR10, Gamescope offers HDR10 to Vulkan and DXVK clients even if the host initially prefers SDR. Requires patches [1](#patch-tests), [7](#format32-long), [32](#color-manager-gate) and [42](#host-xtest-mouse).

48. <a name="capture-tonemap"></a>[**HDR capture tone mapping**](https://github.com/KogasaPls/gamescope/commit/d3e8a66cc97e7cfec7dda4a34cb7b02dc7893b42). Console variables set the SDR white level in PipeWire recordings and screenshots of HDR content. An optional BT.2390 roll-off preserves bright detail that would otherwise clip. Requires patches [1](#patch-tests), [21](#pipewire-reconnect), [45](#pipewire-device-local) and [47](#hdr-offer-from-host).

49. <a name="nested-scanout-feedback"></a>[**Scanout format feedback**](https://github.com/KogasaPls/gamescope/blob/2754804e269da4515d9dd2d01e739d882b69ad50/src/dmabuf_feedback_helpers.hpp). The client supplying the visible buffer receives the host's per-surface scanout formats so it can allocate images eligible for direct scanout. Requires patches [1](#patch-tests), [4](#confine-region) and [47](#hdr-offer-from-host).

50. <a name="nested-feedback-content-plane"></a>[**Content-plane feedback**](https://github.com/KogasaPls/gamescope/commit/eab7ad7a4f202f950b21e63496e97a15b6e15612). Wayland presentation feedback tells Gamescope when the host displayed a frame or if it discarded the frame. Gamescope requests feedback on the surface carrying the game image so upscaled and letterboxed games receive timestamps and adaptive-sync reports even when the main surface carries only a black backdrop. Requires patch [42](#host-xtest-mouse).

51. <a name="confine-forced-grab"></a>[**Visible cursor confinement**](https://github.com/KogasaPls/gamescope/commit/fb45bf621cf982a515e272cc99dbad91f741f6e8). On Wayland, `--force-grab-cursor` confines a visible cursor to the nested window and locks it only for relative input, leaving the host free to draw the visible cursor on its own hardware plane. Requires patch [42](#host-xtest-mouse).

52. <a name="nested-producer-targets"></a>[**Scheduled presentation on nested Wayland**](https://github.com/KogasaPls/gamescope/blob/5c8f2083ecf9b6c21b8e818c3e59c9e145666e39/src/Utils/PresentTiming.h#L57). When a producer supplies a presentation target, Gamescope uses the host's refresh feedback to hold the image until the appropriate refresh. A deferred FIFO image keeps its place only while the window still has a latch available for that refresh. Requires patches [28](#adaptive-sync-fifo-cap), [29](#adaptive-sync-presentation-feedback) and [50](#nested-feedback-content-plane).

53. <a name="nested-host-syncobj"></a>[**Explicit host synchronization**](https://github.com/KogasaPls/gamescope/commit/8b7b28dd235d3d5b67a25c225f8fdf07251c7951). On hosts supporting DRM synchronization objects, Gamescope passes an acquire point that tells the host when each frame is ready to read and waits for the host's release point before reusing the buffer. Requires patches [36](#keep-toplevel-mapped), [43](#adaptive-sync-launch-tag), [49](#nested-scanout-feedback) and [50](#nested-feedback-content-plane).

54. <a name="nested-host-frame-log"></a>[**Guest and host frame logging**](https://github.com/KogasaPls/gamescope/commit/44bea2a8d12287e1d56b7bdb9123dd55beec1036). Gamescope records host submissions and presentation results in one CSV file and can record incoming guest frames in another. Matching frame IDs connect a guest buffer commit to the host presentation for timing analysis. Requires patches [52](#nested-producer-targets) and [53](#nested-host-syncobj).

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

## Source

To use a single change, look for its standalone topic branch under `topic/` in the [fork's branch list](https://github.com/KogasaPls/gamescope/branches). It includes the change's prerequisites from this repository and may start from an earlier upstream revision.

- [Full patch series](https://github.com/KogasaPls/gamescope/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/gamescope/tree/44bea2a8d12287e1d56b7bdb9123dd55beec1036)
- [Upstream base](https://github.com/ValveSoftware/gamescope/commit/b1cc416f924d26bd65b773b4bc44e93bbf89ed83)

<a name="patches-in-this-fork"></a>
# Gamescope

Gamescope is Valve's game compositor. In nested Wayland mode, a game presents frames to Gamescope, and Gamescope presents them in a window managed by the host desktop.

<a name="index"></a>
<a name="bug-fixes"></a>
<a name="patch-topics"></a>
<a name="source-patch-prerequisites"></a>
<a name="patch-application-order"></a>

To apply the full stack, follow the patch numbers across sections.

<a name="frame-presentation"></a>
<a name="frame-delivery-and-adaptive-sync"></a>
<a name="nested-wayland-backend"></a>
## Frame timing

Gamescope paces queued frames against each output’s refresh. On a nested Wayland output it uses timing feedback from the host compositor and schedules frames for presentation times requested by a game or frame generator. Gamescope sends presentation estimates to the game and hints about tearing and refresh policy to the host.

<a name="variable-refresh"></a>
### Frame pacing and scheduling

<a name="adaptive-sync-fifo-cap"></a>**29.** [**FIFO frame pacing**](https://github.com/KogasaPls/gamescope/blob/1d0b2e8e1bffdb06a037e33403d7ec0e249152c5/src/vrr_fifo_latch.hpp) · *Fix*\
While variable refresh is active, Gamescope takes at most one queued FIFO frame per window in each refresh cycle. Requires patch [1](#patch-tests).

<a name="source-frame-present-timing"></a>**35.** [**Presentation timing for generated frames**](https://github.com/KogasaPls/gamescope/blob/cbb18458a756b09f76c56ee42f80f813a3fa8e42/layer/gamescope_frame_generation.h) · *Feature*\
A frame generator that implements the private handshake in the linked header can supply a target for each interpolated frame, measured from the last application frame. No published implementation is known. The layer also forwards lsfg-vk’s present-info and present-query structures unchanged to the Vulkan layers below it.

<a name="nested-producer-targets"></a>**55.** [**Scheduled presentation on nested Wayland**](https://github.com/KogasaPls/gamescope/blob/f5dc0afe111fbef9f5b72456eca80a7cbf2d0bee/src/Utils/PresentTiming.h#L57) · *Fix*\
Gamescope holds an image until the producer's presentation target even when the host refresh interval is unknown. Nearest-refresh mode uses a known interval to allow a slightly earlier release. A deferred FIFO image keeps its place only while the window still has a latch available for that refresh. Requires patches [29](#adaptive-sync-fifo-cap), [30](#adaptive-sync-presentation-feedback), [45](#host-selection-sync) and [53](#nested-feedback-content-plane).

<a name="nested-vrr-backpressure"></a>**58.** [**Adaptive-sync submission limit**](https://github.com/KogasaPls/gamescope/commit/4a79c839ee79dde01f496c448db18f15f1796234) · *Fix*\
With adaptive sync, Gamescope holds a visible output while the host has not yet presented its latest frame, so a FIFO game image is not replaced during a short host stall. Mailbox games can still replace a ready image. An output the host is not showing, or one the host stops sampling for 100 ms, continues to submit so hidden windows keep making progress. Requires patch [57](#nested-host-frame-log).

<a name="nested-connector-timing"></a>**59.** [**Per-output pacing**](https://github.com/KogasaPls/gamescope/commit/6f59dfb8a0738e2affe32bb9e87633e32268a69e) · *Fix*\
The compositor loop uses the new timing code on every backend, including DRM. Each nested Wayland output tracks its own refresh phase, repaint deadline, and presentation feedback, so fixed-refresh and adaptive-sync outputs can run at different rates. Windows, menus, and child surfaces follow the output that paints them. PipeWire capture follows the output that owns the captured content. Requires patches [49](#pipewire-async-capture), [51](#capture-tonemap) and [58](#nested-vrr-backpressure).

### Presentation feedback

<a name="presentation-feedback-cancel"></a>**5.** [**Feedback cancellation**](https://github.com/KogasaPls/gamescope/commit/14f3c4aa9126e40ca88fb0ffd505a1161b1e7985) · *Fix*\
Destroying a plane cancels its outstanding Wayland presentation-feedback requests so late callbacks cannot access freed memory.

<a name="adaptive-sync-presentation-feedback"></a>**30.** [**Guest presentation timestamps under VRR**](https://github.com/KogasaPls/gamescope/blob/3d7ecbc4c1d2905e128e7953dd92ddde9906e440/src/steamcompmgr.cpp#L8558) · *Fix*\
When a frame becomes ready between timer ticks under variable refresh, Gamescope gives the guest a current presentation estimate and reports a refresh interval of zero.

<a name="nested-feedback-content-plane"></a>**53.** [**Content-plane feedback**](https://github.com/KogasaPls/gamescope/commit/3c4fec169361ed344c5b8ffe4dd913db6fd04b54) · *Fix*\
Wayland presentation feedback tells Gamescope when the host displayed a frame or if it discarded the frame. Gamescope requests feedback on the surface carrying the game image so upscaled and letterboxed games receive timestamps and adaptive-sync reports even when the main surface carries only a black backdrop. Requires patch [44](#pointer-focus-churn).

<a name="nested-host-frame-log"></a>**57.** [**Guest and host frame logging**](https://github.com/KogasaPls/gamescope/commit/6fc6a7d67540877113a02a3f34bcd1e6a83b24ae) · *Feature*\
Gamescope records host submissions and presentation results in one CSV file and can record incoming guest frames in another. Matching frame IDs connect a guest buffer commit to the host presentation for timing analysis. Requires patches [55](#nested-producer-targets) and [56](#nested-host-syncobj).

<a name="nested-child-presentation"></a>**60.** [**Child surface presentation feedback**](https://github.com/KogasaPls/gamescope/commit/d8f0becfe0520ae9c14ed3c4e19f73b19acb20f8) · *Fix*\
Gamescope repaints the root window when a child surface maps or unmaps. On every backend it reports a presentation after a Gamescope output submits a frame containing visible pixels from the child’s commit. As upstream does for guest surfaces, Gamescope supplies its predicted presentation time. The host does not confirm each child frame. DRM submits a fresh frame when child feedback is pending. Feedback stays tied to the supplying commit even when synchronized commits reuse a buffer. Requires patch [59](#nested-connector-timing).

<a name="host-presentation-hints"></a>
### Hints for the host compositor

<a name="adaptive-sync-launch-tag"></a>**34.** [**Per-launch adaptive sync**](https://github.com/KogasaPls/gamescope/blob/eb6b4876fa48b5bd3ab39c0ac71cbce766df7458/src/Backends/WaylandBackend.cpp#L1881) · *Feature*\
Gamescope reads the `adaptive_sync` console variable when it creates each outer Wayland window. When enabled, for example by `--adaptive-sync`, Gamescope sends the `adaptive-sync` tag at that window’s first configure. A host with toplevel tagging can use it in a [per-window VRR rule](../features/adaptive-sync.md). The patch raises the `wayland-protocols` build requirement to 1.43.

<a name="tearing-hints"></a>**42.** [**Fullscreen tearing hints**](https://github.com/KogasaPls/gamescope/commit/46ffff1d4e40fb313a103d4de5319a20a1f0904f) · *Feature*\
For fullscreen frames, Gamescope forwards the client's tearing preference through `wp_tearing_control_v1`, allowing `--immediate-flips` to take effect on supporting Wayland hosts. Requires patches [15](#image-description-leak), [34](#adaptive-sync-launch-tag), [35](#source-frame-present-timing), [36](#color-manager-gate) and [38](#track-app-size).

<a name="content-type"></a>**43.** [**Game content type**](https://github.com/KogasaPls/gamescope/commit/8ca25f8b635f47e6840f0d26e6fafa499b61eac7) · *Feature*\
Gamescope marks its outer window as game content through `wp_content_type_v1` so the host desktop can use that hint when choosing scheduling or refresh policy. Requires patch [42](#tearing-hints).

## Rendering and scanout

### Buffer synchronization and reuse

<a name="child-framebuffer-lock"></a>**31.** [**Framebuffer references during a surface-tree repaint**](https://github.com/KogasaPls/gamescope/blob/235e3156d37828d57ba7707590c2bf998d794012/src/backend.cpp#L84) · *Fix*\
Gamescope reuses the Wayland lock when a repaint takes or releases a client framebuffer reference. Other threads acquire the lock before touching the buffer, so repainting a child surface can proceed without locking the same mutex twice.

<a name="output-ring-gate"></a>**39.** [**Output buffer backpressure**](https://github.com/KogasaPls/gamescope/blob/fc8471db2a4905ca2d0e8f3d4a1a6ef4c130016d/src/output_ring.hpp) · *Fix*\
If the host still holds every composited output buffer, Gamescope skips rendering a new composited frame so it does not overwrite an image the host is still displaying. Requires patches [1](#patch-tests), [14](#subsurface-scale), [37](#content-driven-hdr) and [38](#track-app-size).

<a name="nested-host-syncobj"></a>**56.** [**Explicit host synchronization**](https://github.com/KogasaPls/gamescope/commit/b63610ccdb392e9cc3ab98dea68781898ce49e2b) · *Feature*\
On hosts supporting DRM synchronization objects, Gamescope passes an acquire point that tells the host when each frame is ready to read and waits for the host's release point before reusing the buffer. Requires patches [34](#adaptive-sync-launch-tag), [40](#keep-toplevel-mapped), [46](#host-xtest-mouse), [52](#nested-scanout-feedback) and [53](#nested-feedback-content-plane).

### Direct scanout and compositing

The GPU can render into some memory layouts that the display hardware cannot read directly. A buffer allocated in one of those layouts can prevent direct scanout. These patches tell games which layouts the host can scan out and check each layout’s size limit when Gamescope allocates its own scanout buffers.

<a name="null-fb-present"></a>**13.** [**Framebuffer fallback**](https://github.com/KogasaPls/gamescope/commit/bc4fa162a5f2d2daf0150fbf0bb3c21f29411c80) · *Fix*\
Gamescope composites layers that lack a backend framebuffer and handles their textures safely when they reach the presentation path.

<a name="modifier-max-extent"></a>**19.** [**Format modifier size checks**](https://github.com/KogasaPls/gamescope/blob/4ec640cbcfe9ba3ef6ac47996749b7543f6791b0/src/rendervulkan.cpp#L2311) · *Fix*\
Before allocating a scanout buffer, Gamescope checks the Vulkan image size limit for each DRM format modifier and skips modifiers too small for the requested dimensions. Adapted from [njdom24's PR #2049](https://github.com/ValveSoftware/gamescope/pull/2049).

<a name="nested-scanout-feedback"></a>**52.** [**Scanout format feedback**](https://github.com/KogasaPls/gamescope/blob/4b79395fa1397a676621fe558507e3c387e5a566/src/dmabuf_feedback_helpers.hpp) · *Fix*\
The client surface supplying a visible buffer, including a subsurface such as the Vulkan surface of Wine's Wayland driver, receives the host's per-surface scanout formats so it can allocate images eligible for direct scanout. A surface keeps the formats when Gamescope moves it to another host plane. Requires patches [1](#patch-tests), [4](#confine-region), [44](#pointer-focus-churn) and [50](#hdr-offer-from-host).

### Vulkan compatibility

<a name="rendervulkan-private-booleans"></a>**2.** [**Mesa image import**](https://github.com/KogasaPls/gamescope/commit/235c7e31d5763c898e5ccb71b1ecc467b4330a28) · *Fix*\
Gamescope matches Mesa's private window-system integration (WSI) structure layout so the driver reads initialized synchronization and scanout flags when importing images. Adapted from [HansKristian-Work's PR #2247](https://github.com/ValveSoftware/gamescope/pull/2247) (also updates the image-create structure).

<a name="wsi-flagged-queues"></a>**28.** [**Vulkan queue dispatch**](https://github.com/KogasaPls/gamescope/commit/1350147eeb62efce7d854878d2a6565c75ee7442) · *Fix*\
The Vulkan WSI layer registers and tears down queues created with flags so clients keep a valid dispatch table on their first presentation. Backported from [briansperling's vkroots PR #17](https://github.com/Joshua-Ashton/vkroots/pull/17).

### Output state

<a name="atomic-output-globals"></a>**12.** [**Atomic output state**](https://github.com/KogasaPls/gamescope/commit/48e0da09f604f4fbf396e749282036406eff34ec) · *Fix*\
The input, capture, and display-timing threads read output dimensions, refresh rate, and HDR state atomically as those values change. Requires patch [1](#patch-tests).

<a name="color-and-output"></a>
<a name="color-and-capture"></a>
## Display color and HDR

Enabling HDR in this fork adds HDR10 support for games even if an HDR-capable Wayland compositor reports SDR for the Gamescope window at startup. On HDR outputs, Gamescope switches between SDR and HDR to match the content. When compositing for an SDR output, Gamescope tone-maps HDR content.

<a name="image-description-leak"></a>**15.** [**Image description cleanup**](https://github.com/KogasaPls/gamescope/commit/53f7566616166b8af0d8d7671157a2dd00caac54) · *Fix*\
Destroying a Wayland plane releases its current color image description.

<a name="image-description-ready"></a>**16.** [**Image description readiness**](https://github.com/KogasaPls/gamescope/commit/c10c2f7d53c97c35841b345cb0efcf34da43f1f0) · *Fix*\
Gamescope waits for the host to accept a Wayland color description before using it and continues presenting if the host rejects it.

<a name="color-manager-gate"></a>**36.** [**Host color capabilities**](https://github.com/KogasaPls/gamescope/commit/c8f2c036c40a8099ac9533a86f64fa43fb2dcee9) · *Fix*\
Gamescope checks the host's advertised color-management features individually so nested HDR works on desktops implementing only the subset Gamescope needs. Requires patches [1](#patch-tests), [10](#icon-validation), [16](#image-description-ready) and [21](#cursor-surface-scale).

<a name="content-driven-hdr"></a>**37.** [**Content-driven HDR**](https://github.com/KogasaPls/gamescope/commit/ba832b712268c11e46f2d75729e8055279171d1a) · *Feature*\
The nested Wayland output follows the content’s HDR state. An HDR flag change requests a fresh frame on every backend. SDL recreates its Vulkan swapchain. Wayland, DRM, headless, and OpenVR reuse their output images.

<a name="hdr-offer-from-host"></a>**50.** [**HDR10 for Vulkan and DXVK**](https://github.com/KogasaPls/gamescope/blob/8a2014749fd94f8393d8b769ac903de7a3ff9ac8/src/hdr_client_offer.hpp) · *Fix*\
With `--hdr-enabled`, Gamescope offers HDR10 to Vulkan and DXVK clients when the Wayland host’s color-management protocol accepts HDR10, even if the physical output stays SDR. Requires patches [1](#patch-tests), [7](#format32-long), [36](#color-manager-gate) and [37](#content-driven-hdr).

<a name="recording-and-screenshots"></a>
<a name="capture-and-screenshots"></a>
## Capture

<a name="pipewire-buffers-and-streams"></a>
### PipeWire capture

The maximum frame rate that a recording application negotiates over PipeWire limits how often Gamescope captures frames. You can cap the recording’s resolution and frame rate independently of the game’s display settings. Gamescope can keep presenting while the GPU copies a frame or the PipeWire worker tries to reconnect a lost stream.

<a name="pipewire-capture-pacing"></a>**17.** [**PipeWire capture pacing**](https://github.com/KogasaPls/gamescope/blob/a51fe325a1e62c87d81a72ca330b630ed61ab9f0/src/pipewire_capture_pacing.hpp) · *Fix*\
PipeWire capture runs no faster than the maximum frame rate that the recording client negotiates, independently of the display refresh rate. A client that negotiates no maximum is captured at up to the display refresh rate. Requires patch [1](#patch-tests).

<a name="pipewire-reconnect"></a>**22.** [**Stream reconnection**](https://github.com/KogasaPls/gamescope/commit/3d2afefc14fc9078f2ca3aaf0d42eefdce94e0f1) · *Fix*\
When a PipeWire stream fails or is removed, Gamescope recreates it under the original node name so consumers looking it up by name can reconnect. Adapted from [unsound-mint's PR #2522](https://github.com/ValveSoftware/gamescope/pull/2522). Requires patch [17](#pipewire-capture-pacing).

<a name="pipewire-failed-buffers"></a>**23.** [**Capture buffer validation**](https://github.com/KogasaPls/gamescope/commit/e107b05172d653c955ec4cc12ac738b27c5c4222) · *Fix*\
If an individual capture buffer fails to initialize, Gamescope withholds it so the stream can continue using the remaining buffers. Adapted from [Danielslay86's PR #2460](https://github.com/ValveSoftware/gamescope/pull/2460). Requires patch [22](#pipewire-reconnect).

<a name="pipewire-shutdown"></a>**24.** [**Stream shutdown**](https://github.com/KogasaPls/gamescope/commit/bd3fb939b1e9e24cf6c45b9ce4d388dedcabaf71) · *Fix*\
Gamescope stops the PipeWire thread before tearing down the backend so a late format renegotiation cannot touch a destroyed backend. Requires patch [22](#pipewire-reconnect).

<a name="capture-acquire-wait"></a>**32.** [**Wait for child buffers before capture**](https://github.com/KogasaPls/gamescope/blob/55ae663dc83d1bf0520ee447344f0ed43a97c5e1/src/rendervulkan.cpp) · *Fix*\
PipeWire recordings and base-plane screenshots wait for the GPU work on each sampled subsurface or popup buffer to finish before reading its pixels.

<a name="pipewire-child-commits"></a>**33.** [**Capture child updates under a static window**](https://github.com/KogasaPls/gamescope/blob/8d14b0a57207e478fc1968c2b797f232eea55d11/src/steamcompmgr.cpp) · *Fix*\
A commit, map or unmap of a subsurface or popup in the focused window triggers a fresh PipeWire frame, even while the parent’s buffer stays the same. Requires patches [22](#pipewire-reconnect) and [32](#capture-acquire-wait).

<a name="pipewire-capture-limits"></a>**47.** [**Capture size and rate limits**](https://github.com/KogasaPls/gamescope/commit/852444df7ecfeb139c4564c3a8b810fc2ff0aad8) · *Feature*\
The `--pipewire-capture-size` and `--pipewire-capture-fps` options cap recording dimensions and cadence independently of the game’s display. A recorder can negotiate a frame rate above the cap and still connect. Gamescope produces at most the capped rate, or the negotiated maximum if it is lower. Requires patches [17](#pipewire-capture-pacing), [23](#pipewire-failed-buffers), [24](#pipewire-shutdown) and [38](#track-app-size).

<a name="pipewire-device-local"></a>**48.** [**Device-local capture buffers**](https://github.com/KogasaPls/gamescope/blob/e92a8a516e8bf7d8cc29678cfb6e21e4c9bb1e7a/src/pipewire_device_local.hpp) · *Feature*\
Direct PipeWire DMA-BUF capture can use GPU-local textures and fall back to host-visible memory if allocation fails. Upstream Gamescope accepts console variables in the environment as `gamescope_<convar>=<value>` and evaluates the value as Lua. Use `true` or `false` for boolean variables. Bare `yes` and `on` do not enable them. The `pipewire_device_local` variable also accepts numeric `1` and `0`. Requires patches [23](#pipewire-failed-buffers) and [47](#pipewire-capture-limits).

<a name="pipewire-async-capture"></a>**49.** [**Asynchronous capture**](https://github.com/KogasaPls/gamescope/commit/0a145daae6ed7c2d339c9593562127407512d5d6) · *Feature*\
The PipeWire worker publishes completed capture frames asynchronously so Gamescope can keep processing display events while the GPU finishes the copy. Requires patch [47](#pipewire-capture-limits).

### Capture tone mapping

<a name="capture-tonemap"></a>**51.** [**HDR capture tone mapping**](https://github.com/KogasaPls/gamescope/commit/346e742f72143ff44b384a314ac1d849f6adb16a) · *Feature*\
Console variables set the SDR white level in PipeWire recordings and screenshots of HDR content. An optional BT.2390 roll-off preserves bright detail that would otherwise clip. Requires patches [1](#patch-tests), [9](#fast-math-scope), [22](#pipewire-reconnect), [48](#pipewire-device-local) and [50](#hdr-offer-from-host).

<a name="desktop-integration"></a>
## Windows and processes

<a name="window-management"></a>
<a name="compatibility-with-specific-software"></a>
### The outer window

<a name="fullscreen-null-connector"></a>**8.** [**Fullscreen shortcut guard**](https://github.com/KogasaPls/gamescope/commit/482c198e8f90d5e371adff3379e5350eef2edda9) · *Fix*\
After an output connector is destroyed, Gamescope ignores fullscreen shortcuts for it instead of crashing on the input thread.

<a name="track-app-size"></a>**38.** [**Window size tracking**](https://github.com/KogasaPls/gamescope/commit/046487d659282a3dd6d6f283df4d4f6629088dc4) · *Feature*\
With `--track-app-size`, the floating outer window resizes to match the focused client window (implying `--max-scale 1`). Requires patches [1](#patch-tests), [13](#null-fb-present), [24](#pipewire-shutdown) and [33](#pipewire-child-commits).

<a name="keep-toplevel-mapped"></a>**40.** [**Launcher handoff**](https://github.com/KogasaPls/gamescope/commit/fc98ccbc74fe083993732a9294449b88fc709302) · *Fix*\
In every nested Wayland session, Gamescope keeps its outer window mapped with a black frame while no client has focus. This preserves its tile between a launcher closing and the game opening. After the last client closes, the black window stays until another client takes focus or Gamescope exits. The window-size tracking patch is a build prerequisite. The behavior also applies with `--track-app-size` off. Requires patch [38](#track-app-size).

<a name="client-windows"></a>
### X11 windows and properties

<a name="format32-long"></a>**7.** [**X11 property encoding**](https://github.com/KogasaPls/gamescope/commit/686cee7222c7012d6603c983f149688e8753ffd2) · *Fix*\
Format-32 X11 properties are passed to Xlib as arrays of `long`, fixing element spacing and out-of-bounds scalar reads on 64-bit Linux (LP64).

<a name="icon-validation"></a>**10.** [**X11 icon validation**](https://github.com/KogasaPls/gamescope/commit/bac60e4dd53b1f3781c7ef5863898c85f1e72347) · *Fix*\
Gamescope validates X11 window-icon records before reading them and chooses the largest valid icon within the size limit. Requires patch [1](#patch-tests).

<a name="net-wm-state-validation"></a>**11.** [**X11 window-state validation**](https://github.com/KogasaPls/gamescope/blob/88d03e1f07cd76bece556bc741437e0cf7597bce/src/atom_property.hpp) · *Fix*\
Gamescope accepts an X11 window’s `_NET_WM_STATE` property only when its type is ATOM and its format is 32. It discards a malformed property before reading or writing back window state. Requires patch [1](#patch-tests).

<a name="ewmh-maximize-desktop"></a>**20.** [**X11 maximization**](https://github.com/KogasaPls/gamescope/commit/23d423c29c7a22a04820462086896f159ab86ca1) · *Fix*\
Maximized X11 desktop windows fill the output even when they supply size hints and have no Gamescope app ID. Adapted from [eerii's PR #2533](https://github.com/ValveSoftware/gamescope/pull/2533) (desktop-window changes only).

### Wayland subsurface placement

<a name="subsurface-scale"></a>**14.** [**Fractional-scale positioning**](https://github.com/KogasaPls/gamescope/commit/7860bd652789a611115ca21b5e75403989cba1a6) · *Fix*\
Fractional-scale coordinate conversion preserves negative subsurface positions so layers extending above or left of the output stay in place. Requires patch [1](#patch-tests).

### Process lifetime

<a name="proc-stat-parse"></a>**25.** [**Child process tracking**](https://github.com/KogasaPls/gamescope/commit/4ddd5644fc94c9ca82b1fcc041d2f0ee914132fa) · *Fix*\
Process tracking handles executable names containing spaces or parentheses and distinguishes zombie processes from multithreaded processes still running. Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files) (process-tracking changes only). Requires patch [1](#patch-tests).

<a name="ordered-shutdown"></a>**26.** [**Ordered shutdown**](https://github.com/KogasaPls/gamescope/commit/4413590d4dbc1a2fe85620c6eb152fad71d16fc4) · *Fix*\
On shutdown, Gamescope sends SIGTERM to its direct children while Xwayland is still running. It sends SIGKILL to surviving descendants after 10 seconds by default, or on a second termination signal. Set `shutdown_grace_period_ms 0` to disable this escalation. Upstream tears down the display, sends SIGTERM to its descendants, and waits indefinitely. Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files). Requires patches [1](#patch-tests) and [25](#proc-stat-parse).

<a name="wayland-error-shutdown"></a>**27.** [**Host disconnect handling**](https://github.com/KogasaPls/gamescope/commit/0883453c1c64e454e950f43b4cf401dc5bebe396) · *Fix*\
If the host Wayland connection drops, Gamescope starts an orderly shutdown and releases host-held buffers so clients can keep presenting during the grace period. Adapted from [adamsjo95's PR #2393](https://github.com/ValveSoftware/gamescope/pull/2393). Requires patch [26](#ordered-shutdown).

<a name="exit-when-empty"></a>**41.** [**Empty-window timeout**](https://github.com/KogasaPls/gamescope/commit/0963119686611712d2c7aaee0da56c8d6316c0a6) · *Feature*\
With `--exit-when-empty`, Gamescope starts a grace period once the last displayable window closes and exits if none returns, even when a launcher leaves helper processes running. Requires patches [1](#patch-tests), [26](#ordered-shutdown), [38](#track-app-size) and [40](#keep-toplevel-mapped).

<a name="keyboard-pointer-and-clipboard"></a>
## Input and clipboard

### Keyboard and pointer events

<a name="held-button-focus"></a>**3.** [**Pointer focus during drags**](https://github.com/KogasaPls/gamescope/commit/4aaef67c2dc34559267a1d12b3391547c510bf1e) · *Fix*\
The surface that receives a button press keeps pointer focus until the last held button is released, so drags and popups receive their matching release event.

<a name="modifier-forwarding"></a>**6.** [**Keyboard modifier translation**](https://github.com/KogasaPls/gamescope/commit/2a4951fea9f4d38b71f79937161ef327d7a5c37b) · *Fix*\
Gamescope matches keyboard modifiers and layouts by name when the host and nested keymaps assign them different numeric indexes. Adapted from [bjornmp's PR #2273](https://github.com/ValveSoftware/gamescope/pull/2273) (includes downstream fixes). Requires patch [1](#patch-tests).

<a name="wayland-client-buffer"></a>**18.** [**Wayland event buffering**](https://github.com/KogasaPls/gamescope/blob/1d1733f1afcbaa3f0f712931d2ea3b07beaaa0ce/src/wlserver.cpp#L2045) · *Fix*\
The Wayland event buffer can grow during input bursts so a temporarily busy Xwayland client stays connected (requires Wayland 1.23). Related work on event buffering landed in [Sway #8532](https://github.com/swaywm/sway/pull/8532) and [labwc #3400](https://github.com/labwc/labwc/pull/3400/files).

<a name="pointer-focus-churn"></a>**44.** [**Input focus recovery**](https://github.com/KogasaPls/gamescope/commit/6a175d620e5826a674143999b8691a28a8ed95f5) · *Fix*\
Gamescope keeps relative pointer motion flowing across host lock changes and releases any held buttons or keys when input focus leaves. Requires patches [3](#held-button-focus), [5](#presentation-feedback-cancel), [27](#wayland-error-shutdown), [39](#output-ring-gate) and [43](#content-type).

<a name="cursor-scaling-and-confinement"></a>
### Cursor scaling

<a name="cursor-surface-scale"></a>**21.** [**Fractional cursor scaling**](https://github.com/KogasaPls/gamescope/commit/9399e7fc51099e1cac1aa65f6f6cfadd82d2ba4c) · *Fix*\
At fractional scales, Gamescope scales the host cursor and hotspot together, reuses the cursor surface, and retains each cursor buffer until the host releases it. Adapted from [connormclaud's PR #2441](https://github.com/ValveSoftware/gamescope/pull/2441). Requires patch [14](#subsurface-scale).

### Pointer confinement

<a name="confine-region"></a>**4.** [**Pointer confinement regions**](https://github.com/KogasaPls/gamescope/commit/5f7b2d705c8cfb09259f9e34847901821ed38ca1) · *Fix*\
Pointer confinement ignores empty regions and clamps the pointer to a valid point when confinement starts or motion begins outside the region. Requires patch [1](#patch-tests).

<a name="host-cursor-forced-grab"></a>**54.** [**Host-drawn cursor under pointer lock**](https://github.com/KogasaPls/gamescope/blob/215f6f9dc42799964883b3838dade4d387f617ac/src/Backends/WaylandBackend.cpp) · *Change*\
With or without `--force-grab-cursor`, Gamescope asks the host to draw and move the cursor for the window holding the pointer lock. This requires a host that applies `wp_pointer_warp_v1` requests from the lock holder, as [patched Sway does](sway.md#pointer-warp-v1). If the host advertises the protocol but only records the requested position as a lock hint, the cursor stays in place under forced grab. This is how [KWin’s handler at its October 7, 2026 revision](https://github.com/KDE/kwin/blob/52626988ae5ba5a072970e8b9c863e49ca07cd55/src/wayland/pointerwarp_v1.cpp) handles a locked pointer. On hosts without the protocol, forced grab keeps upstream’s relative input and Gamescope draws the cursor. Building the patch requires `wayland-protocols` 1.45. Requires patches [1](#patch-tests), [4](#confine-region), [34](#adaptive-sync-launch-tag), [38](#track-app-size) and [46](#host-xtest-mouse).

<a name="host-clipboard-and-automation"></a>
### Clipboard sharing

<a name="host-selection-sync"></a>**45.** [**Clipboard and primary selection**](https://github.com/KogasaPls/gamescope/blob/76f8052fc2346c551402cdd6b5846d07056540fa/src/Backends/WaylandSelection.cpp) · *Feature*\
On a Wayland host with data control, clipboard and primary-selection text cross in either direction while Gamescope has keyboard focus. While it is unfocused, Gamescope withdraws a superseded host import and keeps the latest copy for each selection. A nested client’s own text survives a host clear. When focus returns, Gamescope reads the pending host offer or publishes the pending nested copy. Non-ASCII host text without a UTF-8 MIME type is offered to nested Wayland clients only under legacy text types. Transfers are limited to 4 MiB. Sharing is automatic. Requires patches [1](#patch-tests), [34](#adaptive-sync-launch-tag) and [43](#content-type).

### XTEST input bridge

Steam Input can send a controller’s emulated keystrokes and relative mouse movement to the desktop’s Xwayland server. The optional XTEST bridge forwards those controls to the game when Gamescope’s native Wayland window has keyboard focus.

<a name="host-xtest-mouse"></a>**46.** [**Host XTEST input**](https://github.com/KogasaPls/gamescope/blob/d58b6a88fd415abe316781f0febd7b8f204c7640/src/Backends/HostXTestInput.hpp) · *Feature*\
An experimental bridge for hosts whose Xwayland handles XTEST inside the X server, such as Sway. While Gamescope is focused, it takes over the host's XTEST devices: relative motion and key events from every host XTEST client, including automation and auto-type tools, go to the game instead of the desktop, and every other XTEST request, such as clicks, scrolling, and absolute motion, reaches neither. Enable it at startup with `GAMESCOPE_WAYLAND_XTEST_MOUSE=1` (requires XTEST, RECORD, and XI2). Leave it off where Xwayland sends XTEST input to the compositor through libei, because the game then receives emulated motion twice. After focus returns, a key still held by an XTEST client stays up in the game until the client presses it again. Building the patch requires `xcb-record`, `xcb-xinput`, and `xkbcommon` 1.10.0 or newer, whether or not the bridge is enabled at run time. Requires patches [1](#patch-tests), [6](#modifier-forwarding), [18](#wayland-client-buffer), [44](#pointer-focus-churn) and [45](#host-selection-sync).

## Build and tests

Building the full stack requires `wayland-protocols` 1.45 or newer, `wayland-server` 1.23 or newer, `xkbcommon` 1.10.0 or newer, and the `xcb-record` and `xcb-xinput` libraries. A build of the Vulkan layer, which is on by default, also runs the `patch` program.

<a name="patch-tests"></a>**1.** [**Meson patch tests**](https://github.com/KogasaPls/gamescope/commit/217d5128629056c14802e3d13d7e7e076e157fd9) · *Change*\
Meson builds downstream helper tests as a separate target and runs the linked Gamescope binary with `--version` to catch startup failures.

<a name="fast-math-scope"></a>**9.** [**Fast-math compiler scope**](https://github.com/KogasaPls/gamescope/commit/8ae030945c07f3f965e60f617a9d268e3679464c) · *Fix*\
The build restricts fast-math compiler flags to the color lookup-table code so the rest of the compositor and renderer keep standard IEEE floating-point behavior. Adapted from [sharkautarch's PR #1494](https://github.com/ValveSoftware/gamescope/pull/1494).

## Reference

<a name="new-options"></a>
### Runtime switches

#### Launch options

| Setting | Effect | Patch |
| --- | --- | --- |
| `--adaptive-sync` | Enable adaptive sync where available (upstream). On a Wayland host with toplevel tagging, this option also tags the Gamescope window. | [Per-launch adaptive sync](#adaptive-sync-launch-tag) |
| `--exit-when-empty[=seconds]` | Start shutdown after the last displayable window has been gone for this long (default 30 seconds). With the default shutdown grace period, surviving descendants receive SIGKILL 10 seconds later. | [Empty-window timeout](#exit-when-empty) |
| `--force-grab-cursor` | This upstream option locks the pointer for the session. Gamescope lets the host draw its cursor when the host offers pointer warp and applies requests from the lock holder. | [Host-drawn cursor under pointer lock](#host-cursor-forced-grab) |
| `--pipewire-capture-fps FPS` | Cap capture cadence independently of display refresh. | [Capture size and rate limits](#pipewire-capture-limits) |
| `--pipewire-capture-size WIDTHxHEIGHT` | Bound the capture size while preserving aspect ratio. Both dimensions must be positive even integers. | [Capture size and rate limits](#pipewire-capture-limits) |
| `--track-app-size` | Follow the focused app's window size. | [Window size tracking](#track-app-size) |

#### Environment variables

| Setting | Effect | Patch |
| --- | --- | --- |
| `GAMESCOPE_GUEST_FRAME_LOG` | Write guest buffer receipt times and frame IDs to a new CSV file at the supplied path. | [Guest and host frame logging](#nested-host-frame-log) |
| `GAMESCOPE_HOST_FRAME_LOG` | Write host submission and presentation timing to a new CSV file at the supplied path. | [Guest and host frame logging](#nested-host-frame-log) |
| `GAMESCOPE_WAYLAND_XTEST_MOUSE=1` | Enable the XTEST input bridge at startup. | [Host XTEST input](#host-xtest-mouse) |
| `gamescope_pipewire_device_local=1` | Set the `pipewire_device_local` console variable at startup. Use `1` or `true` to prefer GPU-local memory, `0` or `false` for host-visible memory. | [Device-local capture buffers](#pipewire-device-local) |

#### Console variables

| Setting | Effect | Patch |
| --- | --- | --- |
| `capture_hdr_peak_nits` | Set the source peak for BT.2390 highlight roll-off. Roll-off requires a finite peak above SDR white. | [HDR capture tone mapping](#capture-tonemap) |
| `capture_sdr_white_nits` | Set the luminance mapped to white. The default is 500 nits. | [HDR capture tone mapping](#capture-tonemap) |
| `capture_tonemap_operator` | Choose how BT.2390 rolls off highlights. Use 1 for luma (BT.2020 channel weights, as in the upstream display path), 2 for independent channels, or 3 for the maximum channel (default). Values outside 1–3, including 0, select the maximum channel. | [HDR capture tone mapping](#capture-tonemap) |
| `pipewire_device_local` | Prefer GPU-local memory for DMA-BUF capture starting with the next buffer allocation. | [Device-local capture buffers](#pipewire-device-local) |
| `shutdown_grace_period_ms <ms>` | Set the time before SIGKILL in milliseconds (default 10000). Zero disables the grace period and forced termination. | [Ordered shutdown](#ordered-shutdown) |
| `track_app_size_debug 1` | Log viewport changes. | [Window size tracking](#track-app-size) |
| `wayland_explicit_sync` | Use host DRM synchronization objects when available. Enabled by default. | [Explicit host synchronization](#nested-host-syncobj) |
| `wayland_output_ring_backpressure 0` | Allow reuse when the host holds every output buffer. | [Output buffer backpressure](#output-ring-gate) |

### Retired patches

- <a name="confine-forced-grab"></a><!-- patch-stack:retired -->`confine-forced-grab`: Confined a visible cursor to the window and locked it during relative input. Its replacement keeps the upstream pointer lock and lets a compatible host draw the cursor. See [Host-drawn cursor under pointer lock](#host-cursor-forced-grab).

## Source

Each “Requires” list names direct patch prerequisites. A patch can depend on another patch’s code or need its edits to apply the diff cleanly. A standalone topic includes those patches and their prerequisites, so it can also change unrelated behavior.

To use a single change, look for its standalone topic branch under `topic/` in the [fork's branch list](https://github.com/KogasaPls/gamescope/branches). It includes the change's prerequisites from this repository and may start from an earlier upstream revision.

- [Full patch series](https://github.com/KogasaPls/gamescope/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/gamescope/tree/d8f0becfe0520ae9c14ed3c4e19f73b19acb20f8)
- [Upstream base](https://github.com/ValveSoftware/gamescope/commit/37c1d3f69e9fa7bc801f2b0e188f77a6fc295a5a)

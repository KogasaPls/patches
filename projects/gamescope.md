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

<a name="adaptive-sync-fifo-cap"></a>**29.** [**FIFO frame pacing**](https://github.com/KogasaPls/gamescope/blob/ac8c2a3de6c8ae64382b1afee4faa58409116c27/src/vrr_fifo_latch.hpp) · *Fix*\
While variable refresh is active, Gamescope takes at most one queued FIFO frame per window in each refresh cycle. Requires patch [1](#patch-tests).

<a name="source-frame-present-timing"></a>**35.** [**Presentation timing for generated frames**](https://github.com/KogasaPls/gamescope/blob/f62a357b6fc87c8e071280ca1ab5be043ce7ca51/layer/gamescope_frame_generation.h) · *Feature*\
A frame generator using the private handshake in the linked header can set a target for each interpolated frame relative to the last application frame. Gamescope forwards lsfg-vk’s present-info and present-query structures without changing the caller’s chain. If an unknown structure precedes metadata Gamescope must remove, the layer skips that structure and warns once. It preserves unknown structures after the last removal.

<a name="nested-producer-targets"></a>**55.** [**Scheduled presentation on nested Wayland**](https://github.com/KogasaPls/gamescope/blob/4a8990790b51862b37efe35627c38e5e6328e70d/src/Utils/PresentTiming.h#L57) · *Fix*\
Gamescope holds an image until the producer’s presentation target, even when the host refresh interval is unknown. Nearest-refresh mode allows up to half a known host interval of leeway. A deferred FIFO image keeps its place only while the window still has a latch available for that refresh. Requires patches [29](#adaptive-sync-fifo-cap), [30](#adaptive-sync-presentation-feedback), [45](#host-selection-sync) and [53](#nested-feedback-content-plane).

<a name="nested-vrr-backpressure"></a>**58.** [**Adaptive-sync submission limit**](https://github.com/KogasaPls/gamescope/commit/55268f0687cda44238d6f053df54d26661ad5f5d) · *Fix*\
With adaptive sync, Gamescope holds a visible output while the host has not yet presented its latest frame, so a FIFO game image is not replaced during a short host stall. Mailbox games can still replace a ready image. An output the host is not showing, or one the host stops sampling for 100 ms, continues to submit so hidden windows keep making progress. Requires patch [57](#nested-host-frame-log).

<a name="nested-connector-timing"></a>**59.** [**Per-output pacing**](https://github.com/KogasaPls/gamescope/commit/f98e0419a0dcf59377ed90f1673090d34c17ed11) · *Fix*\
All backends, including DRM, use the same timing logic. Each nested Wayland output tracks its own refresh phase, repaint deadline and presentation feedback. Windows, menus, child surfaces and PipeWire capture follow the output that paints them. Gamescope avoids scheduling a second wake for the output that owns the shared timer or for feedback it can process in the current pass. Under adaptive sync, [`--framerate-limit`](../features/adaptive-sync.md#check-the-frame-limit) honors requests even one FPS below the refresh rate. When a child covers its parent, the visible plane determines the output’s color preference. Requires patches [49](#pipewire-async-capture), [51](#capture-tonemap) and [58](#nested-vrr-backpressure).

<a name="child-frame-callbacks"></a>**64.** [**Frame callbacks for unchanged child surfaces**](https://github.com/KogasaPls/gamescope/commit/12194cf7e99eb84fe8bbf96ff7f9ce91afb07e9e) · *Fix*\
If a mapped, desynchronized leaf subsurface requests only a frame callback, Gamescope keeps the current image. It sends the callback when the output timer fires, the frame limiter allows a frame or a new image is ready. This keeps an idle VRR client from requesting callbacks in a tight loop and avoids extra repaints and PipeWire copies. Synchronized updates, damage, new buffers and presentation feedback still take the normal path. Requires patch [60](#nested-child-presentation).

### Presentation feedback

<a name="presentation-feedback-cancel"></a>**5.** [**Feedback cancellation**](https://github.com/KogasaPls/gamescope/commit/9ee6a1aaa19400e9c8327c2349cc4e8b525f6732) · *Fix*\
Destroying a plane cancels its outstanding Wayland presentation-feedback requests so late callbacks cannot access freed memory.

<a name="adaptive-sync-presentation-feedback"></a>**30.** [**Guest presentation timestamps under VRR**](https://github.com/KogasaPls/gamescope/blob/cf51782df61a16d319b6524ad1734a08078cf510/src/steamcompmgr.cpp#L8870) · *Fix*\
When a frame becomes ready between timer ticks under variable refresh, Gamescope gives the guest a current presentation estimate and reports a refresh interval of zero.

<a name="nested-feedback-content-plane"></a>**53.** [**Content-plane feedback**](https://github.com/KogasaPls/gamescope/commit/8e0b741d7564dd0ebd48d668eeeee6b89e959ea7) · *Fix*\
Wayland presentation feedback tells Gamescope when the host displayed a frame or if it discarded the frame. Gamescope requests feedback on the surface carrying the game image so upscaled and letterboxed games receive timestamps and adaptive-sync reports even when the main surface carries only a black backdrop. Requires patch [44](#pointer-focus-churn).

<a name="nested-host-frame-log"></a>**57.** [**Guest and host frame logging**](https://github.com/KogasaPls/gamescope/commit/59278dce406613df318d0d108c560d4f0ffa3bc0) · *Feature*\
Gamescope can log guest buffer commits and host presentations to separate CSV files. Match only nonzero frame IDs when measuring latency. Gamescope copies a guest ID into the host log only for a visible, single-layer submission with a nonzero base ID, a content buffer other than the black backdrop and a host presentation clock of `CLOCK_MONOTONIC`. An extra child or overlay layer can leave the ID at zero. Requires patches [55](#nested-producer-targets) and [56](#nested-host-syncobj).

<a name="nested-child-presentation"></a>**60.** [**Child surface presentation feedback**](https://github.com/KogasaPls/gamescope/commit/3ef1ac3cb9b8dca7f9fcba5ab12a3ed0c3a4f318) · *Fix*\
Gamescope repaints the root window when a child maps or unmaps. A child commit with a presentation target waits until it is due. Once an output submits visible pixels from that commit, Gamescope reports a predicted presentation time without waiting for host confirmation. A busy output retries, and a hidden SDL window waits until it returns. Feedback follows the commit even when synchronized updates reuse a buffer. A submitted timed window frame keeps its result if another frame replaces it before the next refresh. Requires patch [59](#nested-connector-timing).

<a name="host-presentation-hints"></a>
### Hints for the host compositor

<a name="adaptive-sync-launch-tag"></a>**34.** [**Per-launch adaptive sync**](https://github.com/KogasaPls/gamescope/blob/fa76e14d2f6374579cb16b9489e60b982124d0eb/src/Backends/WaylandBackend.cpp#L1881) · *Feature*\
Gamescope reads the `adaptive_sync` console variable when it creates each outer Wayland window. When enabled, for example by `--adaptive-sync`, Gamescope sends the `adaptive-sync` tag at that window’s first configure. A host with toplevel tagging can use it in a [per-window VRR rule](../features/adaptive-sync.md). The patch raises the `wayland-protocols` build requirement to 1.43.

<a name="tearing-hints"></a>**42.** [**Fullscreen tearing hints**](https://github.com/KogasaPls/gamescope/commit/85c9eb0853cc60f618611138f4c07c609fe96c80) · *Feature*\
For fullscreen frames, Gamescope forwards the client's tearing preference through `wp_tearing_control_v1`, allowing `--immediate-flips` to take effect on supporting Wayland hosts. Requires patches [15](#image-description-leak), [34](#adaptive-sync-launch-tag), [35](#source-frame-present-timing), [36](#color-manager-gate) and [38](#track-app-size).

<a name="content-type"></a>**43.** [**Game content type**](https://github.com/KogasaPls/gamescope/commit/97057753cc117374e0905a99cb9df69afc6c89cb) · *Feature*\
Gamescope marks its outer window as game content through `wp_content_type_v1` so the host desktop can use that hint when choosing scheduling or refresh policy. Requires patch [42](#tearing-hints).

## Rendering and scanout

### Buffer synchronization and reuse

<a name="child-framebuffer-lock"></a>**31.** [**Framebuffer references during a surface-tree repaint**](https://github.com/KogasaPls/gamescope/blob/54065faa4bb4be96e2d1fb94e460c1c8c6898da4/src/backend.cpp#L84) · *Fix*\
Gamescope reuses the Wayland lock when a repaint takes or releases a client framebuffer reference. Other threads acquire the lock before touching the buffer, so repainting a child surface can proceed without locking the same mutex twice.

<a name="output-ring-gate"></a>**39.** [**Output buffer backpressure**](https://github.com/KogasaPls/gamescope/blob/91fefa5c4cd73e0b2af1faaadc7b0dd67fc8381b/src/output_ring.hpp) · *Fix*\
If the host still holds every composited output buffer, Gamescope skips rendering a new composited frame so it does not overwrite an image the host is still displaying. Requires patches [1](#patch-tests), [14](#subsurface-scale), [37](#content-driven-hdr) and [38](#track-app-size).

<a name="nested-host-syncobj"></a>**56.** [**Explicit host synchronization**](https://github.com/KogasaPls/gamescope/commit/04e9d552371df584f1bfc5923e0b6378cb1ef62e) · *Feature*\
On hosts supporting DRM synchronization objects, Gamescope supplies an acquire point for each frame and waits for the host’s release point before reusing the buffer. If sync setup needs a retry, the previous buffer keeps its viewport. The producer’s release point also waits for any asynchronous Vulkan reads of the child buffer. Requires patches [40](#keep-toplevel-mapped), [52](#nested-scanout-feedback), [53](#nested-feedback-content-plane) and [54](#host-cursor-forced-grab).

<a name="nested-composite-sync"></a>**66.** [**GPU readiness for composited frames**](https://github.com/KogasaPls/gamescope/commit/afa06834000b835b7db2faff80a35de0f03b950b) · *Change*\
With explicit synchronization, Gamescope can send a composited frame to the Wayland host while the GPU is still rendering it. The host waits for the frame’s acquire point before reading the image. Gamescope still waits for the draw to finish before releasing the game’s buffers. If explicit synchronization is unavailable, Gamescope waits before attaching the image. Requires patch [63](#nested-plane-updates).

### Direct scanout and compositing

The GPU can render into some memory layouts that the display hardware cannot read directly. A buffer allocated in one of those layouts can prevent direct scanout. Gamescope tells games which layouts the host can scan out and checks each layout’s size limit when allocating its own scanout buffers. It also avoids sending unchanged plane settings to the host.

<a name="null-fb-present"></a>**13.** [**Framebuffer fallback**](https://github.com/KogasaPls/gamescope/commit/0c82111f7dc37e09ce57e0d4c5f968697adb900a) · *Fix*\
Gamescope composites layers that lack a backend framebuffer and handles their textures safely when they reach the presentation path.

<a name="modifier-max-extent"></a>**19.** [**Format modifier size checks**](https://github.com/KogasaPls/gamescope/blob/3594b32386b841458e1df4d7fbf50d7dff73f59e/src/rendervulkan.cpp#L2311) · *Fix*\
Before allocating a scanout buffer, Gamescope checks the Vulkan image size limit for each DRM format modifier and skips modifiers too small for the requested dimensions. Adapted from [njdom24's PR #2049](https://github.com/ValveSoftware/gamescope/pull/2049).

<a name="nested-scanout-feedback"></a>**52.** [**Scanout format feedback**](https://github.com/KogasaPls/gamescope/blob/8c8b60e7b54c3b57047184d669c9a6e6d2e7a71c/src/dmabuf_feedback_helpers.hpp) · *Fix*\
The client surface supplying a visible buffer, including a subsurface such as the Vulkan surface of Wine's Wayland driver, receives the host's per-surface scanout formats so it can allocate images eligible for direct scanout. A surface keeps the formats when Gamescope moves it to another host plane. Requires patches [1](#patch-tests), [4](#confine-region), [44](#pointer-focus-churn) and [50](#hdr-offer-from-host).

<a name="nested-plane-updates"></a>**63.** [**Wayland plane updates**](https://github.com/KogasaPls/gamescope/commit/6789aa61f7cf78f5f2b82ccb43bd037f1705e21e) · *Change*\
Gamescope detaches a hidden plane once and skips further commits to that empty subsurface. A visible plane keeps its viewport, position, opaque region and scale until they change. Each new frame still carries its buffer, damage, synchronization and color information. Requires patch [60](#nested-child-presentation).

### Vulkan compatibility

<a name="rendervulkan-private-booleans"></a>**2.** [**Mesa image import**](https://github.com/KogasaPls/gamescope/commit/a35033002baf69dce9830c620da0518b508f0ef9) · *Fix*\
Gamescope matches Mesa's private window-system integration (WSI) structure layout so the driver reads initialized synchronization and scanout flags when importing images. Adapted from [HansKristian-Work's PR #2247](https://github.com/ValveSoftware/gamescope/pull/2247) (also updates the image-create structure).

<a name="wsi-flagged-queues"></a>**28.** [**Vulkan queue dispatch**](https://github.com/KogasaPls/gamescope/commit/7ca75c4283cf10062a47e95146c4298d6255e3c6) · *Fix*\
The Vulkan WSI layer registers and tears down queues created with flags so clients keep a valid dispatch table on their first presentation. Backported from [briansperling's vkroots PR #17](https://github.com/Joshua-Ashton/vkroots/pull/17).

### Output state

<a name="atomic-output-globals"></a>**12.** [**Atomic output state**](https://github.com/KogasaPls/gamescope/commit/1dc7514a25bfde5d2af8faa4b688f19d18fba4cb) · *Fix*\
The input, capture, and display-timing threads read output dimensions, refresh rate, and HDR state atomically as those values change. Requires patch [1](#patch-tests).

<a name="refresh-image-reuse"></a>**65.** [**Output image reuse across refresh changes**](https://github.com/KogasaPls/gamescope/commit/d4bed4295a01e287e9b194d7ae684dfc289941b5) · *Change*\
When only the refresh rate changes, Gamescope updates the mode and repaints using the same output images. This avoids waiting for the GPU to idle and allocating a new pool. Changes to size, rotation or buffer count still rebuild the pool. Backends that use a swapchain keep their existing behavior. Requires patches [39](#output-ring-gate) and [50](#hdr-offer-from-host).

<a name="color-and-output"></a>
<a name="color-and-capture"></a>
## Display color and HDR

With HDR enabled, Gamescope can offer HDR10 to Xwayland games even if an HDR-capable Wayland host initially reports SDR for the window. Native Wayland Vulkan clients rely on driver support. Gamescope switches between SDR and HDR to match the content on HDR outputs and tone-maps HDR content when compositing for SDR.

<a name="image-description-leak"></a>**15.** [**Image description cleanup**](https://github.com/KogasaPls/gamescope/commit/475c9c96622db1fe067f73a0b58371c80d3b0466) · *Fix*\
Destroying a Wayland plane releases its current color image description.

<a name="image-description-ready"></a>**16.** [**Image description readiness**](https://github.com/KogasaPls/gamescope/commit/9da87543aa05532237db7ef323ae705c5ead77b6) · *Fix*\
Gamescope waits for the host to accept a Wayland color description before using it and continues presenting if the host rejects it.

<a name="color-manager-gate"></a>**36.** [**Host color capabilities**](https://github.com/KogasaPls/gamescope/commit/37fac5019aefa27b2e9d2478af59260d627359ab) · *Fix*\
Gamescope checks the host's advertised color-management features individually so nested HDR works on desktops implementing only the subset Gamescope needs. Requires patches [1](#patch-tests), [10](#icon-validation), [16](#image-description-ready) and [21](#cursor-surface-scale).

<a name="content-driven-hdr"></a>**37.** [**Content-driven HDR**](https://github.com/KogasaPls/gamescope/commit/54ef496c10924a19bd769706fdc47c4aeb0c3bbe) · *Feature*\
The nested Wayland output follows the content’s HDR state. An HDR flag change requests a fresh frame on every backend. SDL recreates its Vulkan swapchain. Wayland, DRM, headless, and OpenVR reuse their output images.

<a name="hdr-offer-from-host"></a>**50.** [**HDR10 for Vulkan and DXVK**](https://github.com/KogasaPls/gamescope/blob/121679aeef730c57c5a73f2e71e06c585e2a6972/src/hdr_client_offer.hpp) · *Fix*\
With `--hdr-enabled`, Gamescope offers HDR10 through its Xwayland Vulkan layer and sets `DXVK_HDR` for the launched application when the Wayland host’s color-management protocol accepts HDR10, even on an SDR output. On native Wayland surfaces, Vulkan clients see the formats the driver offers. Requires patches [1](#patch-tests), [7](#format32-long), [36](#color-manager-gate) and [37](#content-driven-hdr).

<a name="recording-and-screenshots"></a>
<a name="capture-and-screenshots"></a>
## Capture

<a name="pipewire-buffers-and-streams"></a>
### PipeWire capture

The maximum frame rate that a recording application negotiates over PipeWire limits how often Gamescope captures frames. You can cap the recording’s resolution and frame rate independently of the game’s display settings. Gamescope can keep presenting while the GPU copies a frame or the PipeWire worker tries to reconnect a lost stream.

<a name="pipewire-capture-pacing"></a>**17.** [**PipeWire capture pacing**](https://github.com/KogasaPls/gamescope/blob/ad46f06612f0a75f74977c070cb2397962732e2f/src/pipewire_capture_pacing.hpp) · *Fix*\
Gamescope paces PipeWire capture at the lower of the recording client’s negotiated maximum and the display refresh rate. With no negotiated maximum, the display rate still limits capture. Extra wakeups under adaptive sync share the same capture interval. Requires patch [1](#patch-tests).

<a name="pipewire-reconnect"></a>**22.** [**Stream reconnection**](https://github.com/KogasaPls/gamescope/commit/80048f33aca7a0970cd3ae57823d9e739e9abfb0) · *Fix*\
When a PipeWire stream fails or is removed, Gamescope recreates it under the original node name so consumers looking it up by name can reconnect. Adapted from [unsound-mint's PR #2522](https://github.com/ValveSoftware/gamescope/pull/2522). Requires patch [17](#pipewire-capture-pacing).

<a name="pipewire-failed-buffers"></a>**23.** [**Capture buffer validation**](https://github.com/KogasaPls/gamescope/commit/1e2e93871c3b1fe62ab9594bdc940edef698f8b2) · *Fix*\
If an individual capture buffer fails to initialize, Gamescope withholds it so the stream can continue using the remaining buffers. Adapted from [Danielslay86's PR #2460](https://github.com/ValveSoftware/gamescope/pull/2460). Requires patch [22](#pipewire-reconnect).

<a name="pipewire-shutdown"></a>**24.** [**Stream shutdown**](https://github.com/KogasaPls/gamescope/commit/86dfcd6cff335198362b1868c6323cbdc04fb215) · *Fix*\
Gamescope stops the PipeWire thread before tearing down the backend so a late format renegotiation cannot touch a destroyed backend. Requires patch [22](#pipewire-reconnect).

<a name="capture-acquire-wait"></a>**32.** [**Wait for child buffers before capture**](https://github.com/KogasaPls/gamescope/blob/c3209b2b6dc2c123d67b847fad44a9134cc9333a/src/rendervulkan.cpp) · *Fix*\
PipeWire recordings and base-plane screenshots wait for the GPU work on each sampled subsurface or popup buffer to finish. If Gamescope cannot import a required wait, it skips that submission.

<a name="pipewire-child-commits"></a>**33.** [**Capture child updates under a static window**](https://github.com/KogasaPls/gamescope/blob/6642eea4fa9da826863a6d7bae2ce6816a4c0860/src/steamcompmgr.cpp) · *Fix*\
A change to a subsurface or popup in the focused window triggers a fresh PipeWire frame, even while the parent’s buffer stays the same. [Callback-only requests](#child-frame-callbacks) can reuse the current image. Requires patches [22](#pipewire-reconnect) and [32](#capture-acquire-wait).

<a name="pipewire-capture-limits"></a>**47.** [**Capture size and rate limits**](https://github.com/KogasaPls/gamescope/commit/9df384d0fddc06d054e163e9853ffa793d758f04) · *Feature*\
The `--pipewire-capture-size` and `--pipewire-capture-fps` options cap recording dimensions and cadence without changing the game’s display. A smaller capture still shows the full selected region. A recorder can negotiate a rate above the cap and still connect. The lowest of the display rate, the negotiated maximum and the configured cap limits the capture rate. Requires patches [17](#pipewire-capture-pacing), [23](#pipewire-failed-buffers), [24](#pipewire-shutdown) and [38](#track-app-size).

<a name="pipewire-device-local"></a>**48.** [**Device-local capture buffers**](https://github.com/KogasaPls/gamescope/blob/6010bd1198ee0d136dbeeb447363d21c3ad9706e/src/pipewire_device_local.hpp) · *Feature*\
Direct PipeWire DMA-BUF capture can use GPU-local textures and fall back to host-visible memory if allocation fails. Upstream Gamescope accepts console variables in the environment as `gamescope_<convar>=<value>` and evaluates the value as Lua. Use `true` or `false` for boolean variables. Bare `yes` and `on` do not enable them. The `pipewire_device_local` variable also accepts numeric `1` and `0`. Requires patches [23](#pipewire-failed-buffers) and [47](#pipewire-capture-limits).

<a name="pipewire-async-capture"></a>**49.** [**Asynchronous capture**](https://github.com/KogasaPls/gamescope/commit/98e354d1ef8dd799bf236aa89ab232a288048182) · *Feature*\
The PipeWire worker publishes completed frames while Gamescope continues processing display events. When the GPU driver supports timeline notifications, completion wakes the worker directly. Otherwise the worker checks every 2 ms while a copy is pending. Requires patch [47](#pipewire-capture-limits).

### Capture tone mapping

<a name="capture-tonemap"></a>**51.** [**HDR capture tone mapping**](https://github.com/KogasaPls/gamescope/commit/adae51b79339cf44f8be6e3403d2e02ce8474911) · *Feature*\
Console variables set the SDR white level in PipeWire recordings and screenshots of HDR content. An optional BT.2390 roll-off preserves bright detail that would otherwise clip. Requires patches [1](#patch-tests), [9](#fast-math-scope), [22](#pipewire-reconnect), [48](#pipewire-device-local) and [50](#hdr-offer-from-host).

<a name="desktop-integration"></a>
## Windows and processes

<a name="window-management"></a>
<a name="compatibility-with-specific-software"></a>
### The outer window

<a name="fullscreen-null-connector"></a>**8.** [**Fullscreen shortcut guard**](https://github.com/KogasaPls/gamescope/commit/6d2bd28ffd194bba28e5aae3b0828748ab0e664c) · *Fix*\
After an output connector is destroyed, Gamescope ignores fullscreen shortcuts for it instead of crashing on the input thread.

<a name="track-app-size"></a>**38.** [**Window size tracking**](https://github.com/KogasaPls/gamescope/commit/9a6ea7589321bf25d1e2f968922ef329e5e74836) · *Feature*\
With `--track-app-size`, the floating outer window follows the focused client’s size without changing the nested desktop. This implies `--max-scale 1`. The automatic scaler shrinks the client only when it would exceed the output. A smaller recording canvas still shows the entire visible region. Requires patches [1](#patch-tests), [13](#null-fb-present), [24](#pipewire-shutdown) and [33](#pipewire-child-commits).

<a name="keep-toplevel-mapped"></a>**40.** [**Launcher handoff**](https://github.com/KogasaPls/gamescope/commit/a75c289199b8b68479d935d764e3e1fe517c4d8c) · *Fix*\
In every nested Wayland session, Gamescope keeps its outer window mapped with a black frame while no client has focus. This preserves its tile between a launcher closing and the game opening. After the last client closes, the black window stays until another client takes focus or Gamescope exits. The window-size tracking patch is a build prerequisite. The behavior also applies with `--track-app-size` off. Requires patch [38](#track-app-size).

<a name="client-windows"></a>
### X11 windows and properties

<a name="format32-long"></a>**7.** [**X11 property encoding**](https://github.com/KogasaPls/gamescope/commit/a74449db08cef9054900a2cfa2141fc8d20ff968) · *Fix*\
Format-32 X11 properties are passed to Xlib as arrays of `long`, fixing element spacing and out-of-bounds scalar reads on 64-bit Linux (LP64).

<a name="icon-validation"></a>**10.** [**X11 icon validation**](https://github.com/KogasaPls/gamescope/commit/d66473ca33b62906b3d95d2f2eb241f7251fee0b) · *Fix*\
Gamescope validates X11 window-icon records before reading them and chooses the largest valid icon within the size limit. Requires patch [1](#patch-tests).

<a name="net-wm-state-validation"></a>**11.** [**X11 window-state validation**](https://github.com/KogasaPls/gamescope/blob/f897d283c9778a00a41f269827b75370a5b68538/src/atom_property.hpp) · *Fix*\
Gamescope accepts an X11 window’s `_NET_WM_STATE` property only when its type is ATOM and its format is 32. It discards a malformed property before reading or writing back window state. Requires patch [1](#patch-tests).

<a name="ewmh-maximize-desktop"></a>**20.** [**X11 maximization**](https://github.com/KogasaPls/gamescope/commit/cd549cf4a1ee78bc6f613ad8869235b22cef0527) · *Fix*\
Maximized X11 desktop windows fill the output even when they supply size hints and have no Gamescope app ID. Adapted from [eerii's PR #2533](https://github.com/ValveSoftware/gamescope/pull/2533) (desktop-window changes only).

### Wayland subsurface placement

<a name="subsurface-scale"></a>**14.** [**Fractional-scale positioning**](https://github.com/KogasaPls/gamescope/commit/761ebf73794f2cf6d9c2256f7fbe667ee1a65cbc) · *Fix*\
Fractional-scale coordinate conversion preserves negative subsurface positions so layers extending above or left of the output stay in place. Requires patch [1](#patch-tests).

### Process lifetime

<a name="proc-stat-parse"></a>**25.** [**Child process tracking**](https://github.com/KogasaPls/gamescope/commit/1ee4733f1ebda534d56bd91b860ab65105ff1a4c) · *Fix*\
Process tracking handles executable names containing spaces or parentheses and distinguishes zombie processes from multithreaded processes still running. Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files) (process-tracking changes only). Requires patch [1](#patch-tests).

<a name="ordered-shutdown"></a>**26.** [**Ordered shutdown**](https://github.com/KogasaPls/gamescope/commit/a517728dd52e9ea8b78b4e169aee539326ff327c) · *Fix*\
On shutdown, Gamescope sends SIGTERM to its direct children while Xwayland is still running. It sends SIGKILL to surviving descendants after 10 seconds by default, or on a second termination signal. Set `shutdown_grace_period_ms 0` to disable this escalation. Upstream tears down the display, sends SIGTERM to its descendants, and waits indefinitely. Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files). Requires patches [1](#patch-tests) and [25](#proc-stat-parse).

<a name="wayland-error-shutdown"></a>**27.** [**Host disconnect handling**](https://github.com/KogasaPls/gamescope/commit/4eb8bb26496fb152a6dd5310de24a91d4ea60f0c) · *Fix*\
If the host Wayland connection drops, Gamescope starts an orderly shutdown and releases buffers held through implicit synchronization. Explicit attachments can remain held until the host signals release or the backend shuts down. A full output ring can then prevent further presentations during the grace period. Adapted from [adamsjo95's PR #2393](https://github.com/ValveSoftware/gamescope/pull/2393). Requires patch [26](#ordered-shutdown).

<a name="exit-when-empty"></a>**41.** [**Empty-window timeout**](https://github.com/KogasaPls/gamescope/commit/1efc05df89d1ac665bc93809a41c7e48a29500bf) · *Feature*\
With `--exit-when-empty`, Gamescope starts a grace period when the last displayable window closes or unmaps. It exits if none returns, even when a launcher leaves helper processes running. Requires patches [1](#patch-tests), [26](#ordered-shutdown), [38](#track-app-size) and [40](#keep-toplevel-mapped).

<a name="keyboard-pointer-and-clipboard"></a>
## Input and clipboard

### Keyboard and pointer events

<a name="held-button-focus"></a>**3.** [**Pointer focus during drags**](https://github.com/KogasaPls/gamescope/commit/ad0df95202032ddc44bdd5d6efded7183d964693) · *Fix*\
The surface that receives a button press keeps pointer focus until the last held button is released. A new surface’s pointer constraint waits for the handoff, so it cannot move the pointer midway through a drag.

<a name="modifier-forwarding"></a>**6.** [**Keyboard modifier translation**](https://github.com/KogasaPls/gamescope/commit/35488ea1ee985f05453d4603d22f8d932119ba76) · *Fix*\
Gamescope matches keyboard modifiers and layouts by name when the host and nested keymaps assign them different numeric indexes. Adapted from [bjornmp's PR #2273](https://github.com/ValveSoftware/gamescope/pull/2273) (includes downstream fixes). Requires patch [1](#patch-tests).

<a name="wayland-client-buffer"></a>**18.** [**Wayland event buffering**](https://github.com/KogasaPls/gamescope/blob/99706ed734f91bd95ae65f998f33e52e12dc807d/src/wlserver.cpp#L2080) · *Fix*\
The Wayland event buffer can grow during input bursts so a temporarily busy Xwayland client stays connected (requires Wayland 1.23). Related work on event buffering landed in [Sway #8532](https://github.com/swaywm/sway/pull/8532) and [labwc #3400](https://github.com/labwc/labwc/pull/3400/files).

<a name="pointer-focus-churn"></a>**44.** [**Input focus recovery**](https://github.com/KogasaPls/gamescope/commit/abfa1f45a702633001c5e855edbe1f07052b3025) · *Fix*\
Gamescope keeps relative pointer motion flowing across host lock changes and releases any held buttons or keys when input focus leaves. Closing another window restores the focused window’s request for relative motion. Requires patches [3](#held-button-focus), [5](#presentation-feedback-cancel), [27](#wayland-error-shutdown), [39](#output-ring-gate) and [43](#content-type).

<a name="cursor-scaling-and-confinement"></a>
### Cursor scaling

<a name="cursor-surface-scale"></a>**21.** [**Fractional cursor scaling**](https://github.com/KogasaPls/gamescope/commit/38433e0e57d6101b7c2f6fee482ac6874ed05e35) · *Fix*\
At fractional scales, Gamescope scales the host cursor and hotspot together, reuses the cursor surface, and retains each cursor buffer until the host releases it. Adapted from [connormclaud's PR #2441](https://github.com/ValveSoftware/gamescope/pull/2441). Requires patch [14](#subsurface-scale).

### Pointer confinement

<a name="confine-region"></a>**4.** [**Pointer confinement regions**](https://github.com/KogasaPls/gamescope/commit/5c1aa950ecb6a3769b0683264490858d9560e50a) · *Fix*\
Pointer confinement ignores empty regions and clamps the pointer to a valid point when confinement starts or motion begins outside the region. Requires patch [1](#patch-tests).

<a name="host-cursor-forced-grab"></a>**54.** [**Host-drawn cursor under pointer lock**](https://github.com/KogasaPls/gamescope/blob/ebc3fd9a23c11d2eb728af0366645e3e5c29e669/src/Backends/WaylandBackend.cpp) · *Change*\
With or without `--force-grab-cursor`, Gamescope asks the host to draw and move the cursor for the window holding the pointer lock. This requires a host that applies `wp_pointer_warp_v1` requests from the lock holder, as [patched Sway does](sway.md#pointer-warp-v1). If the host advertises the protocol but only records the requested position as a lock hint, the cursor stays in place under forced grab. This is how [KWin’s handler at its October 7, 2026 revision](https://github.com/KDE/kwin/blob/52626988ae5ba5a072970e8b9c863e49ca07cd55/src/wayland/pointerwarp_v1.cpp) handles a locked pointer. On hosts without the protocol, forced grab keeps upstream’s relative input and Gamescope draws the cursor. When you set `cursor_composite` to `2` for manual composition, Gamescope hides the host cursor to avoid drawing it twice. Building the patch requires `wayland-protocols` 1.45. Requires patches [1](#patch-tests), [4](#confine-region), [34](#adaptive-sync-launch-tag), [38](#track-app-size) and [46](#host-xtest-mouse).

<a name="host-pointer-confine"></a>**61.** [**Visible cursor confinement on Wayland**](https://github.com/KogasaPls/gamescope/commit/1374a58dce2625579a29b9af9c93c453ada0ed52) · *Fix*\
When a game confines a visible cursor, Gamescope asks the Wayland host to keep it inside the Gamescope window. The host still moves the cursor with absolute input. The game can release it again in menus. This works without `--force-grab-cursor`. Requires patches [1](#patch-tests), [54](#host-cursor-forced-grab) and [59](#nested-connector-timing).

<a name="xwayland-constraint-client"></a>**62.** [**Pointer confinement with Xwayland overlays**](https://github.com/KogasaPls/gamescope/commit/2f4f9804f5043547409dda288b6f2ee49fa634ed) · *Fix*\
Xwayland can assign a game’s pointer confinement to a full-size overlay. If the focused X11 surface has no constraint of its own, Gamescope can apply a confinement from the same Xwayland instance using the focused window’s bounds. Pointer locks and native Wayland constraints still apply only to the named surface. Requires patches [1](#patch-tests), [3](#held-button-focus) and [4](#confine-region).

<a name="host-clipboard-and-automation"></a>
### Clipboard sharing

<a name="host-selection-sync"></a>**45.** [**Clipboard and primary selection**](https://github.com/KogasaPls/gamescope/blob/a121eccb809e8d93b62c7a8be1e67cf08d15d29e/src/Backends/WaylandSelection.cpp) · *Feature*\
On a Wayland host with data control, clipboard and primary-selection text cross in either direction while Gamescope has keyboard focus. While it is unfocused, Gamescope withdraws a superseded host import and keeps the latest copy for each selection. A nested client’s own text survives a host clear. When focus returns, Gamescope reads the pending host offer or publishes the pending nested copy. Non-ASCII host text without a UTF-8 MIME type is offered to nested Wayland clients only under legacy text types. Transfers are limited to 4 MiB. Sharing is automatic. Requires patches [1](#patch-tests), [34](#adaptive-sync-launch-tag) and [43](#content-type).

### XTEST input bridge

Steam Input can send a controller’s emulated keystrokes and relative mouse movement to the desktop’s Xwayland server. The optional XTEST bridge forwards those controls to the game when Gamescope’s native Wayland window has keyboard focus.

<a name="host-xtest-mouse"></a>**46.** [**Host XTEST input**](https://github.com/KogasaPls/gamescope/blob/bff841f4c569f00e949f1a98c747cd1ad67da49c/src/Backends/HostXTestInput.hpp) · *Feature*\
An experimental bridge for hosts whose Xwayland handles XTEST inside the X server, such as Sway. While Gamescope is focused, it takes over the host's XTEST devices: relative motion and key events from every host XTEST client, including automation and auto-type tools, go to the game instead of the desktop, and every other XTEST request, such as clicks, scrolling, and absolute motion, reaches neither. Enable it at startup with `GAMESCOPE_WAYLAND_XTEST_MOUSE=1` (requires XTEST, RECORD, and XI2). Leave it off where Xwayland sends XTEST input to the compositor through libei, because the game then receives emulated motion twice. After focus returns, a key still held by an XTEST client stays up in the game until the client presses it again. Building the patch requires `xcb-record`, `xcb-xinput`, and `xkbcommon` 1.10.0 or newer, whether or not the bridge is enabled at run time. Requires patches [1](#patch-tests), [6](#modifier-forwarding), [18](#wayland-client-buffer), [44](#pointer-focus-churn) and [45](#host-selection-sync).

## Build and tests

Building the full stack requires `wayland-protocols` 1.45 or newer, `wayland-server` 1.23 or newer, `xkbcommon` 1.10.0 or newer, and the `xcb-record` and `xcb-xinput` libraries. A build of the Vulkan layer, which is on by default, also runs the `patch` program.

<a name="patch-tests"></a>**1.** [**Meson patch tests**](https://github.com/KogasaPls/gamescope/commit/86357d23ee1c4fcb81d4cadaca5a283ffba9ae2f) · *Change*\
Meson builds downstream helper tests as a separate target and runs the linked Gamescope binary with `--version` to catch startup failures.

<a name="fast-math-scope"></a>**9.** [**Fast-math compiler scope**](https://github.com/KogasaPls/gamescope/commit/468ee61b5a9e453ce1d4612e7304a2b92e162928) · *Fix*\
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
- [Cataloged revision](https://github.com/KogasaPls/gamescope/tree/afa06834000b835b7db2faff80a35de0f03b950b)
- [Upstream base](https://github.com/ValveSoftware/gamescope/commit/0a3874ee40adda1e55e153d0b05325dcfbedc9c0)

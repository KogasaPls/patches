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

<a name="adaptive-sync-fifo-cap"></a>**29.** [**FIFO frame pacing**](https://github.com/KogasaPls/gamescope/blob/0aa708d391e250868adbbff31cc1fb41e4842816/src/vrr_fifo_latch.hpp) · *Fix*\
While variable refresh is active, Gamescope takes at most one queued FIFO frame per window in each refresh cycle. Requires patch [1](#patch-tests).

<a name="source-frame-present-timing"></a>**35.** [**Presentation timing for generated frames**](https://github.com/KogasaPls/gamescope/blob/0d273cd57fa2bbd61c913c15239bba2b7f426016/layer/gamescope_frame_generation.h) · *Feature*\
A frame generator using the private handshake in the linked header can set a target for each interpolated frame relative to the last application frame. Gamescope forwards lsfg-vk’s present-info and present-query structures without changing the caller’s chain. If an unknown structure precedes metadata Gamescope must remove, the layer skips that structure and warns once. It preserves unknown structures after the last removal.

<a name="nested-producer-targets"></a>**55.** [**Scheduled presentation on nested Wayland**](https://github.com/KogasaPls/gamescope/blob/68f973ca6926de86aeefffa5c0a81637c0ca33e5/src/Utils/PresentTiming.h#L57) · *Fix*\
Gamescope holds an image until the producer’s presentation target, even when the host refresh interval is unknown. Nearest-refresh mode allows up to half a known host interval of leeway. A deferred FIFO image keeps its place only while the window still has a latch available for that refresh. Requires patches [29](#adaptive-sync-fifo-cap), [30](#adaptive-sync-presentation-feedback), [45](#host-selection-sync) and [53](#nested-feedback-content-plane).

<a name="nested-vrr-backpressure"></a>**58.** [**Adaptive-sync submission limit**](https://github.com/KogasaPls/gamescope/commit/acea2b1808bdcc759ef6c68638fa7d55f0e0aecc) · *Fix*\
With adaptive sync, Gamescope holds a visible output while the host has not yet presented its latest frame, so a FIFO game image is not replaced during a short host stall. Mailbox games can still replace a ready image. An output the host is not showing, or one the host stops sampling for 100 ms, continues to submit so hidden windows keep making progress. Requires patch [57](#nested-host-frame-log).

<a name="nested-connector-timing"></a>**59.** [**Per-output pacing**](https://github.com/KogasaPls/gamescope/commit/b89609e32bec92891892fd3efc68f476921a8a10) · *Fix*\
All backends, including DRM, use the same timing logic. Each nested Wayland output tracks its own refresh phase, repaint deadline and presentation feedback. Windows, menus, child surfaces and PipeWire capture follow the output that paints them. Gamescope avoids scheduling a second wake for the output that owns the shared timer or for feedback it can process in the current pass. Under adaptive sync, [`--framerate-limit`](../features/adaptive-sync.md#check-the-frame-limit) honors requests even one FPS below the refresh rate. When a child covers its parent, the visible plane determines the output’s color preference. Requires patches [49](#pipewire-async-capture), [51](#capture-tonemap) and [58](#nested-vrr-backpressure).

<a name="child-frame-callbacks"></a>**64.** [**Frame callbacks for unchanged child surfaces**](https://github.com/KogasaPls/gamescope/commit/105d37f1509a12f68193b1a3c58d7032837c2ed5) · *Fix*\
If a mapped, desynchronized leaf subsurface requests only a frame callback, Gamescope keeps the current image. It sends the callback when the output timer fires, the frame limiter allows a frame or a new image is ready. This keeps an idle VRR client from requesting callbacks in a tight loop and avoids extra repaints and PipeWire copies. Synchronized updates, damage, new buffers and presentation feedback still take the normal path. Requires patch [60](#nested-child-presentation).

### Presentation feedback

<a name="presentation-feedback-cancel"></a>**5.** [**Feedback cancellation**](https://github.com/KogasaPls/gamescope/commit/f8cfef7e6c3f645ebbb4f8cb3c98957f4f693f23) · *Fix*\
Destroying a plane cancels its outstanding Wayland presentation-feedback requests so late callbacks cannot access freed memory.

<a name="adaptive-sync-presentation-feedback"></a>**30.** [**Guest presentation timestamps under VRR**](https://github.com/KogasaPls/gamescope/blob/044c980aae1164ea7b5a6c51e07a00bd2cedf6c5/src/steamcompmgr.cpp#L8849) · *Fix*\
When a frame becomes ready between timer ticks under variable refresh, Gamescope gives the guest a current presentation estimate and reports a refresh interval of zero.

<a name="nested-feedback-content-plane"></a>**53.** [**Content-plane feedback**](https://github.com/KogasaPls/gamescope/commit/ac34bcf2b32a2ada127a8ac6580cad3e2854a8ea) · *Fix*\
Wayland presentation feedback tells Gamescope when the host displayed a frame or if it discarded the frame. Gamescope requests feedback on the surface carrying the game image so upscaled and letterboxed games receive timestamps and adaptive-sync reports even when the main surface carries only a black backdrop. Requires patch [44](#pointer-focus-churn).

<a name="nested-host-frame-log"></a>**57.** [**Guest and host frame logging**](https://github.com/KogasaPls/gamescope/commit/a74f62f0bf5f51889ba4834281edbb52f47e90f6) · *Feature*\
Gamescope can log guest buffer commits and host presentations to separate CSV files. Match only nonzero frame IDs when measuring latency. Gamescope copies a guest ID into the host log only for a visible, single-layer submission with a nonzero base ID, a content buffer other than the black backdrop and a host presentation clock of `CLOCK_MONOTONIC`. An extra child or overlay layer can leave the ID at zero. Requires patches [55](#nested-producer-targets) and [56](#nested-host-syncobj).

<a name="nested-child-presentation"></a>**60.** [**Child surface presentation feedback**](https://github.com/KogasaPls/gamescope/commit/b1c876a358825c960e3df9667ee26b94d0669a05) · *Fix*\
Gamescope repaints the root window when a child maps or unmaps. A child commit with a presentation target waits until it is due. Once an output submits visible pixels from that commit, Gamescope reports a predicted presentation time without waiting for host confirmation. A busy output retries, and a hidden SDL window waits until it returns. Feedback follows the commit even when synchronized updates reuse a buffer. A submitted timed window frame keeps its result if another frame replaces it before the next refresh. Requires patch [59](#nested-connector-timing).

<a name="host-presentation-hints"></a>
### Hints for the host compositor

<a name="adaptive-sync-launch-tag"></a>**34.** [**Per-launch adaptive sync**](https://github.com/KogasaPls/gamescope/blob/15241e47c4916a93960179eae73390fa014389d6/src/Backends/WaylandBackend.cpp#L1881) · *Feature*\
Gamescope reads the `adaptive_sync` console variable when it creates each outer Wayland window. When enabled, for example by `--adaptive-sync`, Gamescope sends the `adaptive-sync` tag at that window’s first configure. A host with toplevel tagging can use it in a [per-window VRR rule](../features/adaptive-sync.md). The patch raises the `wayland-protocols` build requirement to 1.43.

<a name="tearing-hints"></a>**42.** [**Fullscreen tearing hints**](https://github.com/KogasaPls/gamescope/commit/a880db76654c2aff6a8b182a8ba313e04852b9e2) · *Feature*\
For fullscreen frames, Gamescope forwards the client's tearing preference through `wp_tearing_control_v1`, allowing `--immediate-flips` to take effect on supporting Wayland hosts. Requires patches [15](#image-description-leak), [34](#adaptive-sync-launch-tag), [35](#source-frame-present-timing), [36](#color-manager-gate) and [38](#track-app-size).

<a name="content-type"></a>**43.** [**Game content type**](https://github.com/KogasaPls/gamescope/commit/e4ef5854e435bf4a51ae5bf603c5db8ac0c3b272) · *Feature*\
Gamescope marks its outer window as game content through `wp_content_type_v1` so the host desktop can use that hint when choosing scheduling or refresh policy. Requires patch [42](#tearing-hints).

## Rendering and scanout

### Buffer synchronization and reuse

<a name="child-framebuffer-lock"></a>**31.** [**Framebuffer references during a surface-tree repaint**](https://github.com/KogasaPls/gamescope/blob/31dbae2e5e1a48f0d696084d497b3ff3aba51274/src/backend.cpp#L84) · *Fix*\
Gamescope reuses the Wayland lock when a repaint takes or releases a client framebuffer reference. Other threads acquire the lock before touching the buffer, so repainting a child surface can proceed without locking the same mutex twice.

<a name="output-ring-gate"></a>**39.** [**Output buffer backpressure**](https://github.com/KogasaPls/gamescope/blob/d8024c2da3931d5fd1bcef4af8c9e64dd02e98ae/src/output_ring.hpp) · *Fix*\
If the host still holds every composited output buffer, Gamescope skips rendering a new composited frame so it does not overwrite an image the host is still displaying. Requires patches [1](#patch-tests), [14](#subsurface-scale), [37](#content-driven-hdr) and [38](#track-app-size).

<a name="nested-host-syncobj"></a>**56.** [**Explicit host synchronization**](https://github.com/KogasaPls/gamescope/commit/964444c048644ea72d394c9c4a9cd905b925f744) · *Feature*\
On hosts supporting DRM synchronization objects, Gamescope supplies an acquire point for each frame and waits for the host’s release point before reusing the buffer. If sync setup needs a retry, the previous buffer keeps its viewport. The producer’s release point also waits for any asynchronous Vulkan reads of the child buffer. Requires patches [40](#keep-toplevel-mapped), [52](#nested-scanout-feedback), [53](#nested-feedback-content-plane) and [54](#host-cursor-forced-grab).

<a name="nested-composite-sync"></a>**66.** [**GPU readiness for composited frames**](https://github.com/KogasaPls/gamescope/commit/0c97596c1b2f41eaa7b8ba492ff727949851ac0f) · *Change*\
With explicit synchronization, Gamescope can send a composited frame to the Wayland host while the GPU is still rendering it. The host waits for the frame’s acquire point before reading the image. Gamescope still waits for the draw to finish before releasing the game’s buffers. If explicit synchronization is unavailable, Gamescope waits before attaching the image. Requires patch [63](#nested-plane-updates).

### Direct scanout and compositing

The GPU can render into some memory layouts that the display hardware cannot read directly. A buffer allocated in one of those layouts can prevent direct scanout. Gamescope tells games which layouts the host can scan out and checks each layout’s size limit when allocating its own scanout buffers. It also avoids sending unchanged plane settings to the host.

<a name="null-fb-present"></a>**13.** [**Framebuffer fallback**](https://github.com/KogasaPls/gamescope/commit/46d2558fe62f3d3371e57372de9a239fbb0516de) · *Fix*\
Gamescope composites layers that lack a backend framebuffer and handles their textures safely when they reach the presentation path.

<a name="modifier-max-extent"></a>**19.** [**Format modifier size checks**](https://github.com/KogasaPls/gamescope/blob/1be0b166d0973579b5db86e489e1f37aaa4e65a1/src/rendervulkan.cpp#L2311) · *Fix*\
Before allocating a scanout buffer, Gamescope checks the Vulkan image size limit for each DRM format modifier and skips modifiers too small for the requested dimensions. Adapted from [njdom24's PR #2049](https://github.com/ValveSoftware/gamescope/pull/2049).

<a name="nested-scanout-feedback"></a>**52.** [**Scanout format feedback**](https://github.com/KogasaPls/gamescope/blob/7b4a0c1d626bab2f24bf1aec9ddfa4cab6879171/src/dmabuf_feedback_helpers.hpp) · *Fix*\
The client surface supplying a visible buffer, including a subsurface such as the Vulkan surface of Wine's Wayland driver, receives the host's per-surface scanout formats so it can allocate images eligible for direct scanout. A surface keeps the formats when Gamescope moves it to another host plane. Requires patches [1](#patch-tests), [4](#confine-region), [44](#pointer-focus-churn) and [50](#hdr-offer-from-host).

<a name="nested-plane-updates"></a>**63.** [**Wayland plane updates**](https://github.com/KogasaPls/gamescope/commit/c11617440ada5f2b406e7a3da30312e933ba6e52) · *Change*\
Gamescope detaches a hidden plane once and skips further commits to that empty subsurface. A visible plane keeps its viewport, position, opaque region and scale until they change. Each new frame still carries its buffer, damage, synchronization and color information. Requires patch [60](#nested-child-presentation).

### Vulkan compatibility

<a name="rendervulkan-private-booleans"></a>**2.** [**Mesa image import**](https://github.com/KogasaPls/gamescope/commit/391666ec69791ad3bfb8afcfb1ffa76680e9d3ed) · *Fix*\
Gamescope matches Mesa's private window-system integration (WSI) structure layout so the driver reads initialized synchronization and scanout flags when importing images. Adapted from [HansKristian-Work's PR #2247](https://github.com/ValveSoftware/gamescope/pull/2247) (also updates the image-create structure).

<a name="wsi-flagged-queues"></a>**28.** [**Vulkan queue dispatch**](https://github.com/KogasaPls/gamescope/commit/111013ceb908f28df42f634af2d6482a7c49d5ad) · *Fix*\
The Vulkan WSI layer registers and tears down queues created with flags so clients keep a valid dispatch table on their first presentation. Backported from [briansperling's vkroots PR #17](https://github.com/Joshua-Ashton/vkroots/pull/17).

### Output state

<a name="atomic-output-globals"></a>**12.** [**Atomic output state**](https://github.com/KogasaPls/gamescope/commit/85d5c9c409888ce7c528b969821839f8adb496f6) · *Fix*\
The input, capture, and display-timing threads read output dimensions, refresh rate, and HDR state atomically as those values change. Requires patch [1](#patch-tests).

<a name="refresh-image-reuse"></a>**65.** [**Output image reuse across refresh changes**](https://github.com/KogasaPls/gamescope/commit/a4e2bdd371de0958fa7523c85689f65237fc7deb) · *Change*\
When only the refresh rate changes, Gamescope updates the mode and repaints using the same output images. This avoids waiting for the GPU to idle and allocating a new pool. Changes to size, rotation or buffer count still rebuild the pool. Backends that use a swapchain keep their existing behavior. Requires patches [39](#output-ring-gate) and [50](#hdr-offer-from-host).

<a name="color-and-output"></a>
<a name="color-and-capture"></a>
## Display color and HDR

With HDR enabled, Gamescope can offer HDR10 to Xwayland games even if an HDR-capable Wayland host initially reports SDR for the window. Native Wayland Vulkan clients rely on driver support. Gamescope switches between SDR and HDR to match the content on HDR outputs and tone-maps HDR content when compositing for SDR.

<a name="image-description-leak"></a>**15.** [**Image description cleanup**](https://github.com/KogasaPls/gamescope/commit/5ff4e92c00eaf57e5ec3ca66011cd122ebd511cd) · *Fix*\
Destroying a Wayland plane releases its current color image description.

<a name="image-description-ready"></a>**16.** [**Image description readiness**](https://github.com/KogasaPls/gamescope/commit/f711aae1ae6f81f77dab299d0e3f97c0974c3dba) · *Fix*\
Gamescope waits for the host to accept a Wayland color description before using it and continues presenting if the host rejects it.

<a name="color-manager-gate"></a>**36.** [**Host color capabilities**](https://github.com/KogasaPls/gamescope/commit/7e356dbdfe29f7049dd24a3a2f0e10e139117652) · *Fix*\
Gamescope checks the host's advertised color-management features individually so nested HDR works on desktops implementing only the subset Gamescope needs. Requires patches [1](#patch-tests), [10](#icon-validation), [16](#image-description-ready) and [21](#cursor-surface-scale).

<a name="content-driven-hdr"></a>**37.** [**Content-driven HDR**](https://github.com/KogasaPls/gamescope/commit/f0e21c0b9560d1b5e47f00d548ab74aa45a3b671) · *Feature*\
The nested Wayland output follows the content’s HDR state. An HDR flag change requests a fresh frame on every backend. SDL recreates its Vulkan swapchain. Wayland, DRM, headless, and OpenVR reuse their output images.

<a name="hdr-offer-from-host"></a>**50.** [**HDR10 for Vulkan and DXVK**](https://github.com/KogasaPls/gamescope/blob/789b1ec2b63cebb28db3109020f79c4632970abf/src/hdr_client_offer.hpp) · *Fix*\
With `--hdr-enabled`, Gamescope offers HDR10 through its Xwayland Vulkan layer and sets `DXVK_HDR` for the launched application when the Wayland host’s color-management protocol accepts HDR10, even on an SDR output. On native Wayland surfaces, Vulkan clients see the formats the driver offers. Requires patches [1](#patch-tests), [7](#format32-long), [36](#color-manager-gate) and [37](#content-driven-hdr).

<a name="recording-and-screenshots"></a>
<a name="capture-and-screenshots"></a>
## Capture

<a name="pipewire-buffers-and-streams"></a>
### PipeWire capture

The maximum frame rate that a recording application negotiates over PipeWire limits how often Gamescope captures frames. You can cap the recording’s resolution and frame rate independently of the game’s display settings. Gamescope can keep presenting while the GPU copies a frame or the PipeWire worker tries to reconnect a lost stream.

<a name="pipewire-capture-pacing"></a>**17.** [**PipeWire capture pacing**](https://github.com/KogasaPls/gamescope/blob/0a1e169fe74ff183ca2c89b064189cbaeb07490d/src/pipewire_capture_pacing.hpp) · *Fix*\
Gamescope paces PipeWire capture at the lower of the recording client’s negotiated maximum and the display refresh rate. With no negotiated maximum, the display rate still limits capture. Extra wakeups under adaptive sync share the same capture interval. Requires patch [1](#patch-tests).

<a name="pipewire-reconnect"></a>**22.** [**Stream reconnection**](https://github.com/KogasaPls/gamescope/commit/e375d0f59b612ab952ffeb814b07715242158e1f) · *Fix*\
When a PipeWire stream fails or is removed, Gamescope recreates it under the original node name so consumers looking it up by name can reconnect. Adapted from [unsound-mint's PR #2522](https://github.com/ValveSoftware/gamescope/pull/2522). Requires patch [17](#pipewire-capture-pacing).

<a name="pipewire-failed-buffers"></a>**23.** [**Capture buffer validation**](https://github.com/KogasaPls/gamescope/commit/9d45f72f4880f63620f8883bb1a6b8b27ce2e2e1) · *Fix*\
If an individual capture buffer fails to initialize, Gamescope withholds it so the stream can continue using the remaining buffers. Adapted from [Danielslay86's PR #2460](https://github.com/ValveSoftware/gamescope/pull/2460). Requires patch [22](#pipewire-reconnect).

<a name="pipewire-shutdown"></a>**24.** [**Stream shutdown**](https://github.com/KogasaPls/gamescope/commit/4d3662ad3f2bf87337c6c99c800f1774b9fe4c20) · *Fix*\
Gamescope stops the PipeWire thread before tearing down the backend so a late format renegotiation cannot touch a destroyed backend. Requires patch [22](#pipewire-reconnect).

<a name="capture-acquire-wait"></a>**32.** [**Wait for child buffers before capture**](https://github.com/KogasaPls/gamescope/blob/4a8e78040055a9678f5adb166c846760e0a07414/src/rendervulkan.cpp) · *Fix*\
PipeWire recordings and base-plane screenshots wait for the GPU work on each sampled subsurface or popup buffer to finish. If Gamescope cannot import a required wait, it skips that submission.

<a name="pipewire-child-commits"></a>**33.** [**Capture child updates under a static window**](https://github.com/KogasaPls/gamescope/blob/0a73f3e069f96973b12946646cf39b50dd0fab3b/src/steamcompmgr.cpp) · *Fix*\
A change to a subsurface or popup in the focused window triggers a fresh PipeWire frame, even while the parent’s buffer stays the same. [Callback-only requests](#child-frame-callbacks) can reuse the current image. Requires patches [22](#pipewire-reconnect) and [32](#capture-acquire-wait).

<a name="pipewire-capture-limits"></a>**47.** [**Capture size and rate limits**](https://github.com/KogasaPls/gamescope/commit/f9328fd60b92a69c2f388f89a7776de55eeb2135) · *Feature*\
The `--pipewire-capture-size` and `--pipewire-capture-fps` options cap recording dimensions and cadence without changing the game’s display. A smaller capture still shows the full selected region. A recorder can negotiate a rate above the cap and still connect. The lowest of the display rate, the negotiated maximum and the configured cap limits the capture rate. Requires patches [17](#pipewire-capture-pacing), [23](#pipewire-failed-buffers), [24](#pipewire-shutdown) and [38](#track-app-size).

<a name="pipewire-device-local"></a>**48.** [**Device-local capture buffers**](https://github.com/KogasaPls/gamescope/blob/a66d8ce44ef5a4ec59af1a2f9392651418cdf065/src/pipewire_device_local.hpp) · *Feature*\
Direct PipeWire DMA-BUF capture can use GPU-local textures and fall back to host-visible memory if allocation fails. Upstream Gamescope accepts console variables in the environment as `gamescope_<convar>=<value>` and evaluates the value as Lua. Use `true` or `false` for boolean variables. Bare `yes` and `on` do not enable them. The `pipewire_device_local` variable also accepts numeric `1` and `0`. Requires patches [23](#pipewire-failed-buffers) and [47](#pipewire-capture-limits).

<a name="pipewire-async-capture"></a>**49.** [**Asynchronous capture**](https://github.com/KogasaPls/gamescope/commit/39f89cacea276b9e7ba3a79156bd565b27519ad2) · *Feature*\
The PipeWire worker publishes completed frames while Gamescope continues processing display events. When the GPU driver supports timeline notifications, completion wakes the worker directly. Otherwise the worker checks every 2 ms while a copy is pending. Requires patch [47](#pipewire-capture-limits).

### Capture tone mapping

<a name="capture-tonemap"></a>**51.** [**HDR capture tone mapping**](https://github.com/KogasaPls/gamescope/commit/e6334d8e0b4498b7b69a13039a1c4f6fa3050ac3) · *Feature*\
Console variables set the SDR white level in PipeWire recordings and screenshots of HDR content. An optional BT.2390 roll-off preserves bright detail that would otherwise clip. Requires patches [1](#patch-tests), [9](#fast-math-scope), [22](#pipewire-reconnect), [48](#pipewire-device-local) and [50](#hdr-offer-from-host).

<a name="desktop-integration"></a>
## Windows and processes

<a name="window-management"></a>
<a name="compatibility-with-specific-software"></a>
### The outer window

<a name="fullscreen-null-connector"></a>**8.** [**Fullscreen shortcut guard**](https://github.com/KogasaPls/gamescope/commit/7bb305efc34ff5f1078bd60d7692e495b17ce5bb) · *Fix*\
After an output connector is destroyed, Gamescope ignores fullscreen shortcuts for it instead of crashing on the input thread.

<a name="track-app-size"></a>**38.** [**Window size tracking**](https://github.com/KogasaPls/gamescope/commit/ba85da47133491514d41b35ad318d67ca342bc40) · *Feature*\
With `--track-app-size`, the floating outer window follows the focused client’s size without changing the nested desktop. This implies `--max-scale 1`. The automatic scaler shrinks the client only when it would exceed the output. A smaller recording canvas still shows the entire visible region. Requires patches [1](#patch-tests), [13](#null-fb-present), [24](#pipewire-shutdown) and [33](#pipewire-child-commits).

<a name="keep-toplevel-mapped"></a>**40.** [**Launcher handoff**](https://github.com/KogasaPls/gamescope/commit/e410bda57b9f5e1cb07be30edc4da971631f7d48) · *Fix*\
In every nested Wayland session, Gamescope keeps its outer window mapped with a black frame while no client has focus. This preserves its tile between a launcher closing and the game opening. After the last client closes, the black window stays until another client takes focus or Gamescope exits. The window-size tracking patch is a build prerequisite. The behavior also applies with `--track-app-size` off. Requires patch [38](#track-app-size).

<a name="client-windows"></a>
### X11 windows and properties

<a name="format32-long"></a>**7.** [**X11 property encoding**](https://github.com/KogasaPls/gamescope/commit/4179aa8c0aa0f0674946ae6b75592944102d29aa) · *Fix*\
Format-32 X11 properties are passed to Xlib as arrays of `long`, fixing element spacing and out-of-bounds scalar reads on 64-bit Linux (LP64).

<a name="icon-validation"></a>**10.** [**X11 icon validation**](https://github.com/KogasaPls/gamescope/commit/e5ed9cf70d3f573a4869cdd61596e54ce9700b69) · *Fix*\
Gamescope validates X11 window-icon records before reading them and chooses the largest valid icon within the size limit. Requires patch [1](#patch-tests).

<a name="net-wm-state-validation"></a>**11.** [**X11 window-state validation**](https://github.com/KogasaPls/gamescope/blob/b424365f5a235c5c92769c6617bb73472b34b4bb/src/atom_property.hpp) · *Fix*\
Gamescope accepts an X11 window’s `_NET_WM_STATE` property only when its type is ATOM and its format is 32. It discards a malformed property before reading or writing back window state. Requires patch [1](#patch-tests).

<a name="ewmh-maximize-desktop"></a>**20.** [**X11 maximization**](https://github.com/KogasaPls/gamescope/commit/255836a69b2088039abf93a4ec1009d71fe0f2bf) · *Fix*\
Maximized X11 desktop windows fill the output even when they supply size hints and have no Gamescope app ID. Adapted from [eerii's PR #2533](https://github.com/ValveSoftware/gamescope/pull/2533) (desktop-window changes only).

### Wayland subsurface placement

<a name="subsurface-scale"></a>**14.** [**Fractional-scale positioning**](https://github.com/KogasaPls/gamescope/commit/119f527e6124987e01f73ca245b1c6c1b31e532b) · *Fix*\
Fractional-scale coordinate conversion preserves negative subsurface positions so layers extending above or left of the output stay in place. Requires patch [1](#patch-tests).

### Process lifetime

<a name="proc-stat-parse"></a>**25.** [**Child process tracking**](https://github.com/KogasaPls/gamescope/commit/9c0e7ac872dc2027880a56406805176c593d1abc) · *Fix*\
Process tracking handles executable names containing spaces or parentheses and distinguishes zombie processes from multithreaded processes still running. Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files) (process-tracking changes only). Requires patch [1](#patch-tests).

<a name="ordered-shutdown"></a>**26.** [**Ordered shutdown**](https://github.com/KogasaPls/gamescope/commit/65192eeb36428ec0cef83c4802c7a5dfa6f44e0b) · *Fix*\
On shutdown, Gamescope sends SIGTERM to its direct children while Xwayland is still running. It sends SIGKILL to surviving descendants after 10 seconds by default, or on a second termination signal. Set `shutdown_grace_period_ms 0` to disable this escalation. Upstream tears down the display, sends SIGTERM to its descendants, and waits indefinitely. Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files). Requires patches [1](#patch-tests) and [25](#proc-stat-parse).

<a name="wayland-error-shutdown"></a>**27.** [**Host disconnect handling**](https://github.com/KogasaPls/gamescope/commit/2d033a9fd5a927b60e6d88068e73040817a1c0c5) · *Fix*\
If the host Wayland connection drops, Gamescope starts an orderly shutdown and releases buffers held through implicit synchronization. Explicit attachments can remain held until the host signals release or the backend shuts down. A full output ring can then prevent further presentations during the grace period. Adapted from [adamsjo95's PR #2393](https://github.com/ValveSoftware/gamescope/pull/2393). Requires patch [26](#ordered-shutdown).

<a name="exit-when-empty"></a>**41.** [**Empty-window timeout**](https://github.com/KogasaPls/gamescope/commit/7c5149c005579c9c2a5a616b1cdf3bef7da2b05b) · *Feature*\
With `--exit-when-empty`, Gamescope starts a grace period when the last displayable window closes or unmaps. It exits if none returns, even when a launcher leaves helper processes running. Requires patches [1](#patch-tests), [26](#ordered-shutdown), [38](#track-app-size) and [40](#keep-toplevel-mapped).

<a name="keyboard-pointer-and-clipboard"></a>
## Input and clipboard

### Keyboard and pointer events

<a name="held-button-focus"></a>**3.** [**Pointer focus during drags**](https://github.com/KogasaPls/gamescope/commit/a0cf35b01ad703b3e94152efd2629c7f1024bf42) · *Fix*\
The surface that receives a button press keeps pointer focus until the last held button is released. A new surface’s pointer constraint waits for the handoff, so it cannot move the pointer midway through a drag.

<a name="modifier-forwarding"></a>**6.** [**Keyboard modifier translation**](https://github.com/KogasaPls/gamescope/commit/320643e3b9ac7a555dbfe43e91455dd64560f9db) · *Fix*\
Gamescope matches keyboard modifiers and layouts by name when the host and nested keymaps assign them different numeric indexes. Adapted from [bjornmp's PR #2273](https://github.com/ValveSoftware/gamescope/pull/2273) (includes downstream fixes). Requires patch [1](#patch-tests).

<a name="wayland-client-buffer"></a>**18.** [**Wayland event buffering**](https://github.com/KogasaPls/gamescope/blob/3687603a2832ea770ce83c2f58797d556382f06b/src/wlserver.cpp#L2080) · *Fix*\
The Wayland event buffer can grow during input bursts so a temporarily busy Xwayland client stays connected (requires Wayland 1.23). Related work on event buffering landed in [Sway #8532](https://github.com/swaywm/sway/pull/8532) and [labwc #3400](https://github.com/labwc/labwc/pull/3400/files).

<a name="pointer-focus-churn"></a>**44.** [**Input focus recovery**](https://github.com/KogasaPls/gamescope/commit/915fbc67e5cae166facbe201291b3e9acb65b102) · *Fix*\
Gamescope keeps relative pointer motion flowing across host lock changes and releases any held buttons or keys when input focus leaves. Closing another window restores the focused window’s request for relative motion. Requires patches [3](#held-button-focus), [5](#presentation-feedback-cancel), [27](#wayland-error-shutdown), [39](#output-ring-gate) and [43](#content-type).

<a name="cursor-scaling-and-confinement"></a>
### Cursor scaling

<a name="cursor-surface-scale"></a>**21.** [**Fractional cursor scaling**](https://github.com/KogasaPls/gamescope/commit/9c5546303bf0e29753b76146b94629d7a2f90a25) · *Fix*\
At fractional scales, Gamescope scales the host cursor and hotspot together, reuses the cursor surface, and retains each cursor buffer until the host releases it. Adapted from [connormclaud's PR #2441](https://github.com/ValveSoftware/gamescope/pull/2441). Requires patch [14](#subsurface-scale).

### Pointer confinement

<a name="confine-region"></a>**4.** [**Pointer confinement regions**](https://github.com/KogasaPls/gamescope/commit/576ae17578924d1777a7101fd5b22d965f8bbb1c) · *Fix*\
Pointer confinement ignores empty regions and clamps the pointer to a valid point when confinement starts or motion begins outside the region. Requires patch [1](#patch-tests).

<a name="host-cursor-forced-grab"></a>**54.** [**Host-drawn cursor under pointer lock**](https://github.com/KogasaPls/gamescope/blob/f64a5ac5f148385ef7c90be74275f9664841f3f4/src/Backends/WaylandBackend.cpp) · *Change*\
With or without `--force-grab-cursor`, Gamescope asks the host to draw and move the cursor for the window holding the pointer lock. This requires a host that applies `wp_pointer_warp_v1` requests from the lock holder, as [patched Sway does](sway.md#pointer-warp-v1). If the host advertises the protocol but only records the requested position as a lock hint, the cursor stays in place under forced grab. This is how [KWin’s handler at its October 7, 2026 revision](https://github.com/KDE/kwin/blob/52626988ae5ba5a072970e8b9c863e49ca07cd55/src/wayland/pointerwarp_v1.cpp) handles a locked pointer. On hosts without the protocol, forced grab keeps upstream’s relative input and Gamescope draws the cursor. When you set `cursor_composite` to `2` for manual composition, Gamescope hides the host cursor to avoid drawing it twice. Building the patch requires `wayland-protocols` 1.45. Requires patches [1](#patch-tests), [4](#confine-region), [34](#adaptive-sync-launch-tag), [38](#track-app-size) and [46](#host-xtest-mouse).

<a name="host-pointer-confine"></a>**61.** [**Visible cursor confinement on Wayland**](https://github.com/KogasaPls/gamescope/commit/f7e87ea54b4834ff5e2c27caaf3676d5029465e7) · *Fix*\
When a game confines a visible cursor, Gamescope asks the Wayland host to keep it inside the Gamescope window. The host still moves the cursor with absolute input. The game can release it again in menus. This works without `--force-grab-cursor`. Requires patches [1](#patch-tests), [54](#host-cursor-forced-grab) and [59](#nested-connector-timing).

<a name="xwayland-constraint-client"></a>**62.** [**Pointer confinement with Xwayland overlays**](https://github.com/KogasaPls/gamescope/commit/ee7b28175ed48d1ffb5f2bc5af3790361f7ead7e) · *Fix*\
Xwayland can assign a game’s pointer confinement to a full-size overlay. If the focused X11 surface has no constraint of its own, Gamescope can apply a confinement from the same Xwayland instance using the focused window’s bounds. Pointer locks and native Wayland constraints still apply only to the named surface. Requires patches [1](#patch-tests), [3](#held-button-focus) and [4](#confine-region).

<a name="host-clipboard-and-automation"></a>
### Clipboard sharing

<a name="host-selection-sync"></a>**45.** [**Clipboard and primary selection**](https://github.com/KogasaPls/gamescope/blob/73ed36c449101632e6ea1324760a0d3493e7b787/src/Backends/WaylandSelection.cpp) · *Feature*\
On a Wayland host with data control, clipboard and primary-selection text cross in either direction while Gamescope has keyboard focus. While it is unfocused, Gamescope withdraws a superseded host import and keeps the latest copy for each selection. A nested client’s own text survives a host clear. When focus returns, Gamescope reads the pending host offer or publishes the pending nested copy. Non-ASCII host text without a UTF-8 MIME type is offered to nested Wayland clients only under legacy text types. Transfers are limited to 4 MiB. Sharing is automatic. Requires patches [1](#patch-tests), [34](#adaptive-sync-launch-tag) and [43](#content-type).

### XTEST input bridge

Steam Input can send a controller’s emulated keystrokes and relative mouse movement to the desktop’s Xwayland server. The optional XTEST bridge forwards those controls to the game when Gamescope’s native Wayland window has keyboard focus.

<a name="host-xtest-mouse"></a>**46.** [**Host XTEST input**](https://github.com/KogasaPls/gamescope/blob/211cd06e37e0851fa7ed7e0f557d22b3e6bb205e/src/Backends/HostXTestInput.hpp) · *Feature*\
An experimental bridge for hosts whose Xwayland handles XTEST inside the X server, such as Sway. While Gamescope is focused, it takes over the host's XTEST devices: relative motion and key events from every host XTEST client, including automation and auto-type tools, go to the game instead of the desktop, and every other XTEST request, such as clicks, scrolling, and absolute motion, reaches neither. Enable it at startup with `GAMESCOPE_WAYLAND_XTEST_MOUSE=1` (requires XTEST, RECORD, and XI2). Leave it off where Xwayland sends XTEST input to the compositor through libei, because the game then receives emulated motion twice. After focus returns, a key still held by an XTEST client stays up in the game until the client presses it again. Building the patch requires `xcb-record`, `xcb-xinput`, and `xkbcommon` 1.10.0 or newer, whether or not the bridge is enabled at run time. Requires patches [1](#patch-tests), [6](#modifier-forwarding), [18](#wayland-client-buffer), [44](#pointer-focus-churn) and [45](#host-selection-sync).

## Build and tests

Building the full stack requires `wayland-protocols` 1.45 or newer, `wayland-server` 1.23 or newer, `xkbcommon` 1.10.0 or newer, and the `xcb-record` and `xcb-xinput` libraries. A build of the Vulkan layer, which is on by default, also runs the `patch` program.

<a name="patch-tests"></a>**1.** [**Meson patch tests**](https://github.com/KogasaPls/gamescope/commit/381ff3dd5d8b4b06326f932049e43b36be197355) · *Change*\
Meson builds downstream helper tests as a separate target and runs the linked Gamescope binary with `--version` to catch startup failures.

<a name="fast-math-scope"></a>**9.** [**Fast-math compiler scope**](https://github.com/KogasaPls/gamescope/commit/1684992fdc87baf291c0e49d94549c3f8b45ffd1) · *Fix*\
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
- [Cataloged revision](https://github.com/KogasaPls/gamescope/tree/0c97596c1b2f41eaa7b8ba492ff727949851ac0f)
- [Upstream base](https://github.com/ValveSoftware/gamescope/commit/c96080df457406075b4afb45438adb6d2c9a1d63)

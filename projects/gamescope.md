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

<a name="adaptive-sync-fifo-cap"></a>**28.** [**FIFO frame pacing**](https://github.com/KogasaPls/gamescope/blob/f554b4e02986d4ff1879431b9ecd494f73323394/src/vrr_fifo_latch.hpp) · *Fix*\
While variable refresh is active, Gamescope takes at most one queued FIFO frame per window in each refresh cycle. Requires patch [1](#patch-tests).

<a name="source-frame-present-timing"></a>**31.** [**Presentation timing for generated frames**](https://github.com/KogasaPls/gamescope/blob/40f578f60c566dd526c81a21c98b32ecee96340c/layer/gamescope_frame_generation.h) · *Feature*\
A frame generator that implements the private handshake in the linked header can supply a target for each interpolated frame, measured from the last application frame. No published implementation is known. The layer also forwards lsfg-vk’s present-info and present-query structures unchanged to the Vulkan layers below it.

<a name="nested-producer-targets"></a>**52.** [**Scheduled presentation on nested Wayland**](https://github.com/KogasaPls/gamescope/blob/62557be0397fdca3e21b6f05b654ddf776457ab3/src/Utils/PresentTiming.h#L57) · *Fix*\
Gamescope holds an image until the producer's presentation target even when the host refresh interval is unknown. Nearest-refresh mode uses a known interval to allow a slightly earlier release. A deferred FIFO image keeps its place only while the window still has a latch available for that refresh. Requires patches [28](#adaptive-sync-fifo-cap), [29](#adaptive-sync-presentation-feedback) and [50](#nested-feedback-content-plane).

<a name="nested-vrr-backpressure"></a>**55.** [**Adaptive-sync submission limit**](https://github.com/KogasaPls/gamescope/commit/5e3e24541a78eeb85755368b082ac96092da9923) · *Fix*\
With adaptive sync, Gamescope holds a visible output while the host has not yet presented its latest frame, so a FIFO game image is not replaced during a short host stall. Mailbox games can still replace a ready image. An output the host is not showing, or one the host stops sampling for 100 ms, continues to submit so hidden windows keep making progress. Requires patch [54](#nested-host-frame-log).

<a name="nested-connector-timing"></a>**56.** [**Per-output pacing**](https://github.com/KogasaPls/gamescope/commit/0a14038065788ae37c0880cf3527457a0bb092a5) · *Fix*\
The compositor loop uses the new timing code on every backend, including DRM. Each nested Wayland output tracks its own refresh phase, repaint deadline, and presentation feedback, so fixed-refresh and adaptive-sync outputs can run at different rates. Windows, menus, and child surfaces follow the output that paints them. PipeWire capture follows the output that owns the captured content. Requires patches [46](#pipewire-async-capture), [48](#capture-tonemap) and [55](#nested-vrr-backpressure).

### Presentation feedback

<a name="presentation-feedback-cancel"></a>**5.** [**Feedback cancellation**](https://github.com/KogasaPls/gamescope/commit/d744e12d6e3c9e64e418380c3211f1cc3de9ed19) · *Fix*\
Destroying a plane cancels its outstanding Wayland presentation-feedback requests so late callbacks cannot access freed memory.

<a name="adaptive-sync-presentation-feedback"></a>**29.** [**Guest presentation timestamps under VRR**](https://github.com/KogasaPls/gamescope/blob/cad74badc81e696405c731f32fa9b5e6fa634f0b/src/steamcompmgr.cpp#L8556) · *Fix*\
When a frame becomes ready between timer ticks under variable refresh, Gamescope gives the guest a current presentation estimate and reports a refresh interval of zero.

<a name="nested-feedback-content-plane"></a>**50.** [**Content-plane feedback**](https://github.com/KogasaPls/gamescope/commit/82a44ad2c4a3fc12c2e2483ddefca2dcb0488ce6) · *Fix*\
Wayland presentation feedback tells Gamescope when the host displayed a frame or if it discarded the frame. Gamescope requests feedback on the surface carrying the game image so upscaled and letterboxed games receive timestamps and adaptive-sync reports even when the main surface carries only a black backdrop. Requires patch [42](#host-xtest-mouse).

<a name="nested-host-frame-log"></a>**54.** [**Guest and host frame logging**](https://github.com/KogasaPls/gamescope/commit/dedd8f6d762903782ae525bc74d2c4209b128f65) · *Feature*\
Gamescope records host submissions and presentation results in one CSV file and can record incoming guest frames in another. Matching frame IDs connect a guest buffer commit to the host presentation for timing analysis. Requires patches [52](#nested-producer-targets) and [53](#nested-host-syncobj).

<a name="nested-child-presentation"></a>**57.** [**Child surface presentation feedback**](https://github.com/KogasaPls/gamescope/commit/63a2f8408f09225b263fe628441f82d2d63ffc82) · *Fix*\
Gamescope repaints the root window when a child surface maps or unmaps. On every backend it reports a presentation after a Gamescope output submits a frame containing visible pixels from the child’s commit. As upstream does for guest surfaces, Gamescope supplies its predicted presentation time. The host does not confirm each child frame. DRM submits a fresh frame when child feedback is pending. Feedback stays tied to the supplying commit even when synchronized commits reuse a buffer. Requires patch [56](#nested-connector-timing).

<a name="host-presentation-hints"></a>
### Hints for the host compositor

<a name="tearing-hints"></a>**38.** [**Fullscreen tearing hints**](https://github.com/KogasaPls/gamescope/commit/80ff9b4fa2d867b4861a48290c36dc4513ab7ceb) · *Feature*\
For fullscreen frames, Gamescope forwards the client's tearing preference through `wp_tearing_control_v1`, allowing `--immediate-flips` to take effect on supporting Wayland hosts. Requires patches [14](#image-description-leak), [31](#source-frame-present-timing), [32](#color-manager-gate) and [34](#track-app-size).

<a name="content-type"></a>**39.** [**Game content type**](https://github.com/KogasaPls/gamescope/commit/a897030e0a241064172a940431bfb4e2dfa40f96) · *Feature*\
Gamescope marks its outer window as game content through `wp_content_type_v1` so the host desktop can use that hint when choosing scheduling or refresh policy. Requires patch [38](#tearing-hints).

<a name="adaptive-sync-launch-tag"></a>**43.** [**Per-launch adaptive sync**](https://github.com/KogasaPls/gamescope/blob/eb3a493d670516c07daafd314c81a89bcdfa5382/src/Backends/WaylandBackend.cpp#L2272) · *Feature*\
Gamescope reads the `adaptive_sync` console variable when it creates each outer Wayland window. When enabled, for example by `--adaptive-sync`, Gamescope sends the `adaptive-sync` tag at that window’s first configure. A host with toplevel tagging can use it in a [per-window VRR rule](../features/adaptive-sync.md). The patch raises the `wayland-protocols` build requirement to 1.43. Requires patch [41](#host-selection-sync).

## Rendering and scanout

### Buffer synchronization and reuse

<a name="child-framebuffer-lock"></a>**30.** [**Framebuffer references during a surface-tree repaint**](https://github.com/KogasaPls/gamescope/blob/4786977c9d4d682b8bd8067095b75afdc46a5016/src/backend.cpp#L84) · *Fix*\
Gamescope reuses the Wayland lock when a repaint takes or releases a client framebuffer reference. Other threads acquire the lock before touching the buffer, so repainting a child surface can proceed without locking the same mutex twice.

<a name="output-ring-gate"></a>**35.** [**Output buffer backpressure**](https://github.com/KogasaPls/gamescope/blob/2d10775bb143a723f0e85d378caf1d463ea646ba/src/output_ring.hpp) · *Fix*\
If the host still holds every composited output buffer, Gamescope skips rendering a new composited frame so it does not overwrite an image the host is still displaying. Requires patches [1](#patch-tests), [13](#subsurface-scale), [33](#content-driven-hdr) and [34](#track-app-size).

<a name="nested-host-syncobj"></a>**53.** [**Explicit host synchronization**](https://github.com/KogasaPls/gamescope/commit/64d906eba43b5ec802b78ec0da6927e7b0fad1c4) · *Feature*\
On hosts supporting DRM synchronization objects, Gamescope passes an acquire point that tells the host when each frame is ready to read and waits for the host's release point before reusing the buffer. Requires patches [36](#keep-toplevel-mapped), [43](#adaptive-sync-launch-tag), [49](#nested-scanout-feedback) and [50](#nested-feedback-content-plane).

### Direct scanout and compositing

The GPU can render into some memory layouts that the display hardware cannot read directly. A buffer allocated in one of those layouts can prevent direct scanout. These patches tell games which layouts the host can scan out and check each layout’s size limit when Gamescope allocates its own scanout buffers.

<a name="null-fb-present"></a>**12.** [**Framebuffer fallback**](https://github.com/KogasaPls/gamescope/commit/50878e6347ab76b8ba560b8a48d99de9f95c3dda) · *Fix*\
Gamescope composites layers that lack a backend framebuffer and handles their textures safely when they reach the presentation path.

<a name="modifier-max-extent"></a>**18.** [**Format modifier size checks**](https://github.com/KogasaPls/gamescope/blob/f9d81af2cfc882f925bc590e057f103873c453ab/src/rendervulkan.cpp#L2311) · *Fix*\
Before allocating a scanout buffer, Gamescope checks the Vulkan image size limit for each DRM format modifier and skips modifiers too small for the requested dimensions. Adapted from [njdom24's PR #2049](https://github.com/ValveSoftware/gamescope/pull/2049).

<a name="nested-scanout-feedback"></a>**49.** [**Scanout format feedback**](https://github.com/KogasaPls/gamescope/blob/2fbeca33c644e43fa91e6cc422a8df38279eab68/src/dmabuf_feedback_helpers.hpp) · *Fix*\
The client surface supplying a visible buffer, including a subsurface such as the Vulkan surface of Wine's Wayland driver, receives the host's per-surface scanout formats so it can allocate images eligible for direct scanout. A surface keeps the formats when Gamescope moves it to another host plane. Requires patches [1](#patch-tests), [4](#confine-region) and [47](#hdr-offer-from-host).

### Vulkan compatibility

<a name="rendervulkan-private-booleans"></a>**2.** [**Mesa image import**](https://github.com/KogasaPls/gamescope/commit/696edc2c0fb4290c526087a1b04c8266db3c742c) · *Fix*\
Gamescope matches Mesa's private window-system integration (WSI) structure layout so the driver reads initialized synchronization and scanout flags when importing images. Adapted from [HansKristian-Work's PR #2247](https://github.com/ValveSoftware/gamescope/pull/2247) (also updates the image-create structure).

<a name="wsi-flagged-queues"></a>**27.** [**Vulkan queue dispatch**](https://github.com/KogasaPls/gamescope/commit/7f3f8632cf632ee0c891adf72d00153c874de458) · *Fix*\
The Vulkan WSI layer registers and tears down queues created with flags so clients keep a valid dispatch table on their first presentation. Backported from [briansperling's vkroots PR #17](https://github.com/Joshua-Ashton/vkroots/pull/17).

### Output state

<a name="atomic-output-globals"></a>**11.** [**Atomic output state**](https://github.com/KogasaPls/gamescope/commit/2f5ae8311bb85a3f5666c30291ea288707e3e554) · *Fix*\
The input, capture, and display-timing threads read output dimensions, refresh rate, and HDR state atomically as those values change. Requires patch [1](#patch-tests).

<a name="color-and-output"></a>
<a name="color-and-capture"></a>
## Display color and HDR

Enabling HDR in this fork adds HDR10 support for games even if an HDR-capable Wayland compositor reports SDR for the Gamescope window at startup. On HDR outputs, Gamescope switches between SDR and HDR to match the content. When compositing for an SDR output, Gamescope tone-maps HDR content.

<a name="image-description-leak"></a>**14.** [**Image description cleanup**](https://github.com/KogasaPls/gamescope/commit/66463bb7831b99f30bfef81feafa1312bc54f74e) · *Fix*\
Destroying a Wayland plane releases its current color image description.

<a name="image-description-ready"></a>**15.** [**Image description readiness**](https://github.com/KogasaPls/gamescope/commit/e00cfaedf0c8ebb3d1a62c8cc73f20b09081fc24) · *Fix*\
Gamescope waits for the host to accept a Wayland color description before using it and continues presenting if the host rejects it.

<a name="color-manager-gate"></a>**32.** [**Host color capabilities**](https://github.com/KogasaPls/gamescope/commit/161a74a552ac7777e14038761c7ad848e9e9375e) · *Fix*\
Gamescope checks the host's advertised color-management features individually so nested HDR works on desktops implementing only the subset Gamescope needs. Requires patches [1](#patch-tests), [10](#icon-validation), [15](#image-description-ready) and [20](#cursor-surface-scale).

<a name="content-driven-hdr"></a>**33.** [**Content-driven HDR**](https://github.com/KogasaPls/gamescope/commit/536391cc193743ecfa64609f750437a12c97a8dc) · *Feature*\
The nested Wayland output follows the content’s HDR state. An HDR flag change requests a fresh frame on every backend. SDL recreates its Vulkan swapchain. Wayland, DRM, headless, and OpenVR reuse their output images.

<a name="hdr-offer-from-host"></a>**47.** [**HDR10 for Vulkan and DXVK**](https://github.com/KogasaPls/gamescope/blob/527da56e5f785facd658167c8f8a4f016da75be6/src/hdr_client_offer.hpp) · *Fix*\
With `--hdr-enabled`, Gamescope offers HDR10 to Vulkan and DXVK clients when the Wayland host’s color-management protocol accepts HDR10, even if the physical output stays SDR. Requires patches [1](#patch-tests), [7](#format32-long), [32](#color-manager-gate) and [42](#host-xtest-mouse).

<a name="recording-and-screenshots"></a>
<a name="capture-and-screenshots"></a>
## Capture

<a name="pipewire-buffers-and-streams"></a>
### PipeWire capture

The maximum frame rate that a recording application negotiates over PipeWire limits how often Gamescope captures frames. You can cap the recording’s resolution and frame rate independently of the game’s display settings. Gamescope can keep presenting while the GPU copies a frame or the PipeWire worker tries to reconnect a lost stream.

<a name="pipewire-capture-pacing"></a>**16.** [**PipeWire capture pacing**](https://github.com/KogasaPls/gamescope/blob/e5d32bad00ed040bf5adc8a3292895b6f46592d8/src/pipewire_capture_pacing.hpp) · *Fix*\
PipeWire capture runs no faster than the maximum frame rate that the recording client negotiates, independently of the display refresh rate. A client that negotiates no maximum is captured at up to the display refresh rate. Requires patch [1](#patch-tests).

<a name="pipewire-reconnect"></a>**21.** [**Stream reconnection**](https://github.com/KogasaPls/gamescope/commit/cd0b66a2a544a50eae780f13ebd51bd6ae12fabb) · *Fix*\
When a PipeWire stream fails or is removed, Gamescope recreates it under the original node name so consumers looking it up by name can reconnect. Adapted from [unsound-mint's PR #2522](https://github.com/ValveSoftware/gamescope/pull/2522). Requires patch [16](#pipewire-capture-pacing).

<a name="pipewire-failed-buffers"></a>**22.** [**Capture buffer validation**](https://github.com/KogasaPls/gamescope/commit/affa5e4d64ae270c97d5ce83cf3168737e4b5900) · *Fix*\
If an individual capture buffer fails to initialize, Gamescope withholds it so the stream can continue using the remaining buffers. Adapted from [Danielslay86's PR #2460](https://github.com/ValveSoftware/gamescope/pull/2460). Requires patch [21](#pipewire-reconnect).

<a name="pipewire-shutdown"></a>**23.** [**Stream shutdown**](https://github.com/KogasaPls/gamescope/commit/9dda962c429d18e9eaa2bf3f9fd2cb88dfb6259a) · *Fix*\
Gamescope stops the PipeWire thread before tearing down the backend so a late format renegotiation cannot touch a destroyed backend. Requires patch [21](#pipewire-reconnect).

<a name="pipewire-capture-limits"></a>**44.** [**Capture size and rate limits**](https://github.com/KogasaPls/gamescope/commit/475f412b85006659fb0908616e6894f3aa25a963) · *Feature*\
The `--pipewire-capture-size` and `--pipewire-capture-fps` options cap the stream's dimensions and frame rate while the game keeps its own display resolution and refresh rate. Requires patches [16](#pipewire-capture-pacing), [23](#pipewire-shutdown) and [34](#track-app-size).

<a name="pipewire-device-local"></a>**45.** [**Device-local capture buffers**](https://github.com/KogasaPls/gamescope/blob/8490fd0775caf89ad6c177dca7178e9113c8e5d2/src/pipewire_device_local.hpp) · *Feature*\
Direct PipeWire DMA-BUF capture can use GPU-local textures and fall back to host-visible memory if allocation fails. Upstream Gamescope accepts console variables in the environment as `gamescope_<convar>=<value>` and evaluates the value as Lua. Use `true` or `false` for boolean variables. Bare `yes` and `on` do not enable them. The `pipewire_device_local` variable also accepts numeric `1` and `0`. Requires patches [22](#pipewire-failed-buffers) and [44](#pipewire-capture-limits).

<a name="pipewire-async-capture"></a>**46.** [**Asynchronous capture**](https://github.com/KogasaPls/gamescope/commit/18c3beeb35029629884511970e845a296156a30a) · *Feature*\
The PipeWire worker publishes completed capture frames asynchronously so Gamescope can keep processing display events while the GPU finishes the copy. Requires patch [44](#pipewire-capture-limits).

### Capture tone mapping

<a name="capture-tonemap"></a>**48.** [**HDR capture tone mapping**](https://github.com/KogasaPls/gamescope/commit/4acf8a4b0734041fedb1066a1a63c93527828414) · *Feature*\
Console variables set the SDR white level in PipeWire recordings and screenshots of HDR content. An optional BT.2390 roll-off preserves bright detail that would otherwise clip. Requires patches [1](#patch-tests), [21](#pipewire-reconnect), [45](#pipewire-device-local) and [47](#hdr-offer-from-host).

<a name="desktop-integration"></a>
## Windows and processes

<a name="window-management"></a>
<a name="compatibility-with-specific-software"></a>
### The outer window

<a name="fullscreen-null-connector"></a>**8.** [**Fullscreen shortcut guard**](https://github.com/KogasaPls/gamescope/commit/7d8f98fb9cb1897b426cdf2fac616ddec46d3c39) · *Fix*\
After an output connector is destroyed, Gamescope ignores fullscreen shortcuts for it instead of crashing on the input thread.

<a name="track-app-size"></a>**34.** [**Window size tracking**](https://github.com/KogasaPls/gamescope/commit/eb056e61db55600b6c245f29283023a913bb6035) · *Feature*\
With `--track-app-size`, the floating outer window resizes to match the focused client window (implying `--max-scale 1`). Requires patches [1](#patch-tests), [12](#null-fb-present) and [23](#pipewire-shutdown).

<a name="keep-toplevel-mapped"></a>**36.** [**Launcher handoff**](https://github.com/KogasaPls/gamescope/commit/21c661eed715e40ddf4e0ad2e49a965ecc6f9a3b) · *Fix*\
In every nested Wayland session, Gamescope keeps its outer window mapped with a black frame while no client has focus. This preserves its tile between a launcher closing and the game opening. After the last client closes, the black window stays until another client takes focus or Gamescope exits. The window-size tracking patch is a build prerequisite. The behavior also applies with `--track-app-size` off. Requires patch [34](#track-app-size).

<a name="client-windows"></a>
### X11 windows and properties

<a name="format32-long"></a>**7.** [**X11 property encoding**](https://github.com/KogasaPls/gamescope/commit/2f7ed44e42e2fdeee513b77a129b5c43af85db19) · *Fix*\
Format-32 X11 properties are passed to Xlib as arrays of `long`, fixing element spacing and out-of-bounds scalar reads on 64-bit Linux (LP64).

<a name="icon-validation"></a>**10.** [**X11 icon validation**](https://github.com/KogasaPls/gamescope/commit/8aaa51f7d335117f081186befb17e077a5626458) · *Fix*\
Gamescope validates X11 window-icon records before reading them and chooses the largest valid icon within the size limit. Requires patch [1](#patch-tests).

<a name="ewmh-maximize-desktop"></a>**19.** [**X11 maximization**](https://github.com/KogasaPls/gamescope/commit/338a924cbaed4d436b0f556ebb1b54acd04d2c79) · *Fix*\
Maximized X11 desktop windows fill the output even when they supply size hints and have no Gamescope app ID. Adapted from [eerii's PR #2533](https://github.com/ValveSoftware/gamescope/pull/2533) (desktop-window changes only).

### Wayland subsurface placement

<a name="subsurface-scale"></a>**13.** [**Fractional-scale positioning**](https://github.com/KogasaPls/gamescope/commit/6d5be7f884a41522f2fc1e6d319dff4a94614533) · *Fix*\
Fractional-scale coordinate conversion preserves negative subsurface positions so layers extending above or left of the output stay in place. Requires patch [1](#patch-tests).

### Process lifetime

<a name="proc-stat-parse"></a>**24.** [**Child process tracking**](https://github.com/KogasaPls/gamescope/commit/71af60e560be2f87f146c7612ec3ed2c934a962b) · *Fix*\
Process tracking handles executable names containing spaces or parentheses and distinguishes zombie processes from multithreaded processes still running. Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files) (process-tracking changes only). Requires patch [1](#patch-tests).

<a name="ordered-shutdown"></a>**25.** [**Ordered shutdown**](https://github.com/KogasaPls/gamescope/commit/8f6f719eae87d0a705ccd18cf3ba1a3fc417927f) · *Fix*\
On shutdown, Gamescope sends SIGTERM to its direct children while Xwayland is still running. It sends SIGKILL to surviving descendants after 10 seconds by default, or on a second termination signal. Set `shutdown_grace_period_ms 0` to disable this escalation. Upstream tears down the display, sends SIGTERM to its descendants, and waits indefinitely. Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files). Requires patches [1](#patch-tests) and [24](#proc-stat-parse).

<a name="wayland-error-shutdown"></a>**26.** [**Host disconnect handling**](https://github.com/KogasaPls/gamescope/commit/57519dfd629291cd9d388d44415868db5247c2f0) · *Fix*\
If the host Wayland connection drops, Gamescope starts an orderly shutdown and releases host-held buffers so clients can keep presenting during the grace period. Adapted from [adamsjo95's PR #2393](https://github.com/ValveSoftware/gamescope/pull/2393). Requires patch [25](#ordered-shutdown).

<a name="exit-when-empty"></a>**37.** [**Empty-window timeout**](https://github.com/KogasaPls/gamescope/commit/6798c7c0ddb5a0ba0f9ba58341a13a9553b8f4e0) · *Feature*\
With `--exit-when-empty`, Gamescope starts a grace period once the last displayable window closes and exits if none returns, even when a launcher leaves helper processes running. Requires patches [1](#patch-tests), [25](#ordered-shutdown), [34](#track-app-size) and [36](#keep-toplevel-mapped).

<a name="keyboard-pointer-and-clipboard"></a>
## Input and clipboard

### Keyboard and pointer events

<a name="held-button-focus"></a>**3.** [**Pointer focus during drags**](https://github.com/KogasaPls/gamescope/commit/17b40e65632e2fe4fafbcf244bce30a1cc3ddcbf) · *Fix*\
The surface that receives a button press keeps pointer focus until the last held button is released, so drags and popups receive their matching release event.

<a name="modifier-forwarding"></a>**6.** [**Keyboard modifier translation**](https://github.com/KogasaPls/gamescope/commit/d53f02573f8bc82dda97eae523ac65015369ea93) · *Fix*\
Gamescope matches keyboard modifiers and layouts by name when the host and nested keymaps assign them different numeric indexes. Adapted from [bjornmp's PR #2273](https://github.com/ValveSoftware/gamescope/pull/2273) (includes downstream fixes). Requires patch [1](#patch-tests).

<a name="wayland-client-buffer"></a>**17.** [**Wayland event buffering**](https://github.com/KogasaPls/gamescope/blob/10e7f386a1769eb7b8488e1c17106c134ebaa0ab/src/wlserver.cpp#L2045) · *Fix*\
The Wayland event buffer can grow during input bursts so a temporarily busy Xwayland client stays connected (requires Wayland 1.23). Related work on event buffering landed in [Sway #8532](https://github.com/swaywm/sway/pull/8532) and [labwc #3400](https://github.com/labwc/labwc/pull/3400/files).

<a name="pointer-focus-churn"></a>**40.** [**Input focus recovery**](https://github.com/KogasaPls/gamescope/commit/b220b94cc7779eb722177c372a04ca8d95d9700e) · *Fix*\
Gamescope keeps relative pointer motion flowing across host lock changes and releases any held buttons or keys when input focus leaves. Requires patches [3](#held-button-focus), [5](#presentation-feedback-cancel), [26](#wayland-error-shutdown), [35](#output-ring-gate) and [39](#content-type).

<a name="cursor-scaling-and-confinement"></a>
### Cursor scaling

<a name="cursor-surface-scale"></a>**20.** [**Fractional cursor scaling**](https://github.com/KogasaPls/gamescope/commit/bf914392d63ed6a8a4dc05958af49069639dcb1f) · *Fix*\
At fractional scales, Gamescope scales the host cursor and hotspot together, reuses the cursor surface, and retains each cursor buffer until the host releases it. Adapted from [connormclaud's PR #2441](https://github.com/ValveSoftware/gamescope/pull/2441). Requires patch [13](#subsurface-scale).

### Pointer confinement

<a name="confine-region"></a>**4.** [**Pointer confinement regions**](https://github.com/KogasaPls/gamescope/commit/b0cf53b6505a554a1370e13ead44c2d62964ffc0) · *Fix*\
Pointer confinement ignores empty regions and clamps the pointer to a valid point when confinement starts or motion begins outside the region. Requires patch [1](#patch-tests).

<a name="confine-forced-grab"></a>**51.** [**Visible cursor confinement**](https://github.com/KogasaPls/gamescope/commit/b0979c3b88cf78246d7f29d09fa715388159b341) · *Change*\
On Wayland, `--force-grab-cursor` confines a visible cursor to the nested window and locks it only for relative input, leaving the host free to draw the visible cursor on its own hardware plane. On this backend there is no switch to restore upstream’s always-relative behavior. Requires patch [42](#host-xtest-mouse).

<a name="host-clipboard-and-automation"></a>
### Clipboard sharing

<a name="host-selection-sync"></a>**41.** [**Clipboard and primary selection**](https://github.com/KogasaPls/gamescope/blob/4ffadc0d649fe5cf97eefa68efa2daf0ca033a61/src/Backends/WaylandSelection.cpp) · *Feature*\
On a Wayland host with data control, clipboard and primary-selection text are shared automatically. Gamescope reads each new host text selection into the nested session, even without keyboard focus, up to a limit of 4 MiB per transfer. Sharing has no runtime switch. This patch requires `wayland-protocols` 1.39. See [Build and tests](#build-and-tests) for the full stack’s requirements. Requires patches [1](#patch-tests) and [39](#content-type).

### XTEST input bridge

Steam Input can send a controller’s emulated keystrokes and relative mouse movement to the desktop’s Xwayland server. The optional XTEST bridge forwards those controls to the game when Gamescope’s native Wayland window has keyboard focus.

<a name="host-xtest-mouse"></a>**42.** [**Host XTEST input**](https://github.com/KogasaPls/gamescope/blob/99bf817ed1a577ca1695a76a568280eb0a7a2180/src/Backends/HostXTestInput.hpp) · *Feature*\
An experimental bridge for hosts whose Xwayland handles XTEST inside the X server, such as Sway. While Gamescope is focused, it takes over the host's XTEST devices: relative motion and key events from every host XTEST client, including automation and auto-type tools, go to the game instead of the desktop, and every other XTEST request, such as clicks, scrolling, and absolute motion, reaches neither. Enable it at startup with `GAMESCOPE_WAYLAND_XTEST_MOUSE=1` (requires XTEST, RECORD, and XI2). Leave it off where Xwayland sends XTEST input to the compositor through libei, because the game then receives emulated motion twice. The bridge also receives the keyboard and pointer input of host X11 applications, and discards it. Building the patch requires `xcb-record`, `xcb-xinput`, and `xkbcommon` 1.10.0 or newer, whether or not the bridge is enabled at run time. Requires patches [1](#patch-tests), [6](#modifier-forwarding), [17](#wayland-client-buffer), [40](#pointer-focus-churn) and [41](#host-selection-sync).

## Build and tests

Building the full stack requires `wayland-protocols` 1.43 or newer, `wayland-server` 1.23 or newer, `xkbcommon` 1.10.0 or newer, and the `xcb-record` and `xcb-xinput` libraries. A build of the Vulkan layer, which is on by default, also runs the `patch` program.

<a name="patch-tests"></a>**1.** [**Meson patch tests**](https://github.com/KogasaPls/gamescope/commit/b74021ed4976cbdf3d604a9038ef58d334087601) · *Change*\
Meson builds downstream helper tests as a separate target and runs the linked Gamescope binary with `--version` to catch startup failures.

<a name="fast-math-scope"></a>**9.** [**Fast-math compiler scope**](https://github.com/KogasaPls/gamescope/commit/2321ee6037ccbd610f3853afa20d37fe114a4c9b) · *Fix*\
The build restricts fast-math compiler flags to the color lookup-table code so the rest of the compositor and renderer keep standard IEEE floating-point behavior. Adapted from [sharkautarch's PR #1494](https://github.com/ValveSoftware/gamescope/pull/1494).

## Reference

<a name="new-options"></a>
### Runtime switches

#### Launch options

| Setting | Effect | Patch |
| --- | --- | --- |
| `--adaptive-sync` | Enable adaptive sync where available (upstream). On a Wayland host with toplevel tagging, this option also tags the Gamescope window. | [Per-launch adaptive sync](#adaptive-sync-launch-tag) |
| `--exit-when-empty[=seconds]` | Start shutdown after the last displayable window has been gone for this long (default 30 seconds). With the default shutdown grace period, surviving descendants receive SIGKILL 10 seconds later. | [Empty-window timeout](#exit-when-empty) |
| `--force-grab-cursor` | Upstream keeps the pointer in relative mode. On Wayland this fork confines the visible cursor to the window and locks the pointer during relative input. | [Visible cursor confinement](#confine-forced-grab) |
| `--pipewire-capture-fps FPS` | Cap capture cadence independently of display refresh. | [Capture size and rate limits](#pipewire-capture-limits) |
| `--pipewire-capture-size WIDTHxHEIGHT` | Bound the capture size while preserving aspect ratio. Both dimensions must be positive even integers. | [Capture size and rate limits](#pipewire-capture-limits) |
| `--track-app-size` | Follow the focused app's window size. | [Window size tracking](#track-app-size) |

#### Environment variables

| Setting | Effect | Patch |
| --- | --- | --- |
| `GAMESCOPE_GUEST_FRAME_LOG` | Write guest buffer receipt times and frame IDs to a new CSV file at the supplied path. | [Guest and host frame logging](#nested-host-frame-log) |
| `GAMESCOPE_HOST_FRAME_LOG` | Write host submission and presentation timing to a new CSV file at the supplied path. | [Guest and host frame logging](#nested-host-frame-log) |
| `GAMESCOPE_WAYLAND_XTEST_MOUSE=1` | Enable the XTEST input bridge at startup. | [Host XTEST input](#host-xtest-mouse) |
| `gamescope_pipewire_device_local=1` | Set the `pipewire_device_local` console variable at startup. Use `1` or `true` to prefer GPU-local memory, `0` or `false` for host-visible memory. Changing the console variable takes effect the next time PipeWire allocates a capture buffer. | [Device-local capture buffers](#pipewire-device-local) |

#### Console variables

| Setting | Effect | Patch |
| --- | --- | --- |
| `capture_hdr_peak_nits` | Set the source peak for BT.2390 highlight roll-off. Roll-off requires a finite peak above SDR white. | [HDR capture tone mapping](#capture-tonemap) |
| `capture_sdr_white_nits` | Set the luminance mapped to white. The default is 500 nits. | [HDR capture tone mapping](#capture-tonemap) |
| `capture_tonemap_operator` | Choose how BT.2390 rolls off highlights. Use 1 for luma (BT.2020 channel weights, as in the upstream display path), 2 for independent channels, or 3 for the maximum channel (default). Values outside 1–3, including 0, select the maximum channel. | [HDR capture tone mapping](#capture-tonemap) |
| `shutdown_grace_period_ms <ms>` | Set the time before SIGKILL in milliseconds (default 10000). Zero disables the grace period and forced termination. | [Ordered shutdown](#ordered-shutdown) |
| `track_app_size_debug 1` | Log viewport changes. | [Window size tracking](#track-app-size) |
| `wayland_explicit_sync` | Use host DRM synchronization objects when available. Enabled by default. | [Explicit host synchronization](#nested-host-syncobj) |
| `wayland_output_ring_backpressure 0` | Allow reuse when the host holds every output buffer. | [Output buffer backpressure](#output-ring-gate) |

## Source

Each “Requires” list names direct patch prerequisites. A patch can depend on another patch’s code or need its edits to apply the diff cleanly. A standalone topic includes those patches and their prerequisites, so it can also change unrelated behavior.

To use a single change, look for its standalone topic branch under `topic/` in the [fork's branch list](https://github.com/KogasaPls/gamescope/branches). It includes the change's prerequisites from this repository and may start from an earlier upstream revision.

- [Full patch series](https://github.com/KogasaPls/gamescope/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/gamescope/tree/63a2f8408f09225b263fe628441f82d2d63ffc82)
- [Upstream base](https://github.com/ValveSoftware/gamescope/commit/1058731efb46f634d3cec0b354aa2d40ad85b5df)

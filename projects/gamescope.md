<a name="patches-in-this-fork"></a>
# Gamescope

Gamescope is Valve's game compositor. In nested Wayland mode, a game presents frames to Gamescope, and Gamescope presents them in a window managed by the host desktop.

<a name="index"></a>
<a name="bug-fixes"></a>
## Patch topics

<a name="frame-presentation"></a>
<details><summary>

### Frame timing ###

Variable refresh, presentation timestamps, and hints sent to the host desktop.

</summary>

<a name="frame-delivery-and-adaptive-sync"></a>
<a name="nested-wayland-backend"></a>
#### Variable refresh

[FIFO frame pacing](#adaptive-sync-fifo-cap), [Per-launch adaptive sync](#adaptive-sync-launch-tag)

#### Presentation feedback

Wayland presentation feedback records when the host desktop displayed a submitted frame or whether it discarded the frame.

[Feedback cancellation](#presentation-feedback-cancel), [Guest presentation timestamps under VRR](#adaptive-sync-presentation-feedback), [Presentation timing for generated frames](#source-frame-present-timing), [Content-plane feedback](#nested-feedback-content-plane), [Scheduled presentation on nested Wayland](#nested-producer-targets), [Guest and host frame logging](#nested-host-frame-log)

#### Host presentation hints

[Fullscreen tearing hints](#tearing-hints), [Game content type](#content-type)

</details>

<details><summary>

### Rendering and scanout ###

When buffers can be reused, which images the host can display directly, and how Vulkan clients present them.

</summary>

#### Buffer synchronization and reuse

An image that Gamescope has finished rendering can still be in use by the host. Before writing to that buffer again, Gamescope has to wait for the host to release it.

[Framebuffer references during a surface-tree repaint](#child-framebuffer-lock), [Output buffer backpressure](#output-ring-gate), [Explicit host synchronization](#nested-host-syncobj)

#### Direct scanout and compositing

[Framebuffer fallback](#null-fb-present), [Format modifier size checks](#modifier-max-extent), [Scanout format feedback](#nested-scanout-feedback)

#### Vulkan compatibility

[Mesa image import](#rendervulkan-private-booleans), [Vulkan queue dispatch](#wsi-flagged-queues)

</details>

<details><summary>

### Color and capture ###

HDR on the display, SDR screenshots and recordings, and PipeWire stream handling.

</summary>

<a name="color-and-output"></a>
#### Display color and HDR

For nested HDR, Gamescope negotiates color capabilities with the host desktop and advertises supported formats to the game. For washed-out or clipped colors in an SDR recording of an HDR game, see [HDR capture tone mapping](#capture-tonemap).

[Atomic output state](#atomic-output-globals), [Image description cleanup](#image-description-leak), [Image description readiness](#image-description-ready), [Host color capabilities](#color-manager-gate), [Content-driven HDR](#content-driven-hdr), [HDR10 for Vulkan and DXVK](#hdr-offer-from-host)

<a name="capture-and-screenshots"></a>
#### Recording and screenshots

Gamescope can present a game in HDR at its full resolution and refresh rate while producing PipeWire recordings or screenshots at independent settings.

[PipeWire capture pacing](#pipewire-capture-pacing), [Capture size and rate limits](#pipewire-capture-limits), [HDR capture tone mapping](#capture-tonemap)

#### PipeWire buffers and streams

[Stream reconnection](#pipewire-reconnect), [Capture buffer validation](#pipewire-failed-buffers), [Stream shutdown](#pipewire-shutdown), [Device-local capture buffers](#pipewire-device-local), [Asynchronous capture](#pipewire-async-capture)

</details>

<a name="desktop-integration"></a>
<details><summary>

### Windows and processes ###

The outer desktop window, client windows inside it, and session shutdown.

</summary>

<a name="window-management"></a>
<a name="compatibility-with-specific-software"></a>
#### The outer window

The desktop manages Gamescope as a single outer window. A launcher and the game it starts share that window as their individual client windows open and close.

[Fullscreen shortcut guard](#fullscreen-null-connector), [Window size tracking](#track-app-size), [Launcher handoff](#keep-toplevel-mapped)

#### Client windows

[X11 property encoding](#format32-long), [X11 icon validation](#icon-validation), [Fractional-scale positioning](#subsurface-scale), [X11 maximization](#ewmh-maximize-desktop)

#### Process lifetime

[Child process tracking](#proc-stat-parse), [Ordered shutdown](#ordered-shutdown), [Host disconnect handling](#wayland-error-shutdown), [Empty-window timeout](#exit-when-empty)

</details>

<a name="keyboard-pointer-and-clipboard"></a>
<details><summary>

### Input and clipboard ###

Keyboard and pointer routing, cursor confinement, and clipboard or input bridges with the host.

</summary>

#### Keyboard and pointer events

[Pointer focus during drags](#held-button-focus), [Keyboard modifier translation](#modifier-forwarding), [Wayland event buffering](#wayland-client-buffer), [Input focus recovery](#pointer-focus-churn)

#### Cursor scaling and confinement

[Pointer confinement regions](#confine-region), [Fractional cursor scaling](#cursor-surface-scale), [Visible cursor confinement](#confine-forced-grab)

#### Host clipboard and automation

[Clipboard and primary selection](#host-selection-sync), [Host XTEST input](#host-xtest-mouse)

</details>

<details><summary>

### Build and tests ###

Floating-point compiler flags, downstream helper tests, and startup checks.

</summary>

[Meson patch tests](#patch-tests), [Fast-math compiler scope](#fast-math-scope)

</details>

<a name="source-patch-prerequisites"></a>
## Patch application order

Each topic branch includes the patch and its prerequisites from this repository. The branch may start from an earlier upstream revision.

| Position | Patch | Change | Direct prerequisites |
| --- | --- | --- | --- |
| 1 | <a name="patch-tests"></a>[Meson patch tests](https://github.com/KogasaPls/gamescope/commit/5a125c15fca6bf6a3edbc80dfaff07ab1e074eef)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/93e3f465bd765223bfc33313e75a1b7c81b9369b) | Meson builds downstream helper tests as a separate target and runs the linked Gamescope binary with `--version` to catch startup failures. | — |
| 2 | <a name="rendervulkan-private-booleans"></a>[Mesa image import](https://github.com/KogasaPls/gamescope/commit/cdaa2379e6af93373eb75f9174d8273555d0758d)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/524fea0663ef167d323a505497384ba6bb8149ba) | Gamescope matches Mesa's private window-system integration (WSI) structure layout so the driver reads initialized synchronization and scanout flags when importing images.<br>Adapted from [HansKristian-Work's PR #2247](https://github.com/ValveSoftware/gamescope/pull/2247) (also updates the image-create structure) | — |
| 3 | <a name="held-button-focus"></a>[Pointer focus during drags](https://github.com/KogasaPls/gamescope/commit/1f3ff285a2b0c61e626a9e5df0d49fb77af5d86c)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/fccff9d2378cbd7c7f6ac0be2206c4b1871e2e9b) | The surface that receives a button press keeps pointer focus until the last held button is released, so drags and popups receive their matching release event. | — |
| 4 | <a name="confine-region"></a>[Pointer confinement regions](https://github.com/KogasaPls/gamescope/commit/23a3892afc391115373a62e4d7684e1214c59971)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/5313a2e665e3d39a7554741908ae35bb8a3f18ea) | Pointer confinement ignores empty regions and clamps the pointer to a valid point when confinement starts or motion begins outside the region. | [1. Meson patch tests](#patch-tests) |
| 5 | <a name="presentation-feedback-cancel"></a>[Feedback cancellation](https://github.com/KogasaPls/gamescope/commit/2a73322785dcb343bfa0d6336f29ac2d48518863)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/49293e6d5da897ff43b1e271bff89ea0a78810e3) | Destroying a plane cancels its outstanding Wayland presentation-feedback requests so late callbacks cannot access freed memory. | — |
| 6 | <a name="modifier-forwarding"></a>[Keyboard modifier translation](https://github.com/KogasaPls/gamescope/commit/571593b9cb2bd653711ddd0e1488c3ee7af77055)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/5f0eb37b3b12ed7714d2033025c2881605fe1d6e) | Gamescope matches keyboard modifiers and layouts by name when the host and nested keymaps assign them different numeric indexes.<br>Adapted from [bjornmp's PR #2273](https://github.com/ValveSoftware/gamescope/pull/2273) (includes downstream fixes) | [1. Meson patch tests](#patch-tests) |
| 7 | <a name="format32-long"></a>[X11 property encoding](https://github.com/KogasaPls/gamescope/commit/8a6312d386614401fb1cac56830310bd948239cf)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/c2be707326467f1ae215156c525d438469634236) | Format-32 X11 properties are passed to Xlib as arrays of `long`, fixing element spacing and out-of-bounds scalar reads on 64-bit Linux (LP64). | — |
| 8 | <a name="fullscreen-null-connector"></a>[Fullscreen shortcut guard](https://github.com/KogasaPls/gamescope/commit/67433766e6731075f0331652815d38fa27b46e42)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/0933ee56845e3e94b77481fb569de03a5893d61c) | After an output connector is destroyed, Gamescope ignores fullscreen shortcuts for it instead of crashing on the input thread. | — |
| 9 | <a name="fast-math-scope"></a>[Fast-math compiler scope](https://github.com/KogasaPls/gamescope/commit/5d3d600c1e2910f292f86743be6ac0b7c9a4db9c)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/6c87f00a9efff2ade153ec89339bb4d58fe545e9) | The build restricts fast-math compiler flags to the color lookup-table code so the rest of the compositor and renderer keep standard IEEE floating-point behavior.<br>Adapted from [sharkautarch's PR #1494](https://github.com/ValveSoftware/gamescope/pull/1494) | — |
| 10 | <a name="icon-validation"></a>[X11 icon validation](https://github.com/KogasaPls/gamescope/commit/a2b21349a683f4988fc66ceb6d707c5c5adb5190)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/b5395680c3f509e7dca99c2b11abe7f57f720e73) | Gamescope validates X11 window-icon records before reading them and chooses the largest valid icon within the size limit. | [1. Meson patch tests](#patch-tests) |
| 11 | <a name="atomic-output-globals"></a>[Atomic output state](https://github.com/KogasaPls/gamescope/commit/c811abc05f3cab01d91d75bb385849a70d68cf75)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/7e8ee412d2cec30ccf7ffabac5d6a56515b86f17) | The input, capture, and display-timing threads read output dimensions, refresh rate, and HDR state atomically as those values change. | [1. Meson patch tests](#patch-tests) |
| 12 | <a name="null-fb-present"></a>[Framebuffer fallback](https://github.com/KogasaPls/gamescope/commit/9ebb42fca8273c23606c38cbbf22b46e91bb1ba4)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/de678d676c5221c94e8cb7a52695c20fe3268de2) | Gamescope composites layers that lack a backend framebuffer and handles their textures safely when they reach the presentation path. | — |
| 13 | <a name="subsurface-scale"></a>[Fractional-scale positioning](https://github.com/KogasaPls/gamescope/commit/509b54fc3f827985eb51182824f3baf39b5890b5)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/9d0ba1b5cc4094bb2174701ebc8c68b44b7b0f71) | Fractional-scale coordinate conversion preserves negative subsurface positions so layers extending above or left of the output stay in place. | [1. Meson patch tests](#patch-tests) |
| 14 | <a name="image-description-leak"></a>[Image description cleanup](https://github.com/KogasaPls/gamescope/commit/bdf5dc321a27327507faec495ad663fc68b11e54)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/f9fc87a270147a8347ff7ce69b37551c69d1dd8e) | Destroying a Wayland plane releases its current color image description. | — |
| 15 | <a name="image-description-ready"></a>[Image description readiness](https://github.com/KogasaPls/gamescope/commit/25ea8407b4a4590483de503a78475679e675cb8d)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/6468e866a2ed9abadba145973cba4ef8f7a63aa1) | Gamescope waits for the host to accept a Wayland color description before using it and continues presenting if the host rejects it. | — |
| 16 | <a name="pipewire-capture-pacing"></a>[PipeWire capture pacing](https://github.com/KogasaPls/gamescope/blob/7555824c1c396ce2f3c351e828cad02b5204a1ae/src/pipewire_capture_pacing.hpp)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/792783421bb528c1a26f9b99e20415d8c432c627) | PipeWire capture follows the recording client's negotiated frame rate independently of the display refresh rate. | [1. Meson patch tests](#patch-tests) |
| 17 | <a name="wayland-client-buffer"></a>[Wayland event buffering](https://github.com/KogasaPls/gamescope/blob/96df21c91bf46657985ede1d87a9d50ff3db62c1/src/wlserver.cpp#L2045)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/136f8e12009faa7befea413c671dbeb5f346b349) | The Wayland event buffer can grow during input bursts so a temporarily busy Xwayland client stays connected (requires Wayland 1.23).<br>Related work on event buffering landed in [Sway #8532](https://github.com/swaywm/sway/pull/8532) and [labwc #3400](https://github.com/labwc/labwc/pull/3400/files) | — |
| 18 | <a name="modifier-max-extent"></a>[Format modifier size checks](https://github.com/KogasaPls/gamescope/blob/256291ad37be22d9bcbc0975bffa556517e66fb3/src/rendervulkan.cpp#L2311)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/7074a12b153fd50deca6923259608dee3de2b996) | Before allocating a scanout buffer, Gamescope checks the Vulkan image size limit for each DRM format modifier and skips modifiers too small for the requested dimensions.<br>Adapted from [njdom24's PR #2049](https://github.com/ValveSoftware/gamescope/pull/2049) | — |
| 19 | <a name="ewmh-maximize-desktop"></a>[X11 maximization](https://github.com/KogasaPls/gamescope/commit/a91179e8f42b322c80cacce7170ab5d5a359d47c)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/f6877ef961b7fc5c12ff3d1802473dd239bc428e) | Maximized X11 desktop windows fill the output even when they supply size hints and have no Gamescope app ID.<br>Adapted from [eerii's PR #2533](https://github.com/ValveSoftware/gamescope/pull/2533) (desktop-window changes only) | — |
| 20 | <a name="cursor-surface-scale"></a>[Fractional cursor scaling](https://github.com/KogasaPls/gamescope/commit/55e6bf92a055fcd14cce17d304a7fcb53d16ad44)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/ff71d33bcf4a581161b92bbcad7b95863f4266db) | At fractional scales, Gamescope scales the host cursor and hotspot together, reuses the cursor surface, and retains each cursor buffer until the host releases it.<br>Adapted from [connormclaud's PR #2441](https://github.com/ValveSoftware/gamescope/pull/2441) | [13. Fractional-scale positioning](#subsurface-scale) |
| 21 | <a name="pipewire-reconnect"></a>[Stream reconnection](https://github.com/KogasaPls/gamescope/commit/40f74235367103bdeb564029378e175348e60210)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/617ae6370729cbbeeee7f4e0f02b885618a731cd) | When a PipeWire stream fails or is removed, Gamescope recreates it under the original node name so consumers looking it up by name can reconnect.<br>Adapted from [unsound-mint's PR #2522](https://github.com/ValveSoftware/gamescope/pull/2522) | [16. PipeWire capture pacing](#pipewire-capture-pacing) |
| 22 | <a name="pipewire-failed-buffers"></a>[Capture buffer validation](https://github.com/KogasaPls/gamescope/commit/e092a80f58f40417c288543e5ceb23b465c46660)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/c0cf9f34316770ef56b48e643455a1944c401d9d) | If an individual capture buffer fails to initialize, Gamescope withholds it so the stream can continue using the remaining buffers.<br>Adapted from [Danielslay86's PR #2460](https://github.com/ValveSoftware/gamescope/pull/2460) | [21. Stream reconnection](#pipewire-reconnect) |
| 23 | <a name="pipewire-shutdown"></a>[Stream shutdown](https://github.com/KogasaPls/gamescope/commit/3f82127b253f9fc068b0b6fb834037ca0f17669d)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/9d824611cc1ff15a0c5980d1ca8bc0c1b46bd725) | Gamescope stops the PipeWire thread before tearing down the backend so a late format renegotiation cannot touch a destroyed backend. | [21. Stream reconnection](#pipewire-reconnect) |
| 24 | <a name="proc-stat-parse"></a>[Child process tracking](https://github.com/KogasaPls/gamescope/commit/446b092da4b41fa2e78737a86dcf5124b36183e9)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/41612ff23a1dfdff91a4ac6508c315aec745ee1c) | Process tracking handles executable names containing spaces or parentheses and distinguishes zombie processes from multithreaded processes still running.<br>Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files) (process-tracking changes only) | [1. Meson patch tests](#patch-tests) |
| 25 | <a name="ordered-shutdown"></a>[Ordered shutdown](https://github.com/KogasaPls/gamescope/commit/4c82aa58c1c72b309e0b10ef94d79b6b6b58bb97)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/ea979ca27b2d5066dde082a2b8df2e8b4a5a1ea4) | On shutdown, Gamescope asks launched processes to exit while Xwayland is still running; a timeout or a second termination signal forces immediate exit.<br>Adapted from [connormclaud's PR #2498](https://github.com/ValveSoftware/gamescope/pull/2498/files) | [1. Meson patch tests](#patch-tests), [24. Child process tracking](#proc-stat-parse) |
| 26 | <a name="wayland-error-shutdown"></a>[Host disconnect handling](https://github.com/KogasaPls/gamescope/commit/edf506b6963b9ebc2ad78cf0ce92b2e72c046d96)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/0caf520008c4a81e7e24fda7ee0e58d8f60e3084) | If the host Wayland connection drops, Gamescope starts an orderly shutdown and releases host-held buffers so clients can keep presenting during the grace period.<br>Adapted from [adamsjo95's PR #2393](https://github.com/ValveSoftware/gamescope/pull/2393) | [25. Ordered shutdown](#ordered-shutdown) |
| 27 | <a name="wsi-flagged-queues"></a>[Vulkan queue dispatch](https://github.com/KogasaPls/gamescope/commit/87892b447532b6a7d418450599670a05846739f9)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/0f46e9267bc6a43e1051c99b9ffe2386c40fc04a) | The Vulkan WSI layer registers and tears down queues created with flags so clients keep a valid dispatch table on their first presentation.<br>Backported from [briansperling's vkroots PR #17](https://github.com/Joshua-Ashton/vkroots/pull/17) | — |
| 28 | <a name="adaptive-sync-fifo-cap"></a>[FIFO frame pacing](https://github.com/KogasaPls/gamescope/blob/78575f7c33cde582779bb0b537184667c688b303/src/vrr_fifo_latch.hpp)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/7d3f12708cbb042bb31ab06de65775ca30e3f7b8) | While variable refresh is active, Gamescope takes at most one queued FIFO frame per window in each refresh cycle. | [1. Meson patch tests](#patch-tests) |
| 29 | <a name="adaptive-sync-presentation-feedback"></a>[Guest presentation timestamps under VRR](https://github.com/KogasaPls/gamescope/blob/8e55d625f02a95ce5c49aa84613db5a3d178bbf4/src/steamcompmgr.cpp#L8556)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/34bcf58da6e644cd543fbb36a39c9b80e6efd3f2) | When a frame becomes ready between timer ticks under variable refresh, Gamescope gives the guest a current presentation estimate and reports a refresh interval of zero. | — |
| 30 | <a name="child-framebuffer-lock"></a>[Framebuffer references during a surface-tree repaint](https://github.com/KogasaPls/gamescope/blob/8ac3677b54bc3ca0da43c6b4819730b58a47597e/src/backend.cpp#L84)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/8ec55c698e50653d1a00a9dcc0ef97fc7f3e5a09) | Gamescope reuses the Wayland lock when a repaint takes or releases a client framebuffer reference. Other threads acquire the lock before touching the buffer, so repainting a child surface can proceed without locking the same mutex twice. | — |
| 31 | <a name="source-frame-present-timing"></a>[Presentation timing for generated frames](https://github.com/KogasaPls/gamescope/blob/849732072bc2f911311acf84b6e8e3c30e6d3861/layer/gamescope_frame_generation.h)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/17ca5ecf65a250a6f0ff382f6bbe7e0d1dcbd957) | A frame generator can give the Vulkan layer a relative target for each interpolated frame. Gamescope measures each target from the last application frame, so a sequence of generated frames shares one timing reference. | — |
| 32 | <a name="color-manager-gate"></a>[Host color capabilities](https://github.com/KogasaPls/gamescope/commit/e66ab1d863004ae675bc3c4b0a326956029e6896)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/4a6c751638ad825fa4205f2b4ff900336a3222d0) | Gamescope checks the host's advertised color-management features individually so nested HDR works on desktops implementing only the subset Gamescope needs. | [1. Meson patch tests](#patch-tests), [10. X11 icon validation](#icon-validation), [15. Image description readiness](#image-description-ready), [20. Fractional cursor scaling](#cursor-surface-scale) |
| 33 | <a name="content-driven-hdr"></a>[Content-driven HDR](https://github.com/KogasaPls/gamescope/commit/0228620cc0ce9c3f3b211d317dd6716c30fecb93)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/813ba2bb62ecc82786577774a3870f8c26728531) | Nested Wayland output follows the content's HDR state and requests a fresh frame when the transfer function changes. | — |
| 34 | <a name="track-app-size"></a>[Window size tracking](https://github.com/KogasaPls/gamescope/commit/262217a4e094e16d8fa247e9d2a75077565d95be)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/0bff071d0f60090f671e6ee473caf21477415b74) | With `--track-app-size`, the floating outer window resizes to match the focused client window (implying `--max-scale 1`). | [1. Meson patch tests](#patch-tests), [12. Framebuffer fallback](#null-fb-present), [23. Stream shutdown](#pipewire-shutdown) |
| 35 | <a name="output-ring-gate"></a>[Output buffer backpressure](https://github.com/KogasaPls/gamescope/blob/010b1d42cc32dfc8c5e36e0bf58fdd82aad80de3/src/output_ring.hpp)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/207a1b7e90b9a185a84eff12a6a7b7ec2d5c5fe7) | If the host still holds every composited output buffer, Gamescope skips rendering a new composited frame so it does not overwrite an image the host is still displaying. | [1. Meson patch tests](#patch-tests), [13. Fractional-scale positioning](#subsurface-scale), [33. Content-driven HDR](#content-driven-hdr), [34. Window size tracking](#track-app-size) |
| 36 | <a name="keep-toplevel-mapped"></a>[Launcher handoff](https://github.com/KogasaPls/gamescope/commit/a6714ed10bacea59147750e8dd23d35d70f39e8c)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/d6e0f2af991e466a04e5621121e316635b3131c4) | Gamescope keeps its outer window mapped with a black frame when no client window is focused, preserving its tile in a tiling desktop between a launcher closing and the game opening. | [34. Window size tracking](#track-app-size) |
| 37 | <a name="exit-when-empty"></a>[Empty-window timeout](https://github.com/KogasaPls/gamescope/commit/cb54137af68d932ac430a7a897bf91ebf554756b)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/39f0ad7a33d7f272ec1a51b2cd3615ee1d18da7d) | With `--exit-when-empty`, Gamescope starts a grace period once the last displayable window closes and exits if none returns, even when a launcher leaves helper processes running. | [1. Meson patch tests](#patch-tests), [25. Ordered shutdown](#ordered-shutdown), [34. Window size tracking](#track-app-size), [36. Launcher handoff](#keep-toplevel-mapped) |
| 38 | <a name="tearing-hints"></a>[Fullscreen tearing hints](https://github.com/KogasaPls/gamescope/commit/4644cf44d32ed5132628536641428ba1a63e8451)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/95df3205f502e54a51097870d55d7a10ce5adfe8) | For fullscreen frames, Gamescope forwards the client's tearing preference through `wp_tearing_control_v1`, allowing `--immediate-flips` to take effect on supporting Wayland hosts. | [14. Image description cleanup](#image-description-leak), [31. Presentation timing for generated frames](#source-frame-present-timing), [32. Host color capabilities](#color-manager-gate), [34. Window size tracking](#track-app-size) |
| 39 | <a name="content-type"></a>[Game content type](https://github.com/KogasaPls/gamescope/commit/9a3432650d4bd4dec0345492f26a9f1f50d037c8)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/5de4ea32c218a18455a2c4f7f68c7c6b5846abeb) | Gamescope marks its outer window as game content through `wp_content_type_v1` so the host desktop can use that hint when choosing scheduling or refresh policy. | [38. Fullscreen tearing hints](#tearing-hints) |
| 40 | <a name="pointer-focus-churn"></a>[Input focus recovery](https://github.com/KogasaPls/gamescope/commit/9ce82011bbd3e02bdabd584e5c06ed462069494f)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/cdf5733a2140ee0d83687bd7f01af015d43a2a87) | Gamescope keeps relative pointer motion flowing across host lock changes and releases any held buttons or keys when input focus leaves. | [3. Pointer focus during drags](#held-button-focus), [5. Feedback cancellation](#presentation-feedback-cancel), [26. Host disconnect handling](#wayland-error-shutdown), [35. Output buffer backpressure](#output-ring-gate), [39. Game content type](#content-type) |
| 41 | <a name="host-selection-sync"></a>[Clipboard and primary selection](https://github.com/KogasaPls/gamescope/blob/82b3efba0fd8f90b46145b0356094e57a14c70bf/src/Backends/WaylandSelection.cpp)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/d91f52c5424dea6f6397e0da4ffe2a9746803f25) | Host applications and nested clients share clipboard and primary-selection text through Wayland data control (requires `wayland-protocols` 1.39 or newer at build time). | [1. Meson patch tests](#patch-tests), [39. Game content type](#content-type) |
| 42 | <a name="host-xtest-mouse"></a>[Host XTEST input](https://github.com/KogasaPls/gamescope/blob/56f366ab4325e69ebf3047357ec73206dfc6f7be/src/Backends/HostXTestInput.hpp)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/ed463737b2468c6d7ba007853ee721b7099da891) | An experimental XTEST bridge forwards relative motion and key events from host XTEST clients while Gamescope is focused. Enable it at startup with `GAMESCOPE_WAYLAND_XTEST_MOUSE=1` (requires XTEST, RECORD, and XI2). | [1. Meson patch tests](#patch-tests), [6. Keyboard modifier translation](#modifier-forwarding), [17. Wayland event buffering](#wayland-client-buffer), [40. Input focus recovery](#pointer-focus-churn), [41. Clipboard and primary selection](#host-selection-sync) |
| 43 | <a name="adaptive-sync-launch-tag"></a>[Per-launch adaptive sync](https://github.com/KogasaPls/gamescope/blob/cebf00c69fbaac99f96088930095c443e16527b4/src/Backends/WaylandBackend.cpp#L2272)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/442d7c2db1355517e5d51ea857a6734b3677e0d0) | With `--adaptive-sync`, Gamescope tags its outer Wayland window when creating it so a host supporting toplevel tagging can match the `adaptive-sync` tag in a [per-window VRR rule](../features/adaptive-sync.md). | [41. Clipboard and primary selection](#host-selection-sync) |
| 44 | <a name="pipewire-capture-limits"></a>[Capture size and rate limits](https://github.com/KogasaPls/gamescope/commit/7c76ad8dd5e52edaa165120a4a99811a6f23b929)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/077e450ba2d374807a5be51a3cb946b106e45904) | The `--pipewire-capture-size` and `--pipewire-capture-fps` options cap the stream's dimensions and frame rate while the game keeps its own display resolution and refresh rate. | [16. PipeWire capture pacing](#pipewire-capture-pacing), [23. Stream shutdown](#pipewire-shutdown), [34. Window size tracking](#track-app-size) |
| 45 | <a name="pipewire-device-local"></a>[Device-local capture buffers](https://github.com/KogasaPls/gamescope/blob/9e9ae1d9fdefceff5bd0ed0b7610db755c90a52b/src/pipewire_device_local.hpp)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/74afd1f2280c306fb824d16cabf6b85d5f16bd9e) | With `gamescope_pipewire_device_local=1`, direct PipeWire DMA-BUF capture prefers GPU-local textures and falls back to host-visible memory when needed. | [22. Capture buffer validation](#pipewire-failed-buffers), [44. Capture size and rate limits](#pipewire-capture-limits) |
| 46 | <a name="pipewire-async-capture"></a>[Asynchronous capture](https://github.com/KogasaPls/gamescope/commit/c71adaaabbd2222cc7b202fe65fcb4ecd31a2086)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/56f8a9ace5a0c3a1a17d37c52f571f0ff9a82120) | The PipeWire worker publishes completed capture frames asynchronously so Gamescope can keep processing display events while the GPU finishes the copy. | [44. Capture size and rate limits](#pipewire-capture-limits) |
| 47 | <a name="hdr-offer-from-host"></a>[HDR10 for Vulkan and DXVK](https://github.com/KogasaPls/gamescope/blob/19c1dd7fdd61d9b35238ccab5fe983d04e684b63/src/hdr_client_offer.hpp)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/c6c27d087b6a99f42bc125a401948f67030c9554) | When HDR is enabled and the host accepts HDR10, Gamescope offers HDR10 to Vulkan and DXVK clients even if the host initially prefers SDR. | [1. Meson patch tests](#patch-tests), [7. X11 property encoding](#format32-long), [32. Host color capabilities](#color-manager-gate), [42. Host XTEST input](#host-xtest-mouse) |
| 48 | <a name="capture-tonemap"></a>[HDR capture tone mapping](https://github.com/KogasaPls/gamescope/commit/d3e8a66cc97e7cfec7dda4a34cb7b02dc7893b42)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/79f5d5dce2d601d3e8a871c53832cf81cf24655b) | For HDR content, console variables set the SDR white level and BT.2390 highlight roll-off used in PipeWire recordings and screenshots. | [1. Meson patch tests](#patch-tests), [21. Stream reconnection](#pipewire-reconnect), [45. Device-local capture buffers](#pipewire-device-local), [47. HDR10 for Vulkan and DXVK](#hdr-offer-from-host) |
| 49 | <a name="nested-scanout-feedback"></a>[Scanout format feedback](https://github.com/KogasaPls/gamescope/blob/2754804e269da4515d9dd2d01e739d882b69ad50/src/dmabuf_feedback_helpers.hpp)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/2fd11b43454ae8599bbdb8440f158cda7f661e0d) | The client supplying the visible buffer receives the host's per-surface scanout formats so it can allocate images eligible for direct scanout. | [1. Meson patch tests](#patch-tests), [4. Pointer confinement regions](#confine-region), [47. HDR10 for Vulkan and DXVK](#hdr-offer-from-host) |
| 50 | <a name="nested-feedback-content-plane"></a>[Content-plane feedback](https://github.com/KogasaPls/gamescope/commit/eab7ad7a4f202f950b21e63496e97a15b6e15612)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/bf5b7bf7fcbce141b6570247f79efa14614070f1) | Gamescope requests presentation feedback on the surface carrying the game image, so upscaled and letterboxed games still receive timestamps and adaptive-sync reports when the image is not on the outer window's main surface. | [42. Host XTEST input](#host-xtest-mouse) |
| 51 | <a name="confine-forced-grab"></a>[Visible cursor confinement](https://github.com/KogasaPls/gamescope/commit/fb45bf621cf982a515e272cc99dbad91f741f6e8)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/e18ece9d1d932a4488b032d71b6b91b223bb6b1c) | On Wayland, `--force-grab-cursor` confines a visible cursor to the nested window and locks it only for relative input, leaving the host free to draw the visible cursor on its own hardware plane. | [42. Host XTEST input](#host-xtest-mouse) |
| 52 | <a name="nested-producer-targets"></a>[Scheduled presentation on nested Wayland](https://github.com/KogasaPls/gamescope/blob/5c8f2083ecf9b6c21b8e818c3e59c9e145666e39/src/Utils/PresentTiming.h#L57)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/12dba091b43fe2f4a9d82ea2dfc295c86c047a07) | When a producer supplies a presentation target, Gamescope uses the host's refresh feedback to hold the image until the appropriate refresh. A deferred FIFO image keeps its place only while the window still has a latch available for that refresh. | [28. FIFO frame pacing](#adaptive-sync-fifo-cap), [29. Guest presentation timestamps under VRR](#adaptive-sync-presentation-feedback), [50. Content-plane feedback](#nested-feedback-content-plane) |
| 53 | <a name="nested-host-syncobj"></a>[Explicit host synchronization](https://github.com/KogasaPls/gamescope/commit/8b7b28dd235d3d5b67a25c225f8fdf07251c7951)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/7514546d4ee4e912b4a25a46741cf5f4dc36f9a0) | On hosts supporting DRM synchronization objects, Gamescope passes per-frame acquire and release points that mark when the host can read the buffer and when Gamescope can reuse it. | [36. Launcher handoff](#keep-toplevel-mapped), [43. Per-launch adaptive sync](#adaptive-sync-launch-tag), [49. Scanout format feedback](#nested-scanout-feedback), [50. Content-plane feedback](#nested-feedback-content-plane) |
| 54 | <a name="nested-host-frame-log"></a>[Guest and host frame logging](https://github.com/KogasaPls/gamescope/commit/44bea2a8d12287e1d56b7bdb9123dd55beec1036)<br>[Topic branch](https://github.com/KogasaPls/gamescope/tree/5d88f7ad878fc864b75956ab1410be06247e24f0) | Gamescope records host submissions and presentation results in one CSV file and can record incoming guest frames in another. Matching frame IDs connect a guest buffer commit to the host presentation for timing analysis. | [52. Scheduled presentation on nested Wayland](#nested-producer-targets), [53. Explicit host synchronization](#nested-host-syncobj) |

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

- [Full patch series](https://github.com/KogasaPls/gamescope/tree/patched/full-stack)
- [Cataloged revision](https://github.com/KogasaPls/gamescope/tree/44bea2a8d12287e1d56b7bdb9123dd55beec1036)
- [Upstream base](https://github.com/ValveSoftware/gamescope/commit/b1cc416f924d26bd65b773b4bc44e93bbf89ed83)

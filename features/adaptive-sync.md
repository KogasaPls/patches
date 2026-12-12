# Per-launch adaptive sync

Sway can reserve variable refresh rate (VRR) for selected fullscreen applications while keeping the desktop and other fullscreen apps at fixed refresh. On its Wayland backend, Gamescope marks its outer window with the `adaptive-sync` tag when launched with `--adaptive-sync`, allowing a Sway window rule to grant VRR permission to that launch.

## Requirements

| Component | Required behavior |
| --- | --- |
| [Gamescope launch tag](../projects/gamescope.md#adaptive-sync-launch-tag) | Sends the `adaptive-sync` tag at the first configure on hosts supporting `xdg-toplevel-tag-v1`. |
| [Sway per-window permission](../projects/sway.md#adaptive-sync-opt-in) | Under `adaptive_sync auto`, enables VRR only for permitted fullscreen windows on the active workspace while the session is unlocked. Includes [cursor pacing](../projects/sway.md#vrr-cursor-pacing). |
| [wlroots scene-content query](../projects/wlroots.md#scene-content-changes) | Required to build Sway's cursor-pacing patch, which distinguishes new scene content from cursor-only updates. |

<a name="select-requesting-windows"></a>

## Configure Sway

Replace `<output>` with the name of a VRR-capable display from `swaymsg -t get_outputs`:

```sway
output <output> adaptive_sync auto
for_window [app_id="^gamescope$" tag="^adaptive-sync$"] allow_adaptive_sync yes
```

Permission follows a mapped window between workspaces and displays. When the window unmaps, Sway clears the permission. On the next map, the rule runs again against the window’s current app ID and tag.

## Launch and verify

Run the game in a fullscreen Gamescope Wayland window (replace `GAME` with its executable and arguments):

```sh
gamescope --backend wayland --fullscreen --adaptive-sync -- GAME
```

Gamescope reads the `adaptive_sync` console variable when it creates an outer window and sends the tag at that window’s first configure. A window created later uses the value in effect at its own creation. Existing windows keep their original tag state.

| Command | Field to check | What it shows |
| --- | --- | --- |
| `swaymsg -t get_tree` | `allow_adaptive_sync` | Whether the window rule granted VRR permission to the Gamescope container. |
| `swaymsg -t get_outputs` | `adaptive_sync_status` | Whether VRR is currently active on the display. |

## Check the frame limit

Gamescope’s [frame limiter](../projects/gamescope.md#nested-connector-timing) can target a rate just below the display’s refresh rate when VRR is active. This example requests 143 FPS on a 144 Hz display.

```sh
gamescope --backend wayland --fullscreen --adaptive-sync --framerate-limit 143 -- GAME
```

Check Gamescope’s log for the requested and effective limits. The effective limit can change when the host starts reporting variable refresh. Fixed refresh uses whole refresh intervals.

| Requested limit | VRR (144 Hz maximum) | Fixed 144 Hz |
| --- | --- | --- |
| 143 FPS | 143 FPS | 144 FPS |
| 60 FPS | 60 FPS | 72 FPS |

These are pacing limits. The game can run more slowly if it takes longer to render a frame.

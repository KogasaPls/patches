# Per-launch adaptive sync

Sway can reserve variable refresh rate (VRR) for selected fullscreen games while keeping the desktop and other fullscreen apps at fixed refresh. On its native Wayland backend, Gamescope marks its outer window with the `adaptive-sync` tag when launched with `--adaptive-sync`, allowing a Sway window rule to grant VRR permission to that launch.

## Requirements

| Component | Required behavior |
| --- | --- |
| [Gamescope launch tag](../projects/gamescope.md#adaptive-sync-launch-tag) | Sets the `adaptive-sync` tag at window creation on hosts supporting `xdg-toplevel-tag-v1`. |
| [Sway per-window permission](../projects/sway.md#adaptive-sync-opt-in) | Under `adaptive_sync auto`, enables VRR only for permitted fullscreen windows on the active workspace while the session is unlocked. Includes [cursor pacing](../projects/sway.md#vrr-cursor-pacing). |
| [wlroots scene-content query](../projects/wlroots.md#scene-content-changes) | Required to build Sway's cursor-pacing patch, which distinguishes new scene content from cursor-only updates. |

<a name="select-requesting-windows"></a>

## Configure Sway

Replace `<output>` with the name of a VRR-capable display from `swaymsg -t get_outputs`:

```sway
output <output> adaptive_sync auto
for_window [app_id="^gamescope$" tag="^adaptive-sync$"] allow_adaptive_sync yes
```

Use `adaptive_sync auto` rather than `on`, which forces VRR unconditionally (see [Sway's output policy](https://github.com/KogasaPls/sway/blob/23c8aaad15aa1f653fa3fe43a4aab25b8dc084d5/sway/sway-output.5.scd)), and remove any broader `gamescope` rule that would also match untagged windows.

## Launch and verify

Run the game in a fullscreen Gamescope Wayland window (replace `GAME` with its executable and arguments):

```sh
gamescope --backend wayland --fullscreen --adaptive-sync -- GAME
```

Omit `--adaptive-sync` for launches that should stay on fixed refresh. The tag is set once when the outer window is created; changing Gamescope's runtime preference later does not retag an existing window.

| Command | Field to check | What it shows |
| --- | --- | --- |
| `swaymsg -t get_tree` | `allow_adaptive_sync` | Whether the window rule granted VRR permission to the Gamescope container. |
| `swaymsg -t get_outputs` | `adaptive_sync_status` | Whether VRR is currently active on the display. |

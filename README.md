# Blinds Helper

A Home Assistant helper integration for blinds/curtains that report the wrong
state — like *Switch as X*, but for misbehaving covers.

If your blind says it is **open when it is actually closed** (or reports the
position inverted, so 25% open is really 75% open), this integration lets you
wrap that cover entity in a new, correctly-behaving cover entity and then use
the new one in your dashboards and automations. All commands are forwarded to
the original entity unchanged — only the reported state is remapped.

## Remapping options

Each behavior can be toggled independently, both when creating the helper and
later via **Configure**:

| Option | Effect |
|---|---|
| Invert open/closed state | Swaps the reported `open` and `closed` states |
| Open/close command behavior | **Normal** sends `open`/`close` as-is; **Reversed** sends `close` when `open` is requested and vice versa; **Use set position** sends `set_cover_position` 100% for open and 0% for close (for devices with broken open/close commands that support moving to a position) |
| Invert reported position | Reverses the position percentage (25% → 75%) |
| Invert set-position commands | Reverses the position sent to the device when moving it to a position (enable this if "invert reported position" alone makes set-position land in the wrong spot). Also applies to open/close when "Use set position" is selected |
| Invert opening/closing direction | Swaps the reported `opening` and `closing` states |

Unless otherwise configured above, all commands (including stop and tilt
commands) are forwarded to the source entity unchanged.

## Installation

### HACS (custom repository)

1. In HACS, go to **Integrations** → the three-dot menu → **Custom repositories**.
2. Add this repository URL with category **Integration**.
3. Install **Blinds Helper** from HACS.
4. Restart Home Assistant.

### Manual

1. Copy the `custom_components/blinds_helper` folder into your Home Assistant
   `config/custom_components/` directory.
2. Restart Home Assistant.

## Usage

1. Go to **Settings → Devices & Services → Helpers**.
2. Click **Create Helper** and choose **Blinds Helper**.
3. Enter a name, pick the misbehaving cover entity, and enable the inversions
   you need.
4. A new cover entity appears (attached to the same device). Use this new
   entity everywhere and optionally **disable the original entity** to avoid
   duplicates.
5. If behavior still isn't right, open the helper from the Integrations page
   and click **Configure** to change the mapping — no restart needed.

## License

[MIT](LICENSE) — free to use, modify, and distribute for any purpose.

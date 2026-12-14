<p align="center">
  <img src="custom_components/koreader/brand/logo@2x.png" alt="KOReader" height="128">
</p>

# KOReader — Home Assistant Integration

[![Tests](https://github.com/ishimarumakoto/ha-koreader/actions/workflows/tests.yml/badge.svg)](https://github.com/ishimarumakoto/ha-koreader/actions/workflows/tests.yml)
[![Hassfest](https://github.com/ishimarumakoto/ha-koreader/actions/workflows/hassfest.yml/badge.svg)](https://github.com/ishimarumakoto/ha-koreader/actions/workflows/hassfest.yml)
[![HACS](https://github.com/ishimarumakoto/ha-koreader/actions/workflows/validate.yml/badge.svg)](https://github.com/ishimarumakoto/ha-koreader/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/ishimarumakoto/ha-koreader?sort=semver)](https://github.com/ishimarumakoto/ha-koreader/releases)
[![Downloads](https://img.shields.io/github/downloads/ishimarumakoto/ha-koreader/total)](https://github.com/ishimarumakoto/ha-koreader/releases)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.1.0%2B-18BCF2?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![License](https://img.shields.io/github/license/ishimarumakoto/ha-koreader)](LICENSE)

Native Home Assistant integration for **KOReader** running on a Kindle (or any KOReader
device). It ingests reading and device **telemetry** and lets you **control the device**
— frontlight, warmth, wifi, page turns, on-screen messages and more — straight from
Home Assistant.

> **This is a fork of [hudsonbrendon/ha-koreader](https://github.com/hudsonbrendon/ha-koreader)
> with multi-reader support.** You can add the integration more than once and give each
> reader a name: every reader gets its own webhook, its own device and its own entities.
> Use it for several KOReader devices, or for several people sharing one Kindle with
> [KOReader_MultiUser](https://github.com/artemartemenko/KOReader_MultiUser.koplugin)
> profiles. See [Multiple readers](#multiple-readers). Everything else works as upstream.

Companion KOReader plugin: **[hatelemetry.koplugin](https://github.com/hudsonbrendon/hatelemetry.koplugin)**
— sends the telemetry snapshot and applies the commands on the device.

## How it works

On each check-in (page turn, wake-up, or a periodic loop) the plugin sends a snapshot
to Home Assistant. There are two modes:

- **Webhook (native, recommended)** — this integration receives the snapshot, exposes
  every entity below, and sends control commands back to the device in the webhook
  response. Full telemetry **and** control.
- **REST (legacy)** — the plugin writes sensors directly to Home Assistant's
  `/api/states` using a long-lived token. Telemetry only; no control from Home Assistant.

> **e-ink note:** commands only reach the device on its next check-in with WiFi on —
> they are not instant while the screen is off.

## Installation (HACS)

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=ishimarumakoto&repository=ha-koreader&category=integration)
[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=koreader)

1. HACS → Integrations → ⋮ → **Custom repositories**
2. Add `https://github.com/ishimarumakoto/ha-koreader` as type **Integration**
3. Install **KOReader** and restart Home Assistant
4. Settings → Devices & Services → **Add integration** → **KOReader**
5. Enter a **name** for the reader (for example `Kindle`). It becomes the device name and
   the start of every entity id (`Kindle` → `sensor.kindle_progress`). Keep the default
   `KOReader` to get the same entity ids as upstream (`sensor.koreader_progress`).
6. Home Assistant shows the **webhook URL**. Copy the id at the end of it.

To see the URL again later: open the entry's ⋮ menu → **Reconfigure**. The id does not change.

## Plugin setup

Install **[hatelemetry.koplugin](https://github.com/hudsonbrendon/hatelemetry.koplugin)**
on the device (copy the folder into `koreader/plugins/`), then edit its `ha_config.lua`:

- **Webhook mode:** set `webhook_id` to the copied id, set `host` / `port` / `https`, and
  leave `token = ""`.
- **REST mode:** leave `webhook_id` empty and set `token` to a Home Assistant long-lived
  access token.

Restart KOReader to load the plugin, then enable it in **Tools → HA Telemetry** (tick
**Send telemetry on sleep/wake & open/close**; it is off by default). **Test connection**
only checks the REST mode; in webhook mode open a book and check the device in Home Assistant.

## Multiple readers

Add the integration once per reader, each time with a different name. Each entry has its
own webhook id, device and entities, so readers never overwrite each other.

| Name entered | Device | Example entity ids |
|---|---|---|
| `Kindle Alex` | Kindle Alex | `sensor.kindle_alex_progress`, `sensor.kindle_alex_book_title` |
| `Kindle Sam` | Kindle Sam | `sensor.kindle_sam_progress`, `sensor.kindle_sam_book_title` |

A name that is already used is refused. To rename a reader later, rename the device in
Home Assistant (and its entity ids, if you want them to match).

### Several devices

Install the plugin on each device and put that reader's `webhook_id` in the device's
`ha_config.lua`. Nothing else changes.

### Several people on one Kindle (KOReader_MultiUser)

[KOReader_MultiUser](https://github.com/artemartemenko/KOReader_MultiUser.koplugin) gives
every person a KOReader profile with their own settings, history and reading progress.
The plugin is installed once and shared by all profiles; its `ha_config.lua` picks the
webhook of the active profile from the `MULTIUSER_CURRENT` global that MultiUser sets at
start-up (`"default"` is the first profile, even after you rename it):

```lua
-- koreader/plugins/hatelemetry.koplugin/ha_config.lua
local webhooks = {
    ["default"] = "webhook-id-of-kindle-alex", -- first profile (renamed to Alex)
    ["Sam"]  = "webhook-id-of-kindle-sam",
}
local profile = rawget(_G, "MULTIUSER_CURRENT") or "default"
return {
    host = "192.168.1.10",   -- your Home Assistant
    port = 8123,
    https = false,
    webhook_id = webhooks[profile] or "",
    token = "",
}
```

A full sample is in [`docs/koreader/ha_config.multiuser.lua`](docs/koreader/ha_config.multiuser.lua).

Then, **in every profile**:

1. Tools → **HA Telemetry** → tick **Send telemetry on sleep/wake & open/close**
   (and **Periodic updates while awake** if you want regular updates). These options are
   saved per profile, so each profile needs them once.
2. Open a book. The profile's device in Home Assistant fills in.

Notes:

- Switching profile restarts KOReader, so the new profile's webhook is used straight away.
- The previous profile does not send a final "stopped reading" on a switch; its device
  goes offline, and its **Reading** turns off, after the connectivity timeout (15 minutes).
- Device-wide values (battery, charging, wifi) are reported by whichever profile is active.
- **Test connection** only checks the legacy token mode. In webhook mode it reports
  "token is not set" even when everything works; open a book and check the device instead.
- To keep reading progress separate on the same book file, set **Settings → Document →
  Book metadata location → ./docsettings** in every profile.

## Upgrading from upstream

Entries created with the upstream integration keep working: their device stays named
`KOReader` and their entity ids do not change. New entries use the name you enter.

## Sensors

| Entity | Description |
|---|---|
| `sensor.koreader_battery` | Battery level (%) |
| `sensor.koreader_book_title` | Current book title |
| `sensor.koreader_book_author` | Current book author |
| `sensor.koreader_book_series` | Book series / collection |
| `sensor.koreader_book_format` | File format (EPUB, PDF, …) |
| `sensor.koreader_book_language` | Book language |
| `sensor.koreader_chapter` | Current chapter |
| `sensor.koreader_progress` | Reading progress (%) |
| `sensor.koreader_current_page` | Current page |
| `sensor.koreader_total_pages` | Total pages |
| `sensor.koreader_pages_left` | Pages left in the book |
| `sensor.koreader_pages_left_in_chapter` | Pages left in the current chapter |
| `sensor.koreader_time_to_finish_book` | Estimated time to finish the book (min) |
| `sensor.koreader_time_to_finish_chapter` | Estimated time to finish the chapter (min) |
| `sensor.koreader_reading_speed` | Reading speed (pages/h) |
| `sensor.koreader_reading_time_today` | Reading time today (min) |
| `sensor.koreader_pages_read_today` | Pages read today |
| `sensor.koreader_session_time` | Current session time (min) |
| `sensor.koreader_total_reading_time` | Lifetime reading time for the book (min) |
| `sensor.koreader_annotations` | Number of highlights / notes (combined) |
| `sensor.koreader_highlights` | Highlights only |
| `sensor.koreader_notes` | Notes only |
| `sensor.koreader_last_check_in` | Timestamp of the last telemetry check-in (HA clock) |
| `sensor.koreader_estimated_finish_date` | Projected finish date/time at the current pace |

Sensors keep the last reported values while the reader sleeps and across Home Assistant
restarts: the last check-in is saved in `.storage/koreader.<entry_id>` and loaded at
startup. A reader that has never checked in shows `unavailable`. Deleting the
integration entry deletes the saved check-in.

After a book is closed, the book sensors keep the last book (title, page, progress,
counts) until another book is opened; `binary_sensor.koreader_reading` tells whether a
book is open right now.

To see how old the data is, use `sensor.koreader_last_check_in`, or the
`last_check_in` attribute that every sensor and binary sensor carries (both use the
Home Assistant clock).

## Binary sensors

| Entity | Description |
|---|---|
| `binary_sensor.koreader_reading` | Reading / book open; `off` once the reader has been offline for 15 min |
| `binary_sensor.koreader_charging` | Device charging |
| `binary_sensor.koreader_status` | Connectivity — `on` while a check-in arrived within the last 15 min |

## Controls

| Entity | Description |
|---|---|
| `number.koreader_frontlight` | Frontlight brightness (0–100%) |
| `number.koreader_warmth` | Frontlight warmth / color temperature |
| `switch.koreader_frontlight` | Frontlight on / off |
| `switch.koreader_wifi` | Wi-Fi on / off |
| `switch.koreader_dark_mode` | Night mode on / off (assumed state) |
| `button.koreader_next_page` | Turn to the next page |
| `button.koreader_previous_page` | Turn to the previous page |
| `button.koreader_next_chapter` | Jump to the next chapter |
| `button.koreader_previous_chapter` | Jump to the previous chapter |
| `button.koreader_toggle_bookmark` | Bookmark the current page |
| `button.koreader_refresh_screen` | Refresh the e-ink screen |
| `button.koreader_suspend` | Put the device to sleep |
| `button.koreader_restart` | Restart KOReader |
| `button.koreader_force_sync` | Force a sync / check-in |
| `notify.koreader_notify` | Notify target — push text to the device screen via `notify.send_message` |

## Services

| Service | Description | Fields |
|---|---|---|
| `koreader.show_message` | Queue a message to show on the device screen | `message` (required), `timeout` (optional, 1–120 s) |
| `koreader.go_to_page` | Queue a jump to a specific page | `page` (required, ≥ 1) |
| `koreader.go_to_percentage` | Queue a jump to a percentage of the book (needs known total pages) | `percent` (required, 0–100) |

## Events & device triggers

On telemetry transitions the integration fires a `koreader_event` bus event (also
surfaced as **device triggers** in the automation UI), carrying `type`, `device_id`
and `entry_id`:

| Type | Fires when |
|---|---|
| `session_started` | The device starts reading |
| `session_ended` | The device stops reading |
| `book_finished` | Progress reaches 100% |
| `book_changed` | The open book title changes |
| `highlight_added` | The annotation count increases |

## Diagnostics

Download diagnostics from the device page (⋮ → **Download diagnostics**) to get the
last snapshot, last check-in time, and any pending commands.

## Architecture

The KOReader protocol logic — telemetry snapshot model, command builders, and the
coalescing command queue — lives in a standalone, Home-Assistant-agnostic Python
package: **[pykoreader](https://github.com/hudsonbrendon/pykoreader)** ([PyPI](https://pypi.org/project/pykoreader/)).
This integration depends on it (declared in `manifest.json` `requirements`, installed
automatically by Home Assistant) and only contains the Home Assistant glue: entities,
config flow, the webhook endpoint, services, and the dashboard. Parsing a webhook body
into a typed `Snapshot` and building/queuing device commands are all handled by
`pykoreader`.

## Dashboard

A ready-to-use Lovelace dashboard is included at
[`docs/home-assistant/dashboard.yaml`](docs/home-assistant/dashboard.yaml).
It uses the default `sensor.koreader_*` ids; for a named reader, replace `koreader_` with
the reader's prefix (for example `kindle_alex_`).

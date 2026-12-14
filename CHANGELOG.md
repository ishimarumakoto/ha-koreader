# Changelog

This fork tracks [hudsonbrendon/ha-koreader](https://github.com/hudsonbrendon/ha-koreader).
Versions are the upstream version plus a `-mu.N` suffix.

## 0.6.0-mu.5

- The last book stays after the book is closed: title, author, page, progress, chapter,
  time left and counts keep their values until another book is opened (KOReader sends
  no book data from the file browser or on sleep). **Reading** still shows whether a
  book is open. This also stops a false `highlight_added` event when the same book is
  opened again.
- Tests for close, new book, reopen events, and restart after close.

## 0.6.0-mu.4

- Last check-in is saved to `.storage/koreader.<entry_id>` and restored at startup:
  sensors show the last known values after a Home Assistant restart instead of
  `unavailable`. Restoring fires no events. The file is deleted with the entry.
  It is also written when the entry is unloaded, so reloading or updating the
  integration does not lose a check-in that arrived seconds before.
- **Reading** turns off when the reader has been offline for the connectivity timeout
  (15 min), so a restored value or a profile switch does not leave it on.
- Every sensor and binary sensor carries a `last_check_in` attribute, so each value shows
  how old it is.
- Tests for saving, restoring (fresh and old check-ins), bad storage data, removal, and
  the `last_check_in` attribute.

## 0.6.0-mu.3

- Device lookups use `async_get_device_by_identifier` (the old call is deprecated and
  fails in the Home Assistant test harness).
- Repository set up for HACS validation (topics, issues).

## 0.6.0-mu.2

- Reconfigure step: shows the reader's webhook URL again; the id and the name stay the same.
- Translations for the reconfigure step in all languages.
- Tests: several readers with separate devices and entities, an unused reader stays
  unavailable, upstream entries keep `sensor.koreader_*`, name trimming, duplicate
  names, reconfigure.
- README: fork notice, multi-reader setup (several devices, or KOReader_MultiUser
  profiles on one Kindle), upgrade notes. Sample `docs/koreader/ha_config.multiuser.lua`.

## 0.6.0-mu.1

- The integration can be added more than once. The setup asks for a reader name, which
  becomes the entry title, the device name and the start of every entity id.
- A name that is already in use is refused.
- Entries created by the upstream integration keep the device name `KOReader`.

Based on upstream 0.6.0.

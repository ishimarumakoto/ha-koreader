# Changelog

This fork tracks [hudsonbrendon/ha-koreader](https://github.com/hudsonbrendon/ha-koreader).
Versions are the upstream version plus a `-mu.N` suffix.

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

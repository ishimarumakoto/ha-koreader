"""Fork: the last check-in survives a Home Assistant restart.

Entities show the last known values after a restart instead of "unavailable";
"Status" and "Reading" still go off when the reader has been quiet for longer
than CONNECTIVITY_TIMEOUT.
"""

from datetime import timedelta

from freezegun import freeze_time

from homeassistant.const import CONF_WEBHOOK_ID
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.koreader.const import DOMAIN, STORAGE_VERSION, storage_key

WEBHOOK_ID = "koreader_test_id"
PAYLOAD = {"reading": True, "battery_level": 77, "book_title": "Duna", "current_page": 12}


def _entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, title="KOReader", data={CONF_WEBHOOK_ID: WEBHOOK_ID}
    )
    entry.add_to_hass(hass)
    return entry


def _stored(entry_id: str, payload, last_update) -> dict:
    return {
        "version": STORAGE_VERSION,
        "minor_version": 1,
        "key": storage_key(entry_id),
        "data": {"payload": payload, "last_update": last_update},
    }


async def _setup(hass, entry) -> None:
    assert await async_setup_component(hass, "webhook", {})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _reload(hass, entry) -> None:
    """Unload + set up again: what a Home Assistant restart does to the entry."""
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_checkin_is_saved_to_storage(
    hass: HomeAssistant, hass_client_no_auth, hass_storage
):
    entry = _entry(hass)
    await _setup(hass, entry)
    client = await hass_client_no_auth()
    start = dt_util.utcnow()
    with freeze_time(start):
        await client.post(f"/api/webhook/{WEBHOOK_ID}", json=PAYLOAD)
        await hass.async_block_till_done()
    # The save is delayed a few seconds; move time past the delay.
    later = start + timedelta(seconds=30)
    with freeze_time(later):
        async_fire_time_changed(hass, later)
        await hass.async_block_till_done()

    saved = hass_storage[storage_key(entry.entry_id)]["data"]
    assert saved["payload"] == PAYLOAD
    assert dt_util.parse_datetime(saved["last_update"]) == start


async def test_values_come_back_after_restart(
    hass: HomeAssistant, hass_client_no_auth
):
    entry = _entry(hass)
    await _setup(hass, entry)
    client = await hass_client_no_auth()
    await client.post(f"/api/webhook/{WEBHOOK_ID}", json=PAYLOAD)
    await hass.async_block_till_done()

    await _reload(hass, entry)

    assert hass.states.get("sensor.koreader_battery").state == "77"
    assert hass.states.get("sensor.koreader_book_title").state == "Duna"
    assert hass.states.get("sensor.koreader_current_page").state == "12"
    assert hass.states.get("sensor.koreader_last_check_in").state not in (
        "unknown",
        "unavailable",
    )
    assert hass.states.get("binary_sensor.koreader_status").state == "on"
    assert hass.states.get("binary_sensor.koreader_reading").state == "on"


async def test_old_checkin_restored_as_offline(hass: HomeAssistant, hass_storage):
    entry = _entry(hass)
    old = (dt_util.utcnow() - timedelta(hours=3)).isoformat()
    hass_storage[storage_key(entry.entry_id)] = _stored(entry.entry_id, PAYLOAD, old)

    await _setup(hass, entry)

    # Last known values are shown...
    assert hass.states.get("sensor.koreader_battery").state == "77"
    assert hass.states.get("sensor.koreader_book_title").state == "Duna"
    # ...but the reader is not reported online or reading.
    assert hass.states.get("binary_sensor.koreader_status").state == "off"
    assert hass.states.get("binary_sensor.koreader_reading").state == "off"


async def test_reading_goes_off_when_reader_goes_quiet(
    hass: HomeAssistant, hass_client_no_auth
):
    entry = _entry(hass)
    await _setup(hass, entry)
    client = await hass_client_no_auth()
    start = dt_util.utcnow()
    with freeze_time(start):
        await client.post(f"/api/webhook/{WEBHOOK_ID}", json=PAYLOAD)
        await hass.async_block_till_done()
        assert hass.states.get("binary_sensor.koreader_reading").state == "on"

    later = start + timedelta(minutes=20)
    with freeze_time(later):
        async_fire_time_changed(hass, later)
        await hass.async_block_till_done()
        assert hass.states.get("binary_sensor.koreader_reading").state == "off"
        # The other values stay as last reported.
        assert hass.states.get("sensor.koreader_battery").state == "77"


async def test_bad_storage_is_ignored(hass: HomeAssistant, hass_storage):
    entry = _entry(hass)
    hass_storage[storage_key(entry.entry_id)] = _stored(
        entry.entry_id, "not a dict", "not a date"
    )

    await _setup(hass, entry)

    assert hass.states.get("sensor.koreader_battery").state == "unavailable"
    assert hass.states.get("binary_sensor.koreader_status").state == "off"


async def test_removing_entry_deletes_saved_checkin(
    hass: HomeAssistant, hass_storage
):
    entry = _entry(hass)
    hass_storage[storage_key(entry.entry_id)] = _stored(
        entry.entry_id, PAYLOAD, dt_util.utcnow().isoformat()
    )
    await _setup(hass, entry)

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    assert storage_key(entry.entry_id) not in hass_storage


async def test_values_carry_last_check_in_attribute(
    hass: HomeAssistant, hass_client_no_auth
):
    entry = _entry(hass)
    await _setup(hass, entry)
    assert "last_check_in" not in hass.states.get("sensor.koreader_battery").attributes

    client = await hass_client_no_auth()
    start = dt_util.utcnow()
    with freeze_time(start):
        await client.post(f"/api/webhook/{WEBHOOK_ID}", json=PAYLOAD)
        await hass.async_block_till_done()

    for entity_id in ("sensor.koreader_battery", "binary_sensor.koreader_reading"):
        attr = hass.states.get(entity_id).attributes["last_check_in"]
        assert dt_util.parse_datetime(attr) == start

    await _reload(hass, entry)
    attr = hass.states.get("sensor.koreader_battery").attributes["last_check_in"]
    assert dt_util.parse_datetime(attr) == start

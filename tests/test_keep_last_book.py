"""Fork: the last book's values stay after the book is closed.

KOReader sends no book fields from the file browser or on sleep. The book
sensors keep the last book until another one is opened; "Reading" still says
whether a book is open.
"""

from homeassistant.const import CONF_WEBHOOK_ID
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from pytest_homeassistant_custom_component.common import MockConfigEntry, async_capture_events

from custom_components.koreader.const import DOMAIN, EVENT_KOREADER

WEBHOOK_ID = "koreader_test_id"
OPEN = {
    "reading": True,
    "battery_level": 80,
    "book_title": "Duna",
    "book_author": "Frank Herbert",
    "current_page": 130,
    "total_pages": 412,
    "progress_percent": 31,
    "annotations_count": 7,
}
CLOSED = {"reading": False, "battery_level": 79}


async def _setup(hass):
    assert await async_setup_component(hass, "webhook", {})
    entry = MockConfigEntry(domain=DOMAIN, title="KOReader", data={CONF_WEBHOOK_ID: WEBHOOK_ID})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _post(hass, client, payload):
    await client.post(f"/api/webhook/{WEBHOOK_ID}", json=payload)
    await hass.async_block_till_done()


async def test_book_values_kept_after_close(hass: HomeAssistant, hass_client_no_auth):
    await _setup(hass)
    client = await hass_client_no_auth()
    await _post(hass, client, OPEN)
    await _post(hass, client, CLOSED)

    assert hass.states.get("sensor.koreader_book_title").state == "Duna"
    assert hass.states.get("sensor.koreader_book_author").state == "Frank Herbert"
    assert hass.states.get("sensor.koreader_current_page").state == "130"
    assert hass.states.get("sensor.koreader_progress").state == "31"
    # Device values and "Reading" follow the new check-in.
    assert hass.states.get("sensor.koreader_battery").state == "79"
    assert hass.states.get("binary_sensor.koreader_reading").state == "off"


async def test_new_book_replaces_old_values(hass: HomeAssistant, hass_client_no_auth):
    await _setup(hass)
    client = await hass_client_no_auth()
    await _post(hass, client, OPEN)
    await _post(hass, client, CLOSED)
    await _post(hass, client, {"reading": True, "book_title": "Fundação", "current_page": 3})

    assert hass.states.get("sensor.koreader_book_title").state == "Fundação"
    assert hass.states.get("sensor.koreader_current_page").state == "3"
    # Fields the new book did not send are not taken from the old book.
    assert hass.states.get("sensor.koreader_book_author").state == "unknown"
    assert hass.states.get("sensor.koreader_total_pages").state == "unknown"


async def test_close_and_reopen_fires_no_false_events(
    hass: HomeAssistant, hass_client_no_auth
):
    await _setup(hass)
    client = await hass_client_no_auth()
    await _post(hass, client, OPEN)
    events = async_capture_events(hass, EVENT_KOREADER)

    await _post(hass, client, CLOSED)
    await _post(hass, client, OPEN)

    types = [e.data["type"] for e in events]
    assert "book_changed" not in types
    assert "highlight_added" not in types
    assert types.count("session_ended") == 1
    assert types.count("session_started") == 1


async def test_closed_book_survives_restart(hass: HomeAssistant, hass_client_no_auth):
    entry = await _setup(hass)
    client = await hass_client_no_auth()
    await _post(hass, client, OPEN)
    await _post(hass, client, CLOSED)

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.koreader_book_title").state == "Duna"
    assert hass.states.get("sensor.koreader_current_page").state == "130"

"""Several readers: one entry, one webhook and one device per reader."""

from homeassistant.const import CONF_WEBHOOK_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.koreader.const import DOMAIN


async def _add(hass: HomeAssistant, title: str, webhook_id: str) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, title=title, data={CONF_WEBHOOK_ID: webhook_id}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_two_readers_get_separate_devices_and_entities(
    hass: HomeAssistant, hass_client_no_auth
) -> None:
    assert await async_setup_component(hass, "webhook", {})
    alex = await _add(hass, "Kindle Alex", "hook_alex")
    sam = await _add(hass, "Kindle Sam", "hook_sam")

    client = await hass_client_no_auth()
    resp = await client.post(
        "/api/webhook/hook_alex",
        json={"battery_level": 80, "book_title": "Duna", "progress_percent": 12},
    )
    assert resp.status == 200
    resp = await client.post(
        "/api/webhook/hook_sam",
        json={"battery_level": 80, "book_title": "A figura", "progress_percent": 55},
    )
    assert resp.status == 200
    await hass.async_block_till_done()

    # Entity ids follow the reader name, and each reader keeps its own state.
    assert hass.states.get("sensor.kindle_alex_book_title").state == "Duna"
    assert hass.states.get("sensor.kindle_alex_progress").state == "12"
    assert hass.states.get("sensor.kindle_sam_book_title").state == "A figura"
    assert hass.states.get("sensor.kindle_sam_progress").state == "55"

    registry = dr.async_get(hass)
    names = {
        entry.title: registry.async_get_device_by_identifier(
            (DOMAIN, entry.entry_id), entry.entry_id
        ).name
        for entry in (alex, sam)
    }
    assert names == {"Kindle Alex": "Kindle Alex", "Kindle Sam": "Kindle Sam"}


async def test_reader_without_data_stays_unavailable(
    hass: HomeAssistant, hass_client_no_auth
) -> None:
    assert await async_setup_component(hass, "webhook", {})
    await _add(hass, "Kindle Alex", "hook_alex")
    await _add(hass, "Kindle Sam", "hook_sam")

    client = await hass_client_no_auth()
    await client.post("/api/webhook/hook_alex", json={"book_title": "Duna"})
    await hass.async_block_till_done()

    assert hass.states.get("sensor.kindle_alex_book_title").state == "Duna"
    assert hass.states.get("sensor.kindle_sam_book_title").state == "unavailable"


async def test_upstream_entry_title_keeps_koreader_name(hass: HomeAssistant) -> None:
    """Entries made by the upstream flow ("KOReader Webhook") keep sensor.koreader_*."""
    assert await async_setup_component(hass, "webhook", {})
    entry = await _add(hass, "KOReader Webhook", "hook_legacy")

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    assert device.name == "KOReader"
    assert hass.states.get("sensor.koreader_book_title") is not None

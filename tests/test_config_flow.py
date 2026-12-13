"""Config flow: named webhook entries, several allowed."""

import sys
import types

import pytest
from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.const import CONF_WEBHOOK_ID
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.koreader.const import DEFAULT_NAME, DOMAIN


@pytest.fixture(autouse=True)
async def _webhook_flow_ready(hass: HomeAssistant, monkeypatch) -> None:
    """Make the generic webhook flow runnable in the test harness.

    The flow needs a URL to build the webhook URL; the test instance has
    none, so set one. The flow also imports homeassistant.components.cloud,
    which pulls optional dependencies the harness does not ship; a small stub
    with no cloud subscription sends the flow down the plain webhook path.
    """
    await hass.config.async_update(
        external_url="https://example.com", internal_url="https://example.com"
    )
    if "homeassistant.components.cloud" not in sys.modules:
        cloud_stub = types.ModuleType("homeassistant.components.cloud")
        cloud_stub.async_active_subscription = lambda hass: False  # noqa: ARG005
        cloud_stub.async_create_cloudhook = None
        cloud_stub.async_get_or_create_cloudhook = None
        cloud_stub.async_is_connected = lambda hass: False  # noqa: ARG005
        monkeypatch.setitem(sys.modules, "homeassistant.components.cloud", cloud_stub)


async def _create(hass: HomeAssistant, user_input: dict):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"
    return await hass.config_entries.flow.async_configure(result["flow_id"], user_input)


async def test_create_entry_generates_webhook_id(hass: HomeAssistant) -> None:
    """Without a name the entry gets the default name and a webhook id."""
    result = await _create(hass, {})

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["title"] == DEFAULT_NAME
    assert result["result"].data[CONF_WEBHOOK_ID]
    assert "webhook_url" in result["description_placeholders"]


async def test_name_is_trimmed(hass: HomeAssistant) -> None:
    result = await _create(hass, {"name": "  Kindle Alex  "})

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["title"] == "Kindle Alex"


async def test_multiple_named_entries(hass: HomeAssistant) -> None:
    """Two readers get two entries, each with its own title and webhook."""
    first = await _create(hass, {"name": "Kindle Alex"})
    second = await _create(hass, {"name": "Kindle Sam"})

    assert first["type"] == FlowResultType.CREATE_ENTRY
    assert second["type"] == FlowResultType.CREATE_ENTRY
    assert first["title"] == "Kindle Alex"
    assert second["title"] == "Kindle Sam"
    assert (
        first["result"].data[CONF_WEBHOOK_ID]
        != second["result"].data[CONF_WEBHOOK_ID]
    )
    assert len(hass.config_entries.async_entries(DOMAIN)) == 2


async def test_duplicate_name_is_rejected(hass: HomeAssistant) -> None:
    """A second reader with the same name shows an error and creates nothing."""
    await _create(hass, {"name": "Kindle Alex"})
    again = await _create(hass, {"name": "Kindle Alex"})

    assert again["type"] == FlowResultType.FORM
    assert again["errors"] == {"name": "name_exists"}
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1


async def test_reconfigure_keeps_name_and_webhook(hass: HomeAssistant) -> None:
    """Reconfigure shows the new webhook URL but keeps the id and the name."""
    created = await _create(hass, {"name": "Kindle Alex"})
    entry = created["result"]
    webhook_id = entry.data[CONF_WEBHOOK_ID]

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_RECONFIGURE, "entry_id": entry.entry_id}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_WEBHOOK_ID] == webhook_id
    assert entry.title == "Kindle Alex"

"""Entidade base da integração KOReader."""

from __future__ import annotations

from typing import Any

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity
from pykoreader import Snapshot

from .const import DEFAULT_NAME, DOMAIN, signal_update


class KOReaderEntity(Entity):
    """Base: ligada ao device da entry e atualizada por dispatcher."""

    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, entry) -> None:
        self._entry = entry
        model = "KOReader"
        sw_version = None
        snapshot = entry.runtime_data.snapshot
        if snapshot is not None:
            if snapshot.device_model:
                model = snapshot.device_model
            sw_version = snapshot.koreader_version
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            # Fork: device name comes from the entry title (one entry per reader).
            # Entries made by the upstream flow are titled "KOReader Webhook".
            name=DEFAULT_NAME
            if entry.title in ("", "KOReader Webhook")
            else entry.title,
            manufacturer="KOReader",
            model=model,
            sw_version=sw_version,
        )

    @property
    def _snapshot(self) -> Snapshot | None:
        return self._entry.runtime_data.snapshot

    @property
    def available(self) -> bool:
        return self._snapshot is not None

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, signal_update(self._entry.entry_id), self._handle_update
            )
        )

    @callback
    def _handle_update(self) -> None:
        # model / sw_version updates land in the device registry from the webhook
        # handler (_async_update_device); here we only refresh the entity state.
        self.async_write_ha_state()


class KOReaderDataEntity(KOReaderEntity):
    """Fork: an entity whose value comes from a check-in.

    Adds the ``last_check_in`` attribute (Home Assistant clock), so every value
    shows how old it is, also after a restart restored it from storage.
    """

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        last = self._entry.runtime_data.last_update
        if last is None:
            return None
        return {"last_check_in": last.isoformat()}

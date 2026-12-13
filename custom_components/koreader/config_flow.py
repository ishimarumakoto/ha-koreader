"""KOReader config flow (webhook).

Fork change: one entry per reader. The user step asks for a name (for
example "Kindle Makoto"); it becomes the entry title and the device name,
so each KOReader profile or device gets its own webhook and its own device.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import SOURCE_RECONFIGURE, ConfigFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.helpers.config_entry_flow import WebhookFlowHandler

from .const import DEFAULT_NAME, DOMAIN

DOCS_URL = "https://github.com/ishimarumakoto/ha-koreader"


class KOReaderWebhookFlow(WebhookFlowHandler, domain=DOMAIN):
    """Webhook flow that allows several named entries."""

    def __init__(self) -> None:
        super().__init__(DOMAIN, DEFAULT_NAME, {"docs_url": DOCS_URL}, True)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a name, then let the generic handler create the webhook."""
        if self.source == SOURCE_RECONFIGURE:
            return await super().async_step_user(user_input)

        errors: dict[str, str] = {}
        if user_input is not None:
            name = str(user_input.get(CONF_NAME, "")).strip() or DEFAULT_NAME
            if any(e.title == name for e in self._async_current_entries()):
                errors[CONF_NAME] = "name_exists"
            else:
                self._title = name
                return await super().async_step_user(user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_NAME, default=DEFAULT_NAME): str}
            ),
            errors=errors,
        )

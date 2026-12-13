-- ha_config.lua for hatelemetry.koplugin on a Kindle shared with KOReader_MultiUser.
--
-- Copy to koreader/plugins/hatelemetry.koplugin/ha_config.lua and fill in.
-- Add the KOReader integration in Home Assistant once per profile, each with its
-- own name, and paste each entry's webhook id below (the part after /api/webhook/).
--
-- KOReader_MultiUser sets MULTIUSER_CURRENT at start-up. The first profile is
-- always "default", even after it is renamed in the Users menu. Other profiles
-- use the name they were created with.
--
-- Keep this file private: anyone with a webhook id can post to that reader.

local webhooks = {
    ["default"] = "PASTE-WEBHOOK-ID-OF-FIRST-PROFILE",
    ["Sam"]     = "PASTE-WEBHOOK-ID-OF-SAM",
}

local profile = rawget(_G, "MULTIUSER_CURRENT") or "default"

return {
    host = "192.168.1.10", -- Home Assistant address
    port = 8123,
    https = false,         -- true if Home Assistant uses HTTPS

    -- Webhook mode: the id of the active profile. A profile that is not in the
    -- table gets "", so it sends nothing (the plugin falls back to REST mode,
    -- which also does nothing while token is empty).
    webhook_id = webhooks[profile] or "",

    -- Legacy REST mode is not used here.
    token = "",
}

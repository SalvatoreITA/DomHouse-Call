"""DomHouse Call: Home Assistant ti telefona.

Salvatore Lentini · DomHouse.it
"""

from __future__ import annotations

import voluptuous as vol

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .chiamata import GestoreChiamata
from .const import CONF_TESTO, DOMAIN
from .http import ChiamataView
from .video import CARTELLA

PLATFORMS = [Platform.BUTTON, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Registra gli indirizzi per l'app e le azioni."""
    hass.data[DOMAIN] = {}
    modello = await hass.async_add_executor_job(
        (CARTELLA / "video.html").read_text, "utf-8"
    )
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                "/domhouse_call/hls.light.min.js",
                str(CARTELLA / "hls.light.min.js"),
                True,
            )
        ]
    )
    hass.http.register_view(ChiamataView(hass, modello))

    def _gestore(call: ServiceCall) -> GestoreChiamata:
        gestore = hass.data[DOMAIN].get(call.data["chiamata"])
        if gestore is None:
            raise ServiceValidationError("Chiamata non trovata o disattivata")
        return gestore

    async def _chiama(call: ServiceCall) -> None:
        await _gestore(call).async_chiama(call.data.get(CONF_TESTO))

    async def _chiudi(call: ServiceCall) -> None:
        await _gestore(call).async_termina()

    hass.services.async_register(
        DOMAIN,
        "chiama",
        _chiama,
        vol.Schema(
            {vol.Required("chiamata"): cv.string, vol.Optional(CONF_TESTO): cv.string}
        ),
    )
    hass.services.async_register(
        DOMAIN, "chiudi", _chiudi, vol.Schema({vol.Required("chiamata"): cv.string})
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Prepara una chiamata."""
    hass.data[DOMAIN][entry.entry_id] = GestoreChiamata(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_ricarica))
    return True


async def _async_ricarica(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Rimuove una chiamata, chiudendola se sta squillando."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await hass.data[DOMAIN].pop(entry.entry_id).async_termina()
    return True

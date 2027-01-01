"""Pulsanti: fai squillare e chiudi."""

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .entity import ChiamataEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Crea i pulsanti."""
    gestore = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([Chiama(gestore, "chiama"), Chiudi(gestore, "chiudi")])


class Chiama(ChiamataEntity, ButtonEntity):
    """Fa squillare i telefoni."""

    _attr_icon = "mdi:phone-ring"

    async def async_press(self) -> None:
        await self.gestore.async_chiama()


class Chiudi(ChiamataEntity, ButtonEntity):
    """Chiude la chiamata."""

    _attr_icon = "mdi:phone-hangup"

    async def async_press(self) -> None:
        await self.gestore.async_termina()

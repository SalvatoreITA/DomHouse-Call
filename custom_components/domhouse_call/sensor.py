"""Stato della chiamata."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, STATI
from .entity import ChiamataEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Crea il sensore."""
    async_add_entities([Stato(hass.data[DOMAIN][entry.entry_id], "stato")])


class Stato(ChiamataEntity, SensorEntity):
    """A riposo, squilla, risposta, rifiutata, persa, chiusa."""

    _attr_icon = "mdi:phone"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATI

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.gestore.ascolta(self.async_write_ha_state))

    @property
    def native_value(self) -> str:
        return self.gestore.stato

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        return {"risposta_da": self.gestore.risposta_da}

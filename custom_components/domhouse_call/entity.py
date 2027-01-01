"""Base delle entità."""

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .chiamata import GestoreChiamata
from .const import DOMAIN


class ChiamataEntity(Entity):
    """Entità legata a una chiamata."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, gestore: GestoreChiamata, chiave: str) -> None:
        self.gestore = gestore
        self._attr_translation_key = chiave
        self._attr_unique_id = f"{gestore.entry.entry_id}_{chiave}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, gestore.entry.entry_id)},
            name=gestore.nome,
            manufacturer="DomHouse.it",
            model="DomHouse Call",
            entry_type=DeviceEntryType.SERVICE,
        )

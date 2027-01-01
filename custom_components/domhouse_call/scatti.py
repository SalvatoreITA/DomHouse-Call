"""Foto scattate all'inizio delle chiamate, per il registro dell'app."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import hmac
import time

from homeassistant.components.camera import Image, async_get_image
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import DURATA_SCATTI, MAX_SCATTI


@dataclass
class Scatto:
    """Foto di una chiamata e telefoni che la possono chiedere."""

    foto: asyncio.Task[Image | None]
    ora: float = field(default_factory=time.time)
    token: list[str] = field(default_factory=list)


class Scatti:
    """Ultime foto, solo in memoria."""

    def __init__(self) -> None:
        self._scatti: dict[str, Scatto] = {}

    def nuovo(self, hass: HomeAssistant, gruppo: str, telecamera: str) -> None:
        """Scatta la foto senza far aspettare lo squillo."""

        async def _scatta() -> Image | None:
            try:
                return await async_get_image(hass, telecamera, timeout=8)
            except HomeAssistantError:
                return None

        limite = time.time() - DURATA_SCATTI
        recenti = [(g, s) for g, s in self._scatti.items() if s.ora > limite]
        self._scatti = dict(recenti[-(MAX_SCATTI - 1) :])
        self._scatti[gruppo] = Scatto(
            hass.async_create_background_task(_scatta(), "domhouse_call_scatto")
        )

    def autorizza(self, gruppo: str, telefoni: list) -> None:
        """I telefoni della chiamata possono chiedere la sua foto."""
        if scatto := self._scatti.get(gruppo):
            scatto.token.extend(t.token for t in telefoni)

    async def async_foto(self, gruppo: str, token: str) -> Image | None:
        """La foto, se il token è di un telefono di quella chiamata."""
        scatto = self._scatti.get(gruppo)
        if scatto is None or scatto.ora < time.time() - DURATA_SCATTI:
            return None
        valido = False
        for possibile in scatto.token:
            valido |= hmac.compare_digest(possibile.encode(), token.encode())
        if not valido:
            return None
        return await asyncio.shield(scatto.foto)

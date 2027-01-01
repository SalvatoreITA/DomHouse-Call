"""Video dal vivo della telecamera: HLS e WebRTC di Home Assistant."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import json
import logging
from pathlib import Path
from typing import Any
from uuid import uuid4

from homeassistant.components.camera import (
    Camera,
    StreamType,
    WebRTCAnswer,
    WebRTCCandidate,
    WebRTCError,
    async_request_stream,
)
from homeassistant.components.camera.helper import get_camera_from_entity_id
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

_LOGGER = logging.getLogger(__name__)

CARTELLA = Path(__file__).parent / "web"
ATTESA_RISPOSTA = 8
ATTESA_CANDIDATI = 0.5


def _telecamera(hass: HomeAssistant, entity_id: str | None) -> Camera | None:
    if not entity_id:
        return None
    try:
        return get_camera_from_entity_id(hass, entity_id)
    except HomeAssistantError:
        return None


def ha_video(hass: HomeAssistant, entity_id: str | None) -> bool:
    """La telecamera ha un video dal vivo oltre alla foto."""
    camera = _telecamera(hass, entity_id)
    return bool(camera and camera.camera_capabilities.frontend_stream_types)


def pagina(hass: HomeAssistant, entity_id: str, token: str, modello: str) -> str | None:
    """Pagina che riproduce il video dentro l'app."""
    camera = _telecamera(hass, entity_id)
    if camera is None:
        return None
    tipi = camera.camera_capabilities.frontend_stream_types
    if not tipi:
        return None
    conf: dict[str, Any] = {
        "token": token,
        "hls": StreamType.HLS in tipi,
        "webrtc": None,
    }
    if StreamType.WEB_RTC in tipi:
        dati = camera.async_get_webrtc_client_configuration().to_frontend_dict()
        conf["webrtc"] = dati.get("configuration", {})
    testo = json.dumps(conf).replace("<", "\\u003c")
    return modello.replace("/*CONF*/{}", testo)


async def async_flusso(hass: HomeAssistant, entity_id: str) -> str | None:
    """Indirizzo HLS, avviando il flusso se serve."""
    try:
        return await async_request_stream(hass, entity_id, "hls")
    except (HomeAssistantError, TimeoutError) as err:
        _LOGGER.debug("HLS non disponibile per %s: %s", entity_id, err)
        return None


async def async_offerta(
    hass: HomeAssistant, entity_id: str, sdp: str
) -> tuple[dict[str, Any], Callable[[], None]] | None:
    """Scambia l'offerta WebRTC in una richiesta sola, con i candidati raccolti."""
    camera = _telecamera(hass, entity_id)
    if camera is None or StreamType.WEB_RTC not in (
        camera.camera_capabilities.frontend_stream_types
    ):
        return None
    sessione = uuid4().hex
    risposta: asyncio.Future[str | None] = hass.loop.create_future()
    candidati: list[dict[str, Any]] = []

    @callback
    def _messaggio(messaggio: Any) -> None:
        if isinstance(messaggio, WebRTCCandidate):
            candidati.append(messaggio.candidate.to_dict())
        elif risposta.done():
            return
        elif isinstance(messaggio, WebRTCAnswer):
            risposta.set_result(messaggio.answer)
        elif isinstance(messaggio, WebRTCError):
            _LOGGER.debug("WebRTC per %s: %s", entity_id, messaggio.message)
            risposta.set_result(None)

    @callback
    def _chiudi() -> None:
        camera.close_webrtc_session(sessione)

    try:
        async with asyncio.timeout(ATTESA_RISPOSTA):
            await camera.async_handle_async_webrtc_offer(sdp, sessione, _messaggio)
            testo = await risposta
    except Exception as err:  # noqa: BLE001 - resta l'HLS
        _LOGGER.debug("WebRTC non riuscito per %s: %s", entity_id, err)
        testo = None
    if testo is None:
        _chiudi()
        return None
    await asyncio.sleep(ATTESA_CANDIDATI)
    return {"sdp": testo, "candidati": candidati}, _chiudi

"""Indirizzi usati dall'app durante la chiamata.

L'app non ha un login: ogni telefono riceve un token casuale valido solo per
quella chiamata, e può fare solo quello che la chiamata prevede. Le chiamate
finite rispondono 200 e non 404, per non far scattare blocchi (CrowdSec ecc.).
"""

from __future__ import annotations

from http import HTTPStatus

from aiohttp import web

from homeassistant.components.camera import async_get_image
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .chiamata import GestoreChiamata, Telefono
from .const import CHIUSA, CONF_TELECAMERA, DOMAIN
from .video import async_flusso, async_offerta, pagina

HEADER = "X-DomHouse-Token"


class ChiamataView(HomeAssistantView):
    """Comandi dell'app."""

    url = "/api/domhouse_call/{call_id}/{comando}"
    name = "api:domhouse_call"
    requires_auth = False

    def __init__(self, hass: HomeAssistant, modello: str) -> None:
        self.hass = hass
        self.modello = modello

    def _gestore(self, call_id: str) -> GestoreChiamata | None:
        for gestore in self.hass.data.get(DOMAIN, {}).values():
            if gestore.sessione and gestore.sessione.id == call_id:
                return gestore
        return None

    def _trova(
        self, request: web.Request, call_id: str
    ) -> tuple[GestoreChiamata, Telefono] | web.Response:
        gestore = self._gestore(call_id)
        if gestore is None:
            return self.json({"ok": False, "stato": CHIUSA})
        telefono = gestore.sessione.telefono(request.headers.get(HEADER, ""))
        if telefono is None:
            return self.json({"ok": False}, HTTPStatus.FORBIDDEN)
        return gestore, telefono

    async def get(self, request: web.Request, call_id: str, comando: str) -> web.Response:
        """Ping, stato e foto."""
        if comando == "ping":
            return self.json({"domhouse": True})
        if comando == "scatto":
            # Qui call_id è il gruppo di squilli: vale anche a chiamata finita.
            token = request.headers.get(HEADER, "")
            for gestore in self.hass.data.get(DOMAIN, {}).values():
                if foto := await gestore.scatti.async_foto(call_id, token):
                    return web.Response(
                        body=foto.content, content_type=foto.content_type
                    )
            return web.Response(status=HTTPStatus.NO_CONTENT)
        trovato = self._trova(request, call_id)
        if isinstance(trovato, web.Response):
            return trovato
        gestore, telefono = trovato
        sessione = gestore.sessione
        if comando == "stato":
            finita = telefono.rifiutata or (
                sessione.risposta_da is not None and sessione.risposta_da is not telefono
            )
            return self.json({"ok": True, "stato": CHIUSA if finita else sessione.stato})
        if comando == "foto":
            telecamera = gestore.conf.get(CONF_TELECAMERA)
            if not telecamera:
                return web.Response(status=HTTPStatus.NO_CONTENT)
            try:
                foto = await async_get_image(self.hass, telecamera, timeout=8)
            except HomeAssistantError:
                return web.Response(status=HTTPStatus.NO_CONTENT)
            return web.Response(
                body=foto.content,
                content_type=foto.content_type,
                headers={"Cache-Control": "no-store"},
            )
        # Il video è solo per chi ha risposto.
        telecamera = gestore.conf.get(CONF_TELECAMERA)
        if comando in ("video", "flusso"):
            if not telecamera or sessione.risposta_da is not telefono:
                return self.json({"ok": False}, HTTPStatus.FORBIDDEN)
            if comando == "flusso":
                url = await async_flusso(self.hass, telecamera)
                return self.json({"ok": bool(url), "url": url})
            html = pagina(self.hass, telecamera, telefono.token, self.modello)
            if html is None:
                return web.Response(status=HTTPStatus.NO_CONTENT)
            return web.Response(
                text=html,
                content_type="text/html",
                headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
            )
        return self.json({"ok": False}, HTTPStatus.BAD_REQUEST)

    async def post(self, request: web.Request, call_id: str, comando: str) -> web.Response:
        """Rispondi, rifiuta, chiudi e pulsanti."""
        trovato = self._trova(request, call_id)
        if isinstance(trovato, web.Response):
            return trovato
        gestore, telefono = trovato
        ok = True
        if comando == "rispondi":
            ok = await gestore.async_rispondi(telefono)
        elif comando == "rifiuta":
            await gestore.async_rifiuta(telefono)
        elif comando == "chiudi":
            if gestore.sessione.risposta_da is telefono:
                await gestore.async_termina(CHIUSA)
        elif comando == "offerta":
            return await self._offerta(request, gestore, telefono)
        elif comando.startswith("pulsante_") and comando[9:].isdecimal():
            ok = await gestore.async_pulsante(telefono, int(comando[9:]))
        elif comando.startswith("risposta_") and comando[9:].isdecimal():
            ok = await gestore.async_risposta_rapida(telefono, int(comando[9:]))
        else:
            return self.json({"ok": False}, HTTPStatus.BAD_REQUEST)
        return self.json({"ok": ok})

    async def _offerta(
        self, request: web.Request, gestore: GestoreChiamata, telefono: Telefono
    ) -> web.Response:
        """Apre il video WebRTC per chi ha risposto."""
        sessione = gestore.sessione
        telecamera = gestore.conf.get(CONF_TELECAMERA)
        if not telecamera or sessione.risposta_da is not telefono:
            return self.json({"ok": False}, HTTPStatus.FORBIDDEN)
        try:
            sdp = (await request.json())["sdp"]
        except (ValueError, KeyError, TypeError):
            return self.json({"ok": False}, HTTPStatus.BAD_REQUEST)
        esito = await async_offerta(self.hass, telecamera, str(sdp))
        if esito is None:
            return self.json({"ok": False})
        dati, chiudi = esito
        if gestore.sessione is not sessione:
            chiudi()
            return self.json({"ok": False, "stato": CHIUSA})
        sessione.chiusure.append(chiudi)
        return self.json({"ok": True, **dati})

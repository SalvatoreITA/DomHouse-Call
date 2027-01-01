"""Gestione di una chiamata: squillo, risposta, pulsanti e chiusura."""

from __future__ import annotations

import asyncio
import base64
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
import hashlib
import hmac
import json
import logging
import secrets
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.script import Script, async_validate_actions_config
from homeassistant.util import slugify

from .const import (
    A_RIPOSO,
    APP_PACKAGE,
    APP_RECEIVER,
    AZIONE_ANNULLA,
    AZIONE_CHIAMA,
    CHIUSA,
    AZIONE_PERSA,
    CONF_DURATA,
    CONF_PERSA,
    CONF_RIPETI,
    CONF_RISERVA,
    CONF_SBLOCCO,
    CONF_SUONERIA,
    CONF_TELECAMERA,
    CONF_TELEFONI,
    CONF_TESTO,
    CONF_URGENTE,
    CONF_VOCE,
    DOMAIN,
    DURATA_DEFAULT,
    DURATA_MASSIMA_RISPOSTA,
    DURATA_SCATTI,
    EVENTO,
    NUM_PULSANTI,
    PAUSA_RIPETI,
    PERSA,
    RIFIUTATA,
    RISPOSTA,
    SQUILLA,
    SUONERIE,
)
from .risposte import async_di, elenco
from .scatti import Scatti
from .video import async_flusso, ha_video

_LOGGER = logging.getLogger(__name__)


@dataclass
class Telefono:
    """Un telefono che sta squillando."""

    nome: str
    servizio: str
    token: str = field(default_factory=lambda: secrets.token_urlsafe(24))
    rifiutata: bool = False


@dataclass
class Sessione:
    """Una chiamata in corso."""

    id: str
    telefoni: list[Telefono]
    stato: str = SQUILLA
    risposta_da: Telefono | None = None
    chiusure: list[Callable[[], None]] = field(default_factory=list)

    def telefono(self, token: str) -> Telefono | None:
        """Trova il telefono a cui appartiene il token."""
        trovato = None
        for tel in self.telefoni:
            if hmac.compare_digest(tel.token.encode(), token.encode()):
                trovato = tel
        return trovato


class GestoreChiamata:
    """Una chiamata configurata (una config entry)."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.nome: str = entry.title
        self.conf: dict[str, Any] = {**entry.data, **entry.options}
        self.pulsanti = [
            (self.conf[f"pulsante_{n}_nome"], self.conf[f"pulsante_{n}_azioni"])
            for n in range(1, NUM_PULSANTI + 1)
            if self.conf.get(f"pulsante_{n}_nome")
            and self.conf.get(f"pulsante_{n}_azioni")
        ]
        self.stato = A_RIPOSO
        self.risposta_da: str | None = None
        self.sessione: Sessione | None = None
        self.in_corso = False
        self.scatti = Scatti()
        self.risposte: list[str] = []
        self._testo = ""
        self._gruppo = ""
        self._inizio = 0
        self._restano = 0
        self._riserva: list[Telefono] = []
        self._coinvolti: dict[str, Telefono] = {}
        self._ultimo_id = ""
        self._timer: CALLBACK_TYPE | None = None
        self._ascoltatori: list[Callable[[], None]] = []

    # --- stato -----------------------------------------------------------

    @callback
    def ascolta(self, funzione: Callable[[], None]) -> CALLBACK_TYPE:
        """Avvisa quando cambia lo stato."""
        self._ascoltatori.append(funzione)
        return lambda: self._ascoltatori.remove(funzione)

    @callback
    def _aggiorna(self, stato: str, **dati: Any) -> None:
        self.stato = stato
        for funzione in list(self._ascoltatori):
            funzione()
        self._evento(stato, **dati)

    @callback
    def _evento(self, tipo: str, **dati: Any) -> None:
        self.hass.bus.async_fire(
            EVENTO, {"chiamata": self.nome, "tipo": tipo, **dati}
        )

    @callback
    def _imposta_timer(
        self, secondi: float, azione: Callable[[], Awaitable[None]]
    ) -> None:
        self._ferma_timer()

        async def _scaduta(_now: Any) -> None:
            self._timer = None
            await azione()

        self._timer = async_call_later(self.hass, secondi, _scaduta)

    @callback
    def _ferma_timer(self) -> None:
        if self._timer:
            self._timer()
            self._timer = None

    # --- telefoni --------------------------------------------------------

    def _trova_telefoni(self, dispositivi: list[str]) -> list[Telefono]:
        """Dai dispositivi scelti ai servizi notify della Companion."""
        registro = dr.async_get(self.hass)
        telefoni: list[Telefono] = []
        for device_id in dispositivi:
            device = registro.async_get(device_id)
            if device is None:
                _LOGGER.warning("%s: un telefono scelto non esiste più", self.nome)
                continue
            nome = device.name_by_user or device.name or "telefono"
            candidati = []
            for entry in self.hass.config_entries.async_entries("mobile_app"):
                if any(
                    d.id == device_id
                    for d in dr.async_entries_for_config_entry(registro, entry.entry_id)
                ):
                    candidati.append(entry.data.get("device_name"))
            candidati += [device.name, device.name_by_user]
            for candidato in candidati:
                servizio = f"mobile_app_{slugify(candidato or '')}"
                if self.hass.services.has_service("notify", servizio):
                    telefoni.append(Telefono(nome, servizio))
                    break
            else:
                _LOGGER.warning(
                    "%s: nessun servizio notify.mobile_app per il telefono %s",
                    self.nome,
                    nome,
                )
        return telefoni

    def _indirizzi(self) -> list[str]:
        """Indirizzo di casa e indirizzo esterno di Home Assistant."""
        indirizzi: list[str] = []
        for opzioni in (
            {"allow_external": False, "allow_cloud": False},
            {"allow_internal": False, "prefer_external": True},
        ):
            try:
                url = get_url(self.hass, **opzioni)
            except NoURLAvailableError:
                continue
            if url not in indirizzi:
                indirizzi.append(url)
        return indirizzi

    async def _async_invia(
        self, tel: Telefono, azione: str, dati: dict[str, Any], ttl: int = 0
    ) -> bool:
        """Sveglia l'app con un comando alla Companion."""
        # Base64 senza "=": la Companion divide gli extra su virgole e due punti.
        pacco = (
            base64.urlsafe_b64encode(
                json.dumps(dati, ensure_ascii=False, separators=(",", ":")).encode()
            )
            .decode()
            .rstrip("=")
        )
        try:
            await self.hass.services.async_call(
                "notify",
                tel.servizio,
                {
                    "message": "command_broadcast_intent",
                    "data": {
                        "ttl": ttl,
                        "priority": "high",
                        "intent_package_name": APP_PACKAGE,
                        "intent_class_name": APP_RECEIVER,
                        "intent_action": azione,
                        "intent_extras": f"d:{pacco}:String",
                    },
                },
                blocking=True,
            )
        except Exception as err:  # noqa: BLE001 - un telefono non blocca gli altri
            _LOGGER.warning("%s: invio a %s non riuscito: %s", self.nome, tel.nome, err)
            return False
        return True

    @callback
    def _annulla(self, telefoni: list[Telefono], esito: str) -> None:
        """Ferma lo squillo e dice com'è finita, per il registro dell'app."""
        dati = {
            "i": self._ultimo_id,
            "g": self._gruppo,
            "e": esito,
            "r": self.risposta_da or "",
        }
        for tel in telefoni:
            self.hass.async_create_task(self._async_invia(tel, AZIONE_ANNULLA, dati))

    # --- comandi ---------------------------------------------------------

    async def async_chiama(self, testo: str | None = None) -> None:
        """Fa squillare i telefoni."""
        if self.in_corso:
            _LOGGER.debug("%s: chiamata già in corso, ignorata", self.nome)
            return
        telefoni = self._trova_telefoni(self.conf.get(CONF_TELEFONI, []))
        riserva = self._trova_telefoni(self.conf.get(CONF_RISERVA, []))
        servizi = {t.servizio for t in telefoni}
        riserva = [t for t in riserva if t.servizio not in servizi]
        if not telefoni:
            raise HomeAssistantError(
                f"{self.nome}: nessun telefono con la Companion trovato"
            )
        if not self._indirizzi():
            raise HomeAssistantError(
                "Imposta l'URL di Home Assistant in Impostazioni > Sistema > Rete"
            )
        self.risposta_da = None
        self._testo = testo or self.conf.get(CONF_TESTO) or ""
        self._gruppo = secrets.token_hex(8)
        self._inizio = int(time.time())
        self._riserva = riserva
        ripeti = int(self.conf.get(CONF_RIPETI, 0))
        # Con i telefoni di riserva serve almeno un secondo squillo.
        self._restano = max(ripeti, 1 if riserva else 0)

        # Foto e video partono subito: servono per il registro e per chi risponde.
        telecamera = self.conf.get(CONF_TELECAMERA)
        if telecamera:
            self.scatti.nuovo(self.hass, self._gruppo, telecamera)
            if ha_video(self.hass, telecamera):
                self.entry.async_create_background_task(
                    self.hass,
                    async_flusso(self.hass, telecamera),
                    "domhouse_call_flusso",
                )
        self.in_corso = True
        self._aggiorna(SQUILLA)
        if not await self._async_squilla(telefoni):
            raise HomeAssistantError(f"{self.nome}: nessun telefono raggiunto")

    def _pacco(self) -> dict[str, Any]:
        """Dati uguali per tutti i telefoni."""
        return {
            "g": self._gruppo,
            "o": self._inizio,
            "n": self.nome[:60],
            "m": self._testo[:240],
            "u": self._indirizzi(),
            "c": bool(self.conf.get(CONF_TELECAMERA)),
        }

    async def _async_squilla(self, telefoni: list[Telefono]) -> bool:
        """Un giro di squilli. Falso se nessun telefono è stato raggiunto."""
        sessione = Sessione(secrets.token_hex(8), telefoni)
        self.sessione = sessione
        self.scatti.autorizza(self._gruppo, telefoni)
        durata = int(self.conf.get(CONF_DURATA, DURATA_DEFAULT))
        self._imposta_timer(durata, self._async_senza_risposta)
        self.risposte = elenco(self.hass, self.conf)
        suoneria = self.conf.get(CONF_SUONERIA)
        comune = {
            **self._pacco(),
            "i": sessione.id,
            "s": durata,
            "f": int(time.time()) + durata,
            "v": ha_video(self.hass, self.conf.get(CONF_TELECAMERA)),
            "x": bool(self.conf.get(CONF_VOCE, True)),
            "k": bool(self.conf.get(CONF_SBLOCCO, True)),
            "p": [nome[:30] for nome, _ in self.pulsanti],
            "q": [r[:40] for r in self.risposte],
            # Ogni chiamata ha la sua categoria di notifica, quindi la sua suoneria.
            "y": hashlib.sha256(self.entry.entry_id.encode()).hexdigest()[:8],
            "r": suoneria if suoneria in SUONERIE else SUONERIE[0],
            "z": bool(self.conf.get(CONF_URGENTE, False)),
        }
        esiti = await asyncio.gather(
            *(
                self._async_invia(tel, AZIONE_CHIAMA, {**comune, "t": tel.token})
                for tel in telefoni
            )
        )
        if any(esiti) or self.sessione is not sessione:
            return True
        await self._async_senza_risposta()
        return self.in_corso

    async def _async_senza_risposta(self) -> None:
        """Nessuno ha risposto: richiama, oppure la chiamata è persa."""
        sessione = self.sessione
        if self._restano <= 0 or not sessione:
            await self.async_termina(PERSA)
            return
        self._restano -= 1
        self._chiudi_sessione(sessione, SQUILLA)
        self._annulla(sessione.telefoni, "")
        # Chi ha rifiutato non viene richiamato; dal secondo giro anche la riserva.
        prossimi = [
            Telefono(t.nome, t.servizio)
            for t in [*(t for t in sessione.telefoni if not t.rifiutata), *self._riserva]
        ]
        self._riserva = []
        self._coinvolti = {t.servizio: t for t in [*self._coinvolti.values(), *sessione.telefoni]}

        async def _richiama() -> None:
            await self._async_squilla(prossimi)

        self._imposta_timer(PAUSA_RIPETI, _richiama)

    @callback
    def _chiudi_sessione(self, sessione: Sessione, stato: str) -> None:
        self._ferma_timer()
        self.sessione = None
        sessione.stato = stato
        self._ultimo_id = sessione.id
        for chiudi in sessione.chiusure:
            chiudi()

    async def async_termina(self, stato: str = CHIUSA) -> None:
        """Chiude la chiamata, fa smettere di squillare e avvisa dell'esito."""
        if not self.in_corso:
            return
        self.in_corso = False
        self._restano = 0
        sessione = self.sessione
        self._ferma_timer()
        if sessione:
            self._chiudi_sessione(sessione, stato)
            self._annulla(sessione.telefoni, stato)
        coinvolti = {**self._coinvolti}
        for tel in sessione.telefoni if sessione else []:
            coinvolti[tel.servizio] = tel
        self._coinvolti = {}
        if stato == PERSA:
            avviso = bool(self.conf.get(CONF_PERSA, True))
            pacco = self._pacco()
            for tel in coinvolti.values():
                self.hass.async_create_task(
                    self._async_invia(
                        tel,
                        AZIONE_PERSA,
                        {**pacco, "i": self._gruppo, "t": tel.token, "a": avviso},
                        # Se il telefono è spento, l'avviso arriva quando si riaccende.
                        ttl=DURATA_SCATTI,
                    )
                )
        self._aggiorna(stato, risposta_da=self.risposta_da)

    async def async_risposta_rapida(self, tel: Telefono, numero: int) -> bool:
        """Fa dire un messaggio al campanello, solo per chi ha risposto."""
        sessione = self.sessione
        if (
            not sessione
            or sessione.risposta_da is not tel
            or not 0 <= numero < len(self.risposte)
        ):
            return False
        risposta = self.risposte[numero]
        self._evento("risposta_rapida", messaggio=risposta, risposta_da=tel.nome)
        try:
            async with asyncio.timeout(8):
                await async_di(self.hass, self.conf, risposta, Context())
        except Exception:
            _LOGGER.exception("%s: risposta rapida non riuscita", self.nome)
            return False
        return True

    async def async_rispondi(self, tel: Telefono) -> bool:
        """Un telefono ha risposto: gli altri smettono di squillare."""
        sessione = self.sessione
        if not sessione:
            return False
        if sessione.risposta_da:
            return sessione.risposta_da is tel
        sessione.risposta_da = tel
        sessione.stato = RISPOSTA
        self.risposta_da = tel.nome
        self._imposta_timer(DURATA_MASSIMA_RISPOSTA, self.async_termina)
        self._ultimo_id = sessione.id
        self._annulla([t for t in sessione.telefoni if t is not tel], RISPOSTA)
        self._aggiorna(RISPOSTA, risposta_da=tel.nome)
        return True

    async def async_rifiuta(self, tel: Telefono) -> None:
        """Un telefono ha rifiutato: gli altri continuano."""
        sessione = self.sessione
        if not sessione or sessione.risposta_da:
            return
        tel.rifiutata = True
        if all(t.rifiutata for t in sessione.telefoni):
            await self.async_termina(RIFIUTATA)

    async def async_pulsante(self, tel: Telefono, numero: int) -> bool:
        """Esegue le azioni di un pulsante, solo per chi ha risposto."""
        sessione = self.sessione
        if (
            not sessione
            or sessione.risposta_da is not tel
            or not 0 <= numero < len(self.pulsanti)
        ):
            return False
        nome, azioni = self.pulsanti[numero]
        contesto = Context()
        self._evento("pulsante", pulsante=nome, risposta_da=tel.nome)
        try:
            sequenza = await async_validate_actions_config(
                self.hass, cv.SCRIPT_SCHEMA(azioni)
            )
            script = Script(self.hass, sequenza, f"{self.nome}: {nome}", DOMAIN)
            esecuzione = self.hass.async_create_task(
                script.async_run(
                    {"chiamata": self.nome, "telefono": tel.nome}, contesto
                )
            )
            # Uno script lungo continua da solo: l'app non resta ad aspettare.
            await asyncio.wait([esecuzione], timeout=6)
            if esecuzione.done():
                esecuzione.result()
        except Exception:
            _LOGGER.exception("%s: pulsante %s non riuscito", self.nome, nome)
            return False
        return True

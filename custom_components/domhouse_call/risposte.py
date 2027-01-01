"""Risposte rapide: messaggi detti dal campanello o da una cassa.

- Entità "select" (Reolink "Play quick reply message"): le opzioni sono i
  messaggi registrati nell'app Reolink e li dice il campanello.
- Entità "media_player": i testi scritti nella configurazione, letti con la
  sintesi vocale di Home Assistant.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import Context, HomeAssistant

from .const import (
    CONF_RISPOSTE_TESTI,
    CONF_RISPOSTE_USCITA,
    CONF_RISPOSTE_VOCE,
    NUM_RISPOSTE,
)


def elenco(hass: HomeAssistant, conf: dict[str, Any]) -> list[str]:
    """Risposte disponibili adesso."""
    uscita: str = conf.get(CONF_RISPOSTE_USCITA) or ""
    if uscita.startswith("select."):
        stato = hass.states.get(uscita)
        if stato is None or stato.state == "unavailable":
            return []
        opzioni = [str(o) for o in stato.attributes.get("options", [])]
        return [o for o in opzioni if o.strip() and o != "off"][:NUM_RISPOSTE]
    if uscita and conf.get(CONF_RISPOSTE_VOCE):
        testi = conf.get(CONF_RISPOSTE_TESTI) or []
        return [t.strip() for t in testi if t.strip()][:NUM_RISPOSTE]
    return []


async def async_di(
    hass: HomeAssistant, conf: dict[str, Any], risposta: str, contesto: Context
) -> None:
    """Fa dire una risposta."""
    uscita: str = conf[CONF_RISPOSTE_USCITA]
    if uscita.startswith("select."):
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": uscita, "option": risposta},
            blocking=True,
            context=contesto,
        )
        return
    await hass.services.async_call(
        "tts",
        "speak",
        {
            "entity_id": conf[CONF_RISPOSTE_VOCE],
            "media_player_entity_id": uscita,
            "message": risposta,
        },
        blocking=True,
        context=contesto,
    )

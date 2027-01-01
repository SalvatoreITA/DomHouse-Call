"""Configurazione: una voce per ogni chiamata."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_DURATA,
    CONF_NOME,
    CONF_PERSA,
    CONF_RIPETI,
    CONF_RISERVA,
    CONF_RISPOSTE_TESTI,
    CONF_RISPOSTE_USCITA,
    CONF_RISPOSTE_VOCE,
    CONF_SBLOCCO,
    CONF_SUONERIA,
    CONF_TELECAMERA,
    CONF_TELEFONI,
    CONF_TESTO,
    CONF_URGENTE,
    CONF_VOCE,
    DOMAIN,
    DURATA_DEFAULT,
    NUM_PULSANTI,
    SUONERIE,
)

CAMPI = {
    vol.Optional(CONF_TESTO): selector.TextSelector(),
    vol.Required(CONF_TELEFONI): selector.DeviceSelector(
        selector.DeviceSelectorConfig(integration="mobile_app", multiple=True)
    ),
    vol.Optional(CONF_TELECAMERA): selector.EntitySelector(
        selector.EntitySelectorConfig(domain="camera")
    ),
    vol.Required(CONF_DURATA, default=DURATA_DEFAULT): selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=10, max=120, step=5, unit_of_measurement="s", mode="slider"
        )
    ),
    vol.Required(CONF_VOCE, default=True): selector.BooleanSelector(),
    vol.Required(CONF_SBLOCCO, default=True): selector.BooleanSelector(),
}
SCHEMA_NUOVA = vol.Schema({vol.Required(CONF_NOME): selector.TextSelector(), **CAMPI})
SCHEMA_MODIFICA = vol.Schema(CAMPI)
SCHEMA_PULSANTI = vol.Schema(
    {
        campo: tipo
        for n in range(1, NUM_PULSANTI + 1)
        for campo, tipo in (
            (vol.Optional(f"pulsante_{n}_nome"), selector.TextSelector()),
            (vol.Optional(f"pulsante_{n}_azioni"), selector.ActionSelector()),
        )
    }
)
SCHEMA_AVVISI = vol.Schema(
    {
        vol.Required(CONF_SUONERIA, default=SUONERIE[0]): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=SUONERIE, translation_key="suoneria", mode="dropdown"
            )
        ),
        vol.Required(CONF_URGENTE, default=False): selector.BooleanSelector(),
        vol.Required(CONF_RIPETI, default=0): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=5, step=1, mode="slider")
        ),
        vol.Optional(CONF_RISERVA): selector.DeviceSelector(
            selector.DeviceSelectorConfig(integration="mobile_app", multiple=True)
        ),
        vol.Required(CONF_PERSA, default=True): selector.BooleanSelector(),
        vol.Optional(CONF_RISPOSTE_USCITA): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["select", "media_player"])
        ),
        vol.Optional(CONF_RISPOSTE_VOCE): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="tts")
        ),
        vol.Optional(CONF_RISPOSTE_TESTI): selector.TextSelector(
            selector.TextSelectorConfig(multiple=True)
        ),
    }
)


def _risposte_incomplete(dati: dict[str, Any]) -> dict[str, str]:
    """Con una cassa servono la voce e almeno un testo."""
    if not (dati.get(CONF_RISPOSTE_USCITA) or "").startswith("media_player."):
        return {}
    if not dati.get(CONF_RISPOSTE_VOCE):
        return {CONF_RISPOSTE_VOCE: "manca_voce"}
    if not any(t.strip() for t in dati.get(CONF_RISPOSTE_TESTI) or []):
        return {CONF_RISPOSTE_TESTI: "mancano_testi"}
    return {}


def _pulsanti_incompleti(dati: dict[str, Any]) -> dict[str, str]:
    """Un pulsante vuole sia il nome sia l'azione."""
    errori = {}
    for n in range(1, NUM_PULSANTI + 1):
        nome, azioni = f"pulsante_{n}_nome", f"pulsante_{n}_azioni"
        if bool(dati.get(nome)) != bool(dati.get(azioni)):
            errori[azioni if dati.get(nome) else nome] = "pulsante_incompleto"
    return errori


class ChiamateConfigFlow(ConfigFlow, domain=DOMAIN):
    """Crea una chiamata."""

    VERSION = 1

    def __init__(self) -> None:
        self._dati: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Nome, telefoni e telecamera."""
        errori = {}
        if user_input is not None:
            if user_input[CONF_TELEFONI]:
                self._dati = user_input
                return await self.async_step_pulsanti()
            errori[CONF_TELEFONI] = "nessun_telefono"
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(SCHEMA_NUOVA, user_input),
            errors=errori,
        )

    async def async_step_pulsanti(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pulsanti della chiamata."""
        errori = {}
        if user_input is not None:
            errori = _pulsanti_incompleti(user_input)
            if not errori:
                self._dati = {**self._dati, **user_input}
                return await self.async_step_avvisi()
        return self.async_show_form(
            step_id="pulsanti",
            data_schema=self.add_suggested_values_to_schema(
                SCHEMA_PULSANTI, user_input
            ),
            errors=errori,
        )

    async def async_step_avvisi(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Suoneria, chiamate perse e risposte rapide."""
        errori = {}
        if user_input is not None:
            errori = _risposte_incomplete(user_input)
            if not errori:
                opzioni = {**self._dati, **user_input}
                nome = opzioni.pop(CONF_NOME)
                return self.async_create_entry(title=nome, data={}, options=opzioni)
        return self.async_show_form(
            step_id="avvisi",
            data_schema=self.add_suggested_values_to_schema(SCHEMA_AVVISI, user_input),
            errors=errori,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return ChiamateOptionsFlow()


class ChiamateOptionsFlow(OptionsFlow):
    """Modifica una chiamata."""

    def __init__(self) -> None:
        self._dati: dict[str, Any] = {}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errori = {}
        if user_input is not None:
            if user_input[CONF_TELEFONI]:
                self._dati = user_input
                return await self.async_step_pulsanti()
            errori[CONF_TELEFONI] = "nessun_telefono"
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                SCHEMA_MODIFICA, user_input or self.config_entry.options
            ),
            errors=errori,
        )

    async def async_step_pulsanti(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errori = {}
        if user_input is not None:
            errori = _pulsanti_incompleti(user_input)
            if not errori:
                self._dati = {**self._dati, **user_input}
                return await self.async_step_avvisi()
        return self.async_show_form(
            step_id="pulsanti",
            data_schema=self.add_suggested_values_to_schema(
                SCHEMA_PULSANTI,
                user_input if user_input is not None else self.config_entry.options,
            ),
            errors=errori,
        )

    async def async_step_avvisi(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errori = {}
        if user_input is not None:
            errori = _risposte_incomplete(user_input)
            if not errori:
                return self.async_create_entry(data={**self._dati, **user_input})
        return self.async_show_form(
            step_id="avvisi",
            data_schema=self.add_suggested_values_to_schema(
                SCHEMA_AVVISI,
                user_input if user_input is not None else self.config_entry.options,
            ),
            errors=errori,
        )

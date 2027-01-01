"""Costanti di DomHouse Call - Salvatore Lentini · DomHouse.it"""

DOMAIN = "domhouse_call"
EVENTO = "domhouse_call_evento"

CONF_NOME = "nome"
CONF_TESTO = "testo"
CONF_TELECAMERA = "telecamera"
CONF_TELEFONI = "telefoni"
CONF_DURATA = "durata"
CONF_SBLOCCO = "sblocco"
CONF_VOCE = "voce"
NUM_PULSANTI = 4
CONF_SUONERIA = "suoneria"
CONF_URGENTE = "urgente"
CONF_RIPETI = "ripeti"
CONF_RISERVA = "telefoni_riserva"
CONF_PERSA = "avviso_persa"
CONF_RISPOSTE_USCITA = "risposte_uscita"
CONF_RISPOSTE_VOCE = "risposte_voce"
CONF_RISPOSTE_TESTI = "risposte_testi"
NUM_RISPOSTE = 6
SUONERIE = ["telefono", "campanello", "avviso", "allarme"]
# Pausa tra uno squillo non risposto e il successivo.
PAUSA_RIPETI = 5
# La foto di chi ha chiamato resta disponibile ai telefoni per il registro.
DURATA_SCATTI = 24 * 3600
MAX_SCATTI = 20

DURATA_DEFAULT = 30
# Una chiamata risposta e mai chiusa finisce da sola dopo questo tempo.
DURATA_MASSIMA_RISPOSTA = 180

APP_PACKAGE = "it.domhouse.call"
APP_RECEIVER = "it.domhouse.call.ComandoReceiver"
AZIONE_CHIAMA = "it.domhouse.call.CHIAMA"
AZIONE_ANNULLA = "it.domhouse.call.ANNULLA"
AZIONE_PERSA = "it.domhouse.call.PERSA"

A_RIPOSO = "a_riposo"
SQUILLA = "squilla"
RISPOSTA = "risposta"
RIFIUTATA = "rifiutata"
PERSA = "persa"
CHIUSA = "chiusa"
STATI = [A_RIPOSO, SQUILLA, RISPOSTA, RIFIUTATA, PERSA, CHIUSA]

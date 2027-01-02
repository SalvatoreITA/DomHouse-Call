# 📞 DomHouse Call

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![version](https://img.shields.io/badge/version-v0.3.0-blue.svg)](https://github.com/SalvatoreITA/DomHouse-Call/releases)
[![license](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![app Android](https://img.shields.io/badge/app_Android-presto_disponibile-lightgrey.svg)](#app)
[![maintainer](https://img.shields.io/badge/maintainer-Salvatore_Lentini_--_DomHouse.it-green.svg)](https://www.domhouse.it)

## 📖 Descrizione

Custom component per Home Assistant che fa **squillare il telefono come una vera chiamata**: suoneria, schermo intero, video della telecamera, voce e pulsanti per agire. Per il campanello, l'allarme, il fumo, una perdita d'acqua o quello che vuoi tu.

> [!IMPORTANT]
> Per ricevere le chiamate serve l'app Android **DomHouse Call**, **presto disponibile**. Senza app l'integrazione si installa e si configura, ma il telefono non squilla.

**Indice:** [Caratteristiche](#caratteristiche) · [App Android](#app) · [Requisiti](#requisiti) · [Installazione](#installazione) · [Configurazione](#configurazione) · [Risposte rapide](#risposte) · [Blueprint](#blueprint) · [Automazioni](#automazioni) · [Entità](#entita) · [Come funziona](#funziona) · [Sicurezza](#sicurezza) · [Problemi comuni](#problemi)

<a id="caratteristiche"></a>

## ✨ Caratteristiche

- **Più chiamate**: una voce per ogni uso (Campanello, Allarme, Fumo...), ognuna con telefoni, telecamera, suoneria e pulsanti suoi.
- **Più telefoni insieme**: se uno risponde, gli altri smettono di squillare.
- **Foto e video dal vivo** con audio della telecamera: WebRTC in casa, HLS da fuori.
- **Voce**: quando rispondi, il telefono legge il testo della chiamata.
- **Fino a 4 pulsanti** con le azioni che vuoi (apri cancello, accendi luci, disattiva allarme...), con sblocco del telefono opzionale.
- **Risposte rapide** dette dal campanello Reolink o da una cassa.
- **Suoneria diversa per ogni chiamata** e modalità **urgente**, che suona anche in silenzioso.
- **Richiamo** se nessuno risponde e **telefoni di riserva**.
- **Chiamata persa** con foto e **registro** delle ultime 100 chiamate sul telefono.
- **Nessun abbonamento e nessun account**: usa le notifiche dell'app di Home Assistant.

<a id="app"></a>

## 📱 App Android

🚧 **Presto disponibile.**

![Anteprima dell'app DomHouse Call: chiamata in arrivo, dopo la risposta e registro chiamate](images/preview.png)

*Anteprima illustrativa delle schermate, con immagini della telecamera di esempio.*

È l'app che riceve la chiamata e mostra la schermata con video, pulsanti e registro. Funzionerà con **Android 8 o successivo**, accanto all'app ufficiale di Home Assistant. Non è prevista una versione per iPhone.

Quando uscirà, la troverai nelle [Release](https://github.com/SalvatoreITA/DomHouse-Call/releases) di questa pagina: premi **Watch → Custom → Releases** per ricevere l'avviso.

<a id="requisiti"></a>

## 📋 Requisiti

- Home Assistant **2026.1** o successivo.
- L'app Android **DomHouse Call** (presto disponibile).
- Su ogni telefono l'app **Home Assistant** del Play Store, collegata a casa tua. La versione *minimal* non riceve le notifiche push.
- Indirizzo locale ed esterno impostati in **Impostazioni → Sistema → Rete**.
- Facoltativa: una telecamera già presente in Home Assistant.

<a id="installazione"></a>

## 📦 Installazione

### Opzione A — HACS (consigliata)

1. In HACS apri il menu **⋮ → Repository personalizzati**.
2. Incolla `https://github.com/SalvatoreITA/DomHouse-Call`, tipo **Integrazione**, poi **Aggiungi**.
3. Cerca **DomHouse Call**, installalo e **riavvia** Home Assistant.

### Opzione B — Manuale

1. Copia la cartella `custom_components/domhouse_call/` dentro `config/custom_components/`.
2. **Riavvia** Home Assistant.

<a id="configurazione"></a>

## ⚙️ Configurazione

Vai in **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** e cerca **DomHouse Call**. Aggiungila una volta per ogni chiamata.

| Campo | Descrizione |
| ----- | ----- |
| **Nome** | Es. `Campanello`: appare sullo schermo e diventa parte degli entity_id. |
| **Testo** | Riga sotto al nome, letta a voce quando rispondi. |
| **Telefoni** | Uno o più telefoni con l'app Home Assistant. |
| **Telecamera** | Facoltativa. Da fuori casa è meglio il flusso a bassa risoluzione. |
| **Durata dello squillo** | Da 10 a 120 secondi. |
| **Sblocco per i pulsanti** | Consigliato se un pulsante apre cancelli o porte. |
| **Pulsanti** | Fino a 4, ognuno con nome e azioni. |
| **Suoneria** | Quella del telefono, Campanello, Avviso o Allarme. |
| **Chiamata urgente** | Suona al volume della sveglia, anche in silenzioso. |
| **Richiama** | Fino a 5 volte se nessuno risponde. |
| **Telefoni di riserva** | Squillano dal secondo giro. |
| **Chiamata persa** | Notifica con la foto di chi ha chiamato. |

Per cambiare le impostazioni premi **Configura** sulla chiamata.

<a id="risposte"></a>

## 💬 Risposte rapide

Dopo aver risposto puoi far dire un messaggio, ad esempio "Arrivo subito".

- **Campanello Reolink**: scegli l'entità `select` **Play quick reply message**. Parla il campanello, con i messaggi registrati nell'app Reolink.
- **Cassa**: scegli un `media_player`, una voce `tts` e scrivi fino a 6 messaggi.

<a id="blueprint"></a>

## 🧩 Blueprint "Chiamami quando..."

Per far partire una chiamata senza scrivere YAML: scegli i sensori, la chiamata e il testo.

[![Importa il blueprint in Home Assistant](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FSalvatoreITA%2FDomHouse-Call%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdomhouse%2Fdh_domhouse_call_chiamami_quando.yaml)

- **Sensori**: uno o più, per porte, movimento, fumo, acqua, blackout e campanelli, anche di tipo `event`.
- **Durata**: ad esempio solo se il frigo resta aperto da 5 minuti.
- **Testo** con i segnaposto `{nome}`, `{stato}` e `{ora}`.
- **Filtri facoltativi**: solo se non c'è nessuno in casa, solo in una fascia oraria.
- **Pausa minima** tra due chiamate, per evitare squilli a raffica.

Per fumo, acqua e gas accendi **Chiama anche se il sensore torna online già attivo**. Se preferisci copiarlo a mano, il file è [qui](blueprints/automation/domhouse/dh_domhouse_call_chiamami_quando.yaml) e va in `config/blueprints/automation/domhouse/`.

<a id="automazioni"></a>

## 🤖 Automazioni

Se preferisci scrivere la tua automazione, il modo più semplice è premere il pulsante della chiamata:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.IL_TUO_CAMPANELLO
    from: "off"
    to: "on"
actions:
  - action: button.press
    target:
      entity_id: button.campanello_fai_squillare
```

Per cambiare il testo ogni volta usa l'azione `domhouse_call.chiama`, scegliendo la chiamata dall'editor visuale:

```yaml
- action: domhouse_call.chiama
  continue_on_error: true
  data:
    chiamata: ID_DELLA_CHIAMATA
    testo: "Aperta: {{ trigger.to_state.name }}"
```

`domhouse_call.chiudi` chiude la chiamata in corso.

<a id="entita"></a>

## 📊 Entità ed evento

Esempio con nome `Campanello`:

| Entità | Cosa fa |
| ----- | ----- |
| `button.campanello_fai_squillare` | Fa partire la chiamata. |
| `button.campanello_chiudi` | Chiude la chiamata. |
| `sensor.campanello_stato` | `a_riposo`, `squilla`, `risposta`, `rifiutata`, `persa`, `chiusa`. L'attributo `risposta_da` dice chi ha risposto. |

L'evento `domhouse_call_evento` porta `chiamata`, `tipo` (gli stati qui sopra, più `pulsante` e `risposta_rapida`), `pulsante`, `messaggio` e `risposta_da`.

<a id="funziona"></a>

## 🔍 Come funziona

1. Home Assistant manda un comando all'app ufficiale, che sveglia DomHouse Call.
2. Il telefono squilla e si collega direttamente al tuo Home Assistant per foto, video e pulsanti.
3. Se non risponde nessuno, richiama oppure segna la chiamata come persa.

- Chi rifiuta non viene richiamato, gli altri continuano a squillare.
- I pulsanti funzionano solo per chi ha risposto.
- Una chiamata risposta e non chiusa finisce da sola dopo 3 minuti.
- Senti la telecamera, ma per ora non puoi parlare verso il campanello.

<a id="sicurezza"></a>

## 🔒 Sicurezza

- Ogni chiamata usa un codice casuale diverso per telefono, valido solo per quella chiamata e per i suoi pulsanti.
- Il comando con il codice passa dal servizio push dell'app di Home Assistant e **non è cifrato da un capo all'altro**.
- Da fuori casa usa un indirizzo `https`.
- Per allarme e fumo è un **avviso in più**: non sostituisce sirene e rilevatori. Senza internet o a telefono spento non squilla.

<a id="problemi"></a>

## 🔧 Problemi comuni

- **Il telefono non squilla**: controlla che l'app DomHouse Call sia installata e sia stata aperta almeno una volta, e che al telefono arrivino le normali notifiche di Home Assistant.
- **"Nessun telefono trovato"**: il telefono scelto deve avere il suo servizio `notify.mobile_app_...`.
- **Il video non parte**: resta la foto. Prova il flusso a bassa risoluzione, perché quello principale può essere in H.265 e non tutti i telefoni lo riproducono.
- **Da fuori casa niente foto**: controlla l'indirizzo esterno in **Impostazioni → Sistema → Rete**.

## ☕ Supporta il Progetto

Ogni piccolo supporto fa un'enorme differenza: mi aiuta a mantenere vivo l'entusiasmo e mi stimola a creare e condividere nuove soluzioni per la community. Grazie di cuore per il tuo aiuto! 🚀

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/salvatore_dh)

## 📄 Licenza

Distribuito con licenza [MIT](LICENSE). Per il video usa [hls.js](https://github.com/video-dev/hls.js), licenza Apache 2.0, incluso nella cartella `web`.

## ❤️ Crediti
Sviluppato da [Salvatore Lentini - DomHouse.it](https://www.domhouse.it)

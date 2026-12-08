"""LAB-AI-05 — Applicazione con modello pre-addestrato, test double e verifica.

Starter da completare. Ogni funzione o metodo marcato con `NotImplementedError`
va realizzato seguendo il contratto descritto nel docstring; i test pubblici in
`tests/test_lab_05.py` (casi LABAI05-01 … LABAI05-12) verificano il risultato.

Gli estratti si trovano nella cartella `dataset/` della Curvatura AI:
`sentiment_estratto.csv` (180 frasi), `sentiment_controllo.csv` (60 frasi di
controllo disgiunte, per la griglia sulle allucinazioni) e
`sms_spam_estratto.csv` (400 messaggi, 52 spam). Nessun test chiama la rete:
si verificano le parti pure dell'adattatore e la sua gestione dei corpi HTTP
non decodificabili tramite risposte simulate.
"""

import csv
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Protocol

from dotenv import load_dotenv

CARTELLA_DATASET = Path(__file__).resolve().parents[2] / "dataset"
PERCORSO_SENTIMENT = CARTELLA_DATASET / "uci-331-sentiment" / "sentiment_estratto.csv"
PERCORSO_CONTROLLO = CARTELLA_DATASET / "uci-331-sentiment" / "sentiment_controllo.csv"
PERCORSO_SMS = CARTELLA_DATASET / "uci-228-sms-spam" / "sms_spam_estratto.csv"

ETICHETTA_SENTIMENT = {0: "negativo", 1: "positivo"}

# ------------------------------------------------------------ eccezioni di dominio


class ErroreModello(Exception):
    """Base delle eccezioni di dominio dell'integrazione con il modello."""


class ServizioModelloNonDisponibile(ErroreModello):
    """Errore transitorio: rete assente, timeout, 429 o 5xx dell'adattatore."""

    def __init__(self, messaggio: str) -> None:
        super().__init__(messaggio)


class CredenzialiModelloNonValide(ErroreModello):
    """Errore permanente di autenticazione: 401 o 403 dell'adattatore."""

    def __init__(self, messaggio: str) -> None:
        super().__init__(messaggio)


class RispostaModelloNonValida(ErroreModello):
    """La risposta ricevuta non è JSON valido o viola lo schema del dominio."""

    def __init__(self, messaggio: str) -> None:
        super().__init__(messaggio)


# ------------------------------------------------------------ configurazione sicura


@dataclass(frozen=True)
class ConfigurazioneAI:
    """Le tre impostazioni del servizio, lette dal file `.env`.

    `from_env` legge `AI_BASE_URL`, `AI_MODEL` e `AI_API_KEY`; i segnaposto di
    `.env.example` e i campi vuoti vengono segnalati con un `RuntimeError` che
    nomina soltanto i campi da correggere, senza mai mostrare il valore della
    chiave. `rappresenta` produce una descrizione sicura per i log.
    """

    base_url: str
    modello: str
    api_key: str

    SEGNAPosti: ClassVar[dict[str, str]] = {
        "AI_BASE_URL": "https://api.example.org/v1",
        "AI_MODEL": "nome-modello",
        "AI_API_KEY": "INSERIRE_CHIAVE_PERSONALE",
    }

    @classmethod
    def from_env(cls, percorso: Path | None = None) -> "ConfigurazioneAI":
        if percorso is not None:
            load_dotenv(percorso, override=False, encoding="utf-8")
        else:
            load_dotenv(Path.cwd() / ".env", override=False, encoding="utf-8")
        campi_da_configurare = []
        valori = {}
        for nome, segnaposto in cls.SEGNAPosti.items():
            valore = os.environ.get(nome, "").strip()
            valori[nome] = valore
            if not valore or valore == segnaposto:
                campi_da_configurare.append(nome)
        if campi_da_configurare:
            elenco = ", ".join(campi_da_configurare)
            raise RuntimeError(f"Configurare queste variabili: {elenco}")
        return cls(
            base_url=valori["AI_BASE_URL"].rstrip("/"),
            modello=valori["AI_MODEL"],
            api_key=valori["AI_API_KEY"],
        )

    def rappresenta(self) -> str:
        """Descrizione sicura della configurazione: la chiave non compare."""
        chiave_mascherata = "*" * 8 if self.api_key else ""
        return (
            f"ConfigurazioneAI(base_url={self.base_url!r}, "
            f"modello={self.modello!r}, api_key={chiave_mascherata!r})"
        )


# ------------------------------------------------------------ protocollo e prompt


class ModelloLinguistico(Protocol):
    """Contratto del collaboratore che genera testo.

    `sistema` contiene le istruzioni di sistema che fissano il compito e il
    formato; `utente` contiene il dato da elaborare. Il servizio applicativo
    dipende soltanto da questo contratto: l'adattatore HTTP e i test double
    sono intercambiabili perché espongono la medesima operazione.
    """

    def completa(self, sistema: str, utente: str) -> str: ...


SISTEMA_SENTIMENT = (
    "Sei un classificatore di sentiment. Analizza il testo ricevuto e rispondi "
    "esclusivamente con un oggetto JSON, senza testo aggiuntivo, con esattamente "
    'tre campi: "etichetta" con valore "positivo" oppure "negativo"; '
    '"confidenza", un numero fra 0.0 e 1.0; "motivazione", una stringa breve '
    "che cita soltanto parole presenti nel testo. Non inventare dettagli assenti "
    "dal testo."
)

SISTEMA_SPAM = (
    "Sei un filtro antispam. Analizza il messaggio ricevuto e rispondi "
    "esclusivamente con un oggetto JSON, senza testo aggiuntivo, con esattamente "
    'tre campi: "etichetta" con valore "spam" oppure "lecito"; '
    '"confidenza", un numero fra 0.0 e 1.0; "motivazione", una stringa breve '
    "che cita soltanto parole presenti nel messaggio."
)


# ------------------------------------------------------------ validazione dell'output


def estrai_json(testo: str) -> object:
    """Estrae e decodifica il primo oggetto JSON da una risposta testuale.

    Se il testo racchiude il JSON in un delimitatore di blocco di codice
    Markdown (` ```json ... ``` `) si prenda soltanto il contenuto del
    delimitatore; altrimenti si usi il testo intero dopo la rimozione
    degli spazi ai bordi. Con `json.loads` si decodifichi il testo; un JSON
    malformato o assente solleva `RispostaModelloNonValida` con il motivo
    della decodifica fallita.
    """
    raise NotImplementedError("Completare estrai_json: vedere il docstring")


def valida_classificazione(
    dato: object, etichette: tuple[str, ...] = ("positivo", "negativo")
) -> dict:
    """Verifica che il dato decodificato rispetti lo schema del dominio.

    Il dato deve essere un dizionario con esattamente le tre chiavi
    `etichetta` (un valore fra quelli ammessi da `etichette`), `confidenza`
    (numero `int` o `float`, esclusi i booleani, nell'intervallo
    `[0.0, 1.0]`) e `motivazione` (stringa non vuota dopo la rimozione degli
    spazi ai bordi). Il confronto fra la motivazione e il testo originale
    appartiene alla griglia di controllo. Ogni violazione va raccolta in
    un'unica eccezione `RispostaModelloNonValida` che elenca tutti i problemi
    trovati. In caso
    di successo restituire il dizionario normalizzato, con `confidenza`
    convertita a `float` e `motivazione` senza spazi ai bordi.
    """
    raise NotImplementedError("Completare valida_classificazione: vedere il docstring")


# ------------------------------------------------------------ adattatore HTTP


class ClientOpenAICompatibile:
    """Adattatore HTTP verso un endpoint `/chat/completions` OpenAI-compatibile.

    `completa` è fornita: costruisce il corpo con `costruisci_corpo`, invia la
    richiesta `POST` all'indirizzo `{base_url}/chat/completions` con intestazione
    `Authorization: Bearer …` e un timeout finito, decodifica la risposta e
    legge il testo con `estrai_contenuto`. I guasti trasportati diventano
    eccezioni di dominio: `401` e `403` → `CredenzialiModelloNonValide`,
    `429` e gli errori `5xx` e di rete → `ServizioModelloNonDisponibile`.
    Un corpo HTTP che non è JSON UTF-8 valido diventa
    `RispostaModelloNonValida`. Le due operazioni pure sono da completare.
    """

    def __init__(
        self,
        configurazione: ConfigurazioneAI,
        temperature: float = 0.0,
        max_tokens: int = 64,
        timeout_s: float = 30.0,
    ) -> None:
        if not 0.0 <= temperature <= 2.0:
            raise ValueError("temperature deve stare in [0.0, 2.0]")
        if max_tokens < 1:
            raise ValueError("max_tokens deve essere almeno 1")
        self.configurazione = configurazione
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout_s = timeout_s

    def costruisci_corpo(self, sistema: str, utente: str) -> dict:
        """Corpo JSON della richiesta secondo il contratto Chat Completions.

        Il corpo contiene `model` (il nome del modello della configurazione),
        `messages` con esattamente due messaggi — l'istruzione di sistema con
        ruolo `system` e il dato con ruolo `user` — e i parametri
        `temperature` e `max_tokens` dell'adattatore.
        """
        raise NotImplementedError("Completare costruisci_corpo: vedere il docstring")

    @staticmethod
    def estrai_contenuto(risposta: object) -> str:
        """Legge `choices[0].message.content` verificando la struttura.

        Una risposta con struttura inattesa (non un oggetto, senza lista
        `choices`, con lista vuota, senza oggetto `message` o con `content`
        non testuale) solleva `RispostaModelloNonValida`.
        """
        raise NotImplementedError("Completare estrai_contenuto: vedere il docstring")

    def completa(self, sistema: str, utente: str) -> str:
        """Esegue la richiesta HTTP e restituisce il testo generato."""
        import urllib.error
        import urllib.request

        corpo = json.dumps(
            self.costruisci_corpo(sistema, utente), ensure_ascii=False
        ).encode("utf-8")
        indirizzo = f"{self.configurazione.base_url}/chat/completions"
        richiesta = urllib.request.Request(
            indirizzo,
            data=corpo,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.configurazione.api_key}",
            },
        )
        try:
            with urllib.request.urlopen(richiesta, timeout=self.timeout_s) as esito:
                risposta = json.loads(esito.read().decode("utf-8"))
        except urllib.error.HTTPError as errore:
            if errore.code in (401, 403):
                raise CredenzialiModelloNonValide(
                    f"credenziali rifiutate dal servizio (HTTP {errore.code})"
                ) from errore
            if errore.code == 429 or 500 <= errore.code < 600:
                raise ServizioModelloNonDisponibile(
                    f"servizio temporaneamente non disponibile (HTTP {errore.code})"
                ) from errore
            raise ServizioModelloNonDisponibile(
                f"risposta HTTP inattesa dal servizio (HTTP {errore.code})"
            ) from errore
        except (urllib.error.URLError, TimeoutError) as errore:
            raise ServizioModelloNonDisponibile(
                "servizio irraggiungibile o timeout scaduto"
            ) from errore
        except (UnicodeDecodeError, json.JSONDecodeError) as errore:
            raise RispostaModelloNonValida(
                "la risposta HTTP non contiene JSON UTF-8 valido"
            ) from errore
        return self.estrai_contenuto(risposta)


# ------------------------------------------------------------ test double


class StubModello:
    """Test double che restituisce risposte predefinite in ordine.

    `completa` restituisce le risposte della lista nell'ordine: alla
    `n`-esima chiamata la `n`-esima risposta; esaurita la lista restituisce
    sempre l'ultima. Il costruttore è fornito; una lista vuota solleva
    `ValueError` alla costruzione.
    """

    def __init__(self, risposte: list[str]) -> None:
        if not risposte:
            raise ValueError("lo stub richiede almeno una risposta predefinita")
        self.risposte = list(risposte)
        self._prossima = 0

    def completa(self, sistema: str, utente: str) -> str:
        raise NotImplementedError(
            "Completare StubModello.completa: vedere il docstring"
        )


class SpyModello:
    """Test double che registra ogni chiamata e delega a un altro modello.

    Ogni invocazione appende a `chiamate` un dizionario con `sistema`,
    `utente` ed `esito` (`ok` oppure il nome della classe dell'eccezione
    sollevata), quindi delega all'oggetto ricevuto, restituendone il risultato
    o rilanciandone l'eccezione. Il costruttore, la proprietà `conteggio` e la
    gestione dell'eccezione sono descritti qui: `completa` è da completare.
    """

    def __init__(self, modello: ModelloLinguistico) -> None:
        self.modello = modello
        self.chiamate: list[dict] = []

    @property
    def conteggio(self) -> int:
        return len(self.chiamate)

    def completa(self, sistema: str, utente: str) -> str:
        raise NotImplementedError("Completare SpyModello.completa: vedere il docstring")


# ------------------------------------------------------------ politica di ripetizione


def riprova(
    modello: ModelloLinguistico,
    sistema: str,
    utente: str,
    max_tentativi: int = 2,
) -> str:
    """Ripete la chiamata solo sugli errori transitori, al massimo `max_tentativi`.

    `ServizioModelloNonDisponibile` viene ritentata finché i tentativi non
    sono esauriti; `CredenzialiModelloNonValide` e `RispostaModelloNonValida`
    non vengono ritentate, perché un nuovo invio produrrebbe lo stesso esito.
    """
    raise NotImplementedError("Completare riprova: vedere il docstring")


# ------------------------------------------------------------ servizio applicativo


class ClassificatoreSentiment:
    """Servizio applicativo che classifica il sentiment tramite il modello.

    Il classificatore riceve un collaboratore conforme al protocollo
    `ModelloLinguistico`: nelle prove offline uno stub o un fake, nella prova
    di integrazione l'adattatore HTTP. `classifica` invia istruzione di
    sistema e testo, estrae il JSON e valida lo schema; ogni guasto arriva al
    chiamante come eccezione di dominio. La classe è fornita: funziona appena
    `estrai_json` e `valida_classificazione` sono completate.
    """

    def __init__(self, modello: ModelloLinguistico) -> None:
        self.modello = modello

    def classifica(self, testo: str) -> dict:
        risposta = self.modello.completa(SISTEMA_SENTIMENT, testo)
        return valida_classificazione(estrai_json(risposta))


def classifica_lotto(
    modello: ModelloLinguistico,
    testi: list[str],
    sistema: str = SISTEMA_SENTIMENT,
) -> dict:
    """Elabora un lotto di testi raccogliendo esiti per singolo elemento.

    Un fallimento su un elemento (`ServizioModelloNonDisponibile` o
    `RispostaModelloNonValida`) non interrompe il lotto: l'esito dell'elemento
    registra il tipo dell'eccezione nel campo `tipo` e l'elaborazione prosegue
    con il successivo. Restituire il dizionario con i conteggi `successi` e
    `fallimenti` e la lista `esiti`; ogni esito ha i campi `testo` ed `esito`
    (`successo` con `dato`, oppure `fallimento` con `tipo` e `messaggio`).
    """
    raise NotImplementedError("Completare classifica_lotto: vedere il docstring")


# ------------------------------------------------------------ filtro lessicale esplicito


class FiltroLessicaleSpam:
    """Filtro deterministico a punteggio per SMS Spam, riferimento del confronto.

    Ogni parola della lista `PESI` contribuisce il proprio peso al punteggio
    del messaggio (conteggio senza distinzione di maiuscole, con `re.findall`
    sul pattern `[a-z]+` del testo in minuscolo); il messaggio è dichiarato
    spam quando il punteggio raggiunge la `soglia`. Il costruttore, `filtro`
    e i pesi sono forniti: `punteggio` è da completare.
    """

    PESI: ClassVar[dict[str, float]] = {
        "free": 2,
        "gratis": 3,
        "won": 3,
        "winner": 3,
        "win": 2,
        "prize": 3,
        "claim": 2,
        "cash": 2,
        "award": 2,
        "congratulations": 3,
        "selected": 2,
        "guaranteed": 3,
        "urgent": 2,
        "offer": 2,
        "ringtone": 3,
        "quiz": 2,
        "txt": 1,
        "call": 1,
        "mobile": 1,
        "tone": 2,
        "compensation": 3,
        "voucher": 2,
    }
    SOGLIA_PREDEFINITA = 3.0

    def __init__(self, soglia: float = SOGLIA_PREDEFINITA) -> None:
        if soglia <= 0:
            raise ValueError("la soglia deve essere positiva")
        self.soglia = soglia

    def punteggio(self, testo: str) -> float:
        """Somma dei pesi delle parole del messaggio presenti in `PESI`."""
        raise NotImplementedError(
            "Completare FiltroLessicaleSpam.punteggio: vedere il docstring"
        )

    def filtro(self, testo: str) -> bool:
        """`True` se il messaggio è dichiarato spam."""
        return self.punteggio(testo) >= self.soglia


# ------------------------------------------------------------ matrice di confusione


def matrice_confusione(
    y_veri: list, y_predetti: list, positivo: object
) -> dict[str, int]:
    """Matrice di confusione binaria con la classe positiva dichiarata.

    Restituisce il dizionario con le chiavi `VP`, `VN`, `FP` e `FN`; ogni
    etichetta diversa da `positivo` è classe negativa. Lunghezze diverse:
    sollevare `ValueError`. La funzione è fornita.
    """
    if len(y_veri) != len(y_predetti):
        raise ValueError("le due liste devono avere la stessa lunghezza")
    vp = vn = fp = fn = 0
    for vero, predetto in zip(y_veri, y_predetti):
        positivo_vero = vero == positivo
        positivo_predetto = predetto == positivo
        if positivo_vero and positivo_predetto:
            vp += 1
        elif positivo_vero:
            fn += 1
        elif positivo_predetto:
            fp += 1
        else:
            vn += 1
    return {"VP": vp, "VN": vn, "FP": fp, "FN": fn}


# ------------------------------------------------------------ griglia di controllo


def griglia_controllo(
    modello: ModelloLinguistico,
    frasi: list[str],
    etichette_attese: list[str],
) -> dict:
    """Verifica le risposte del modello su un insieme di controllo con esito noto.

    Per ogni frase si classifica l'esito nella prima categoria che scatta,
    nell'ordine: `schema_invalido` (la risposta non è JSON valido o viola lo
    schema), `etichetta_errata` (lo schema è valido ma l'etichetta differisce
    da quella attesa), `motivazione_non_supportata` (l'etichetta è corretta ma
    la motivazione contiene parole di almeno quattro lettere assenti dal testo,
    confronto senza distinzione di maiuscole) e `coerente`. Il controllo della
    motivazione è un'euristica dichiarata: segnala i sospetti da leggere a
    mano, non prova da sola l'allucinazione. Restituire il dizionario con i
    conteggi per categoria in `conteggi` e la lista dei `dettagli` (ogni
    dettaglio ha `frase`, `categoria` e `dettaglio`, vuoto per `coerente`).
    Lunghezze diverse fra frasi ed etichette attese: sollevare `ValueError`.
    """
    raise NotImplementedError("Completare griglia_controllo: vedere il docstring")


# ------------------------------------------------------------ doppio di prova spam e caricamento


class FakeModelloSpam:
    """Doppio di prova per il filtro antispam, fornito dal laboratorio.

    La regola semplificata usa i segnaposto dei recapiti mascherati
    (`<URL>`, `<TEL>`), la lunghezza del messaggio e i simboli di denaro:
    i pattern dell'estratto sostituiscono i recapiti reali, quindi la regola
    non usa alcun dato personale. Serve alla fase 5 per provare la pipeline
    offline; non descrive un modello commerciale.
    """

    SOGLIA_LUNGHEZZA = 130

    def completa(self, sistema: str, utente: str) -> str:
        punteggio = 0.0
        if "<URL>" in utente or "<TEL>" in utente:
            punteggio += 3.0
        if len(utente) > self.SOGLIA_LUNGHEZZA:
            punteggio += 1.0
        if any(simbolo in utente for simbolo in ("£", "$", "€", "#")):
            punteggio += 1.0
        spam = punteggio >= 3.0
        risposta = {
            "etichetta": "spam" if spam else "lecito",
            "confidenza": round(min(0.95, 0.6 + 0.1 * punteggio), 2) if spam else 0.7,
            "motivazione": (
                "recapito mascherato o simbolo di denaro presente nel messaggio"
                if spam
                else "nessun recapito mascherato né simbolo di denaro"
            ),
        }
        return json.dumps(risposta, ensure_ascii=False)


def carica_csv(percorso: Path) -> list[dict]:
    """Legge un estratto UTF-8 come lista di dizionari. La funzione è fornita."""
    with percorso.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))

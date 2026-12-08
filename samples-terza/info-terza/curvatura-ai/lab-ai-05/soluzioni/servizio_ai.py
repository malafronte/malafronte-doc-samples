"""LAB-AI-05 — Soluzione di riferimento del servizio con modello pre-addestrato.

Una possibile realizzazione completa dello starter `src/servizio_ai.py`, da
consultare dopo il tentativo autonomo: usa soltanto i prerequisiti del
laboratorio e conserva i contratti dichiarati nei docstring dello starter.
Si verifica senza toccare lo starter con `uv run pytest -q -o pythonpath=soluzioni`.
"""

import csv
import json
import os
import re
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
    """Le tre impostazioni del servizio, lette dal file `.env`."""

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
    """Contratto del collaboratore che genera testo."""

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
    """Estrae e decodifica il primo oggetto JSON da una risposta testuale."""
    testo_pulito = testo.strip()
    corrispondenza = re.search(
        r"```(?:json)?\s*(.*?)\s*```", testo_pulito, flags=re.DOTALL
    )
    if corrispondenza is not None:
        testo_pulito = corrispondenza.group(1).strip()
    try:
        return json.loads(testo_pulito)
    except json.JSONDecodeError as errore:
        raise RispostaModelloNonValida(
            f"la risposta non contiene JSON valido: {errore.msg} "
            f"(riga {errore.lineno}, colonna {errore.colno})"
        ) from errore


def valida_classificazione(
    dato: object, etichette: tuple[str, ...] = ("positivo", "negativo")
) -> dict:
    """Verifica chiavi, tipi e valori del record; riunisce tutte le violazioni."""
    problemi = []
    if not isinstance(dato, dict):
        raise RispostaModelloNonValida(
            f"la risposta decodificata è {type(dato).__name__}, non un oggetto JSON"
        )
    chiavi_attese = ("etichetta", "confidenza", "motivazione")
    for chiave in chiavi_attese:
        if chiave not in dato:
            problemi.append(f"manca la chiave obbligatoria {chiave!r}")
    for chiave in dato:
        if chiave not in chiavi_attese:
            problemi.append(f"chiave non ammessa: {chiave!r}")

    etichetta = dato.get("etichetta")
    if "etichetta" in dato and etichetta not in etichette:
        ammesse = ", ".join(repr(e) for e in etichette)
        problemi.append(f"etichetta non ammessa: {etichetta!r} (ammesse {ammesse})")

    confidenza = dato.get("confidenza")
    if "confidenza" in dato:
        if isinstance(confidenza, bool) or not isinstance(confidenza, (int, float)):
            problemi.append(
                f"confidenza non numerica: {confidenza!r} (atteso un numero)"
            )
        elif not 0.0 <= confidenza <= 1.0:
            problemi.append(
                f"confidenza fuori intervallo: {confidenza!r} (ammesso [0.0, 1.0])"
            )

    motivazione = dato.get("motivazione")
    if "motivazione" in dato:
        if not isinstance(motivazione, str):
            problemi.append(
                f"motivazione non testuale: {motivazione!r} (attesa una stringa)"
            )
        elif not motivazione.strip():
            problemi.append("motivazione vuota")

    if problemi:
        raise RispostaModelloNonValida("; ".join(problemi))

    return {
        "etichetta": etichetta,
        "confidenza": float(confidenza),
        "motivazione": motivazione.strip(),
    }


# ------------------------------------------------------------ adattatore HTTP


class ClientOpenAICompatibile:
    """Adattatore HTTP verso un endpoint `/chat/completions` OpenAI-compatibile."""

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
        """Corpo JSON della richiesta: modello, ruoli e parametri di generazione."""
        return {
            "model": self.configurazione.modello,
            "messages": [
                {"role": "system", "content": sistema},
                {"role": "user", "content": utente},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

    @staticmethod
    def estrai_contenuto(risposta: object) -> str:
        """Legge `choices[0].message.content` verificando la struttura."""
        if not isinstance(risposta, dict):
            raise RispostaModelloNonValida(
                "la risposta HTTP decodificata non è un oggetto JSON"
            )
        scelte = risposta.get("choices")
        if not isinstance(scelte, list) or not scelte:
            raise RispostaModelloNonValida(
                "la risposta non contiene una lista 'choices' con almeno un elemento"
            )
        messaggio = scelte[0].get("message") if isinstance(scelte[0], dict) else None
        if not isinstance(messaggio, dict):
            raise RispostaModelloNonValida(
                "il primo elemento di 'choices' non contiene un oggetto 'message'"
            )
        contenuto = messaggio.get("content")
        if not isinstance(contenuto, str):
            raise RispostaModelloNonValida(
                "il campo 'content' del messaggio non è una stringa"
            )
        return contenuto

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
    """Test double che restituisce risposte predefinite in ordine."""

    def __init__(self, risposte: list[str]) -> None:
        if not risposte:
            raise ValueError("lo stub richiede almeno una risposta predefinita")
        self.risposte = list(risposte)
        self._prossima = 0

    def completa(self, sistema: str, utente: str) -> str:
        indice = min(self._prossima, len(self.risposte) - 1)
        self._prossima += 1
        return self.risposte[indice]


class SpyModello:
    """Test double che registra ogni chiamata e delega a un altro modello."""

    def __init__(self, modello: ModelloLinguistico) -> None:
        self.modello = modello
        self.chiamate: list[dict] = []

    @property
    def conteggio(self) -> int:
        return len(self.chiamate)

    def completa(self, sistema: str, utente: str) -> str:
        try:
            esito = self.modello.completa(sistema, utente)
        except ErroreModello as errore:
            self.chiamate.append(
                {
                    "sistema": sistema,
                    "utente": utente,
                    "esito": type(errore).__name__,
                }
            )
            raise
        self.chiamate.append({"sistema": sistema, "utente": utente, "esito": "ok"})
        return esito


# ------------------------------------------------------------ politica di ripetizione


def riprova(
    modello: ModelloLinguistico,
    sistema: str,
    utente: str,
    max_tentativi: int = 2,
) -> str:
    """Ripete la chiamata solo sugli errori transitori, al massimo `max_tentativi`."""
    for tentativo in range(1, max_tentativi + 1):
        try:
            return modello.completa(sistema, utente)
        except ServizioModelloNonDisponibile:
            if tentativo == max_tentativi:
                raise
    raise AssertionError("irraggiungibile")  # protezione per contratti alterati


# ------------------------------------------------------------ servizio applicativo


class ClassificatoreSentiment:
    """Servizio applicativo che classifica il sentiment tramite il modello."""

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
    """Elabora un lotto di testi raccogliendo esiti per singolo elemento."""
    esiti = []
    for testo in testi:
        try:
            dato = valida_classificazione(estrai_json(modello.completa(sistema, testo)))
        except ErroreModello as errore:
            esiti.append(
                {
                    "testo": testo,
                    "esito": "fallimento",
                    "tipo": type(errore).__name__,
                    "messaggio": str(errore),
                }
            )
        else:
            esiti.append({"testo": testo, "esito": "successo", "dato": dato})
    successi = sum(1 for e in esiti if e["esito"] == "successo")
    return {
        "successi": successi,
        "fallimenti": len(esiti) - successi,
        "esiti": esiti,
    }


# ------------------------------------------------------------ filtro lessicale esplicito


class FiltroLessicaleSpam:
    """Filtro deterministico a punteggio per SMS Spam, riferimento del confronto."""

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
        parole = re.findall(r"[a-z]+", testo.lower())
        return float(sum(self.PESI[p] for p in parole if p in self.PESI))

    def filtro(self, testo: str) -> bool:
        """`True` se il messaggio è dichiarato spam."""
        return self.punteggio(testo) >= self.soglia


# ------------------------------------------------------------ matrice di confusione


def matrice_confusione(
    y_veri: list, y_predetti: list, positivo: object
) -> dict[str, int]:
    """Matrice di confusione binaria con la classe positiva dichiarata."""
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
    """Verifica le risposte del modello su un insieme di controllo con esito noto."""
    if len(frasi) != len(etichette_attese):
        raise ValueError("frasi e etichette attese devono avere la stessa lunghezza")
    dettagli = []
    conteggi = {
        "schema_invalido": 0,
        "etichetta_errata": 0,
        "motivazione_non_supportata": 0,
        "coerente": 0,
    }
    for frase, attesa in zip(frasi, etichette_attese):
        try:
            dato = valida_classificazione(
                estrai_json(modello.completa(SISTEMA_SENTIMENT, frase))
            )
        except RispostaModelloNonValida as errore:
            conteggi["schema_invalido"] += 1
            dettagli.append(
                {
                    "frase": frase,
                    "categoria": "schema_invalido",
                    "dettaglio": str(errore),
                }
            )
            continue
        if dato["etichetta"] != attesa:
            conteggi["etichetta_errata"] += 1
            dettagli.append(
                {
                    "frase": frase,
                    "categoria": "etichetta_errata",
                    "dettaglio": f"attesa {attesa!r}, ricevuta {dato['etichetta']!r}",
                }
            )
            continue
        testo_minuscolo = frase.lower()
        parole_motivazione = {
            p for p in re.findall(r"[a-z]{4,}", dato["motivazione"].lower())
        }
        non_supportate = sorted(
            p for p in parole_motivazione if p not in testo_minuscolo
        )
        if non_supportate:
            conteggi["motivazione_non_supportata"] += 1
            dettagli.append(
                {
                    "frase": frase,
                    "categoria": "motivazione_non_supportata",
                    "dettaglio": "parole assenti dal testo: "
                    + ", ".join(non_supportate),
                }
            )
        else:
            conteggi["coerente"] += 1
            dettagli.append({"frase": frase, "categoria": "coerente", "dettaglio": ""})
    return {"conteggi": conteggi, "dettagli": dettagli}


# ------------------------------------------------------------ doppio di prova spam e caricamento


class FakeModelloSpam:
    """Doppio di prova per il filtro antispam, fornito dal laboratorio."""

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
    """Legge un estratto UTF-8 come lista di dizionari."""
    with percorso.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))

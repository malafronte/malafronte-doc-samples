"""AI-05 — Modelli pre-addestrati via API, prompting strutturato e verifica.

Il modulo raccoglie i componenti del capitolo: le eccezioni di dominio, la
configurazione letta dal file `.env`, il protocollo `ModelloLinguistico`,
l'adattatore HTTP OpenAI-compatibile, il validatore delle risposte JSON, i
test double (`StubModello`, `FakeModello`, `SpyModello`), la politica di
`riprova`, la pipeline tollerante ai guasti, il filtro lessicale esplicito
di riferimento su SMS Spam e la griglia di verifica delle risposte su un
insieme di controllo con risposta nota.

Gli estratti si trovano nella cartella `dataset/` della Curvatura AI:
`sentiment_estratto.csv` (180 frasi), `sentiment_controllo.csv` (60 frasi di
controllo disgiunte) e `sms_spam_estratto.csv` (400 messaggi, 52 spam).
"""

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Protocol

from dotenv import load_dotenv

# ---------------------------------------------------------------- eccezioni


class ErroreModello(Exception):
    """Base delle eccezioni di dominio dell'integrazione con il modello."""


class ServizioModelloNonDisponibile(ErroreModello):
    """Errore transitorio: rete assente, timeout, 429 o 5xx dell'adattatore."""


class CredenzialiModelloNonValide(ErroreModello):
    """Errore permanente di autenticazione: 401 o 403 dell'adattatore."""


class RispostaModelloNonValida(ErroreModello):
    """La risposta ricevuta non è JSON valido o viola lo schema del dominio."""


# ------------------------------------------------------------- configurazione


@dataclass(frozen=True)
class ConfigurazioneAI:
    """Le tre impostazioni del servizio: indirizzo, modello e chiave.

    `from_env` legge `AI_BASE_URL`, `AI_MODEL` e `AI_API_KEY` dal file `.env`
    della radice del progetto; i segnaposto di `.env.example` e i campi vuoti
    vengono segnalati con un `RuntimeError` che nomina soltanto i campi da
    correggere, senza mai mostrare il valore della chiave.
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


# ------------------------------------------------------------------ protocollo


class ModelloLinguistico(Protocol):
    """Contratto del collaboratore che genera testo.

    `sistema` contiene le istruzioni di sistema che fissano il compito e il
    formato; `utente` contiene il dato da elaborare. Il servizio applicativo
    dipende soltanto da questo contratto: l'adattatore HTTP e i test double
    sono intercambiabili perché espongono la medesima operazione.
    """

    def completa(self, sistema: str, utente: str) -> str: ...


# ------------------------------------------------------------------ prompting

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


# ------------------------------------------------------- validazione dell'output


def estrai_json(testo: str) -> object:
    """Estrae e decodifica il primo oggetto JSON da una risposta testuale.

    Se il testo racchiude il JSON in un delimitatore di blocco di codice
    Markdown (` ```json ... ``` `) viene preso soltanto il contenuto del
    delimitatore; altrimenti il testo viene usato intero dopo la rimozione
    degli spazi ai bordi. Un testo privo di JSON valido solleva
    `RispostaModelloNonValida`.
    """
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
    """Verifica che il dato decodificato rispetti lo schema del dominio.

    Il dato deve essere un dizionario con esattamente le tre chiavi
    `etichetta` (un valore fra quelli ammessi dal parametro `etichette`,
    per difetto `positivo` o `negativo`), `confidenza` (numero `int` o
    `float`, esclusi i booleani, nell'intervallo `[0.0, 1.0]`) e
    `motivazione` (stringa non vuota dopo la rimozione degli spazi ai
    bordi). Il controllo valuta la struttura, senza confrontare la motivazione
    con il testo originale. Ogni violazione viene raccolta in un'unica eccezione
    `RispostaModelloNonValida` che elenca i problemi trovati. In caso di
    successo restituisce il dizionario normalizzato con `confidenza` di
    tipo `float` e `motivazione` senza spazi ai bordi.
    """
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


# ------------------------------------------------------------- adattatore HTTP


class ClientOpenAICompatibile:
    """Adattatore HTTP verso un endpoint `/chat/completions` OpenAI-compatibile.

    Le due operazioni pure `costruisci_corpo` ed `estrai_contenuto` sono
    verificabili offline; `completa` esegue la richiesta di rete con un
    timeout finito e traduce i guasti trasportati in eccezioni di dominio:
    `401` e `403` diventano `CredenzialiModelloNonValide`, `429` e gli errori
    `5xx` e di rete diventano `ServizioModelloNonDisponibile`. Un corpo HTTP
    che non è JSON UTF-8 valido solleva `RispostaModelloNonValida`. I messaggi
    delle eccezioni di dominio non riportano la chiave.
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
        """Corpo JSON della richiesta: modello, ruoli e parametri di generazione.

        L'istruzione di sistema va nel messaggio con ruolo `system`, il dato
        da classificare nel messaggio con ruolo `user`; la `temperature`
        bassa riduce la variabilità, senza garantire risposte identiche.
        """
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
        """Legge `choices[0].message.content` verificando la struttura.

        Una risposta con struttura inattesa (privata di `choices`, con una
        lista vuota o con un messaggio senza testo) solleva
        `RispostaModelloNonValida`.
        """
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


# ---------------------------------------------------------------- test double


class StubModello:
    """Test double che restituisce risposte predefinite in ordine.

    `completa` restituisce le risposte della lista nell'ordine: alla `n`-esima
    chiamata la `n`-esima risposta; esaurita la lista restituisce sempre
    l'ultima. Una lista vuota solleva `ValueError` alla costruzione.
    """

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
    """Test double che registra ogni chiamata e delega a un altro modello.

    Ogni invocazione appende a `chiamate` un dizionario con `sistema`,
    `utente` ed `esito` (`ok` oppure il nome della classe dell'eccezione
    sollevata), quindi delega all'oggetto ricevuto.
    """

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


PAROLE_POSITIVE = frozenset(
    [
        "love",
        "loved",
        "great",
        "amazing",
        "awesome",
        "delicious",
        "friendly",
        "nice",
        "best",
        "excellent",
        "perfect",
        "happy",
        "enjoy",
        "good",
        "wonderful",
        "recommend",
        "superb",
    ]
)
PAROLE_NEGATIVE = frozenset(
    [
        "hate",
        "hated",
        "terrible",
        "awful",
        "horrible",
        "rude",
        "cold",
        "bland",
        "worst",
        "bad",
        "disappointed",
        "poor",
        "never",
        "slow",
        "dirty",
        "expensive",
    ]
)


class FakeModello:
    """Test double con una regola semplificata dichiarata.

    Il fake conta le parole del testo che compaiono nei due lessici
    `PAROLE_POSITIVE` e `PAROLE_NEGATIVE`: la maggioranza decide
    l'etichetta (a parità vince `negativo`), la confidenza cresce con il
    divario fra i conteggi e la motivazione è l'elenco delle parole
    effettivamente riscontrate; senza riscontri la motivazione è la prima
    parola del testo e l'etichetta è `negativo` per difetto. In entrambi i
    casi la motivazione cita soltanto parole presenti nel testo. La regola è
    volutamente rozza: serve a provare la pipeline offline, non a descrivere
    un modello reale.
    """

    def completa(self, sistema: str, utente: str) -> str:
        parole = re.findall(r"[a-z']+", utente.lower())
        positive = [p for p in parole if p in PAROLE_POSITIVE]
        negative = [p for p in parole if p in PAROLE_NEGATIVE]
        if len(positive) > len(negative):
            etichetta = "positivo"
        else:
            etichetta = "negativo"
        divario = abs(len(positive) - len(negative))
        confidenza = round(min(0.95, 0.55 + 0.10 * divario), 2)
        riscontrate = positive if etichetta == "positivo" else negative
        if riscontrate:
            motivazione = ", ".join(sorted(set(riscontrate)))
        else:
            motivazione = parole[0] if parole else utente
        return json.dumps(
            {
                "etichetta": etichetta,
                "confidenza": confidenza,
                "motivazione": motivazione,
            },
            ensure_ascii=False,
        )


# --------------------------------------------------- politica di ripetizione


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
    for tentativo in range(1, max_tentativi + 1):
        try:
            return modello.completa(sistema, utente)
        except ServizioModelloNonDisponibile:
            if tentativo == max_tentativi:
                raise
    raise AssertionError("irraggiungibile")  # protezione per contratti alterati


# --------------------------------------------------------- servizio applicativo


class ClassificatoreSentiment:
    """Servizio applicativo che classifica il sentiment tramite il modello.

    Il classificatore riceve un collaboratore conforme al protocollo
    `ModelloLinguistico`: nelle prove offline uno stub o un fake, nella prova
    di integrazione l'adattatore HTTP. `classifica` invia istruzione di
    sistema e testo, estrae il JSON, valida lo schema e restituisce il
    dizionario normalizzato; ogni guasto arriva al chiamante come eccezione
    di dominio.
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
    registra il tipo dell'eccezione e l'elaborazione prosegue con il
    successivo. Restituisce il dizionario con i conteggi `successi` e
    `fallimenti` e la lista `esiti`.
    """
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


# ------------------------------------------------- filtro lessicale esplicito


class FiltroLessicaleSpam:
    """Filtro deterministico a punteggio per SMS Spam, riferimento del confronto.

    Ogni parola della lista `PESI` contribuisce il proprio peso al punteggio
    del messaggio; il messaggio è dichiarato spam quando il punteggio raggiunge
    la `soglia`. Il filtro non usa rete, non costa nulla ed è completamente
    ispezionabile: è la baseline contro cui la sezione F misura il modello.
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
        parole = re.findall(r"[a-z]+", testo.lower())
        return float(sum(self.PESI[p] for p in parole if p in self.PESI))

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
    sollevare `ValueError`.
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


# ------------------------------------------------- griglia di controllo allucinazioni


def griglia_controllo(
    modello: ModelloLinguistico,
    frasi: list[str],
    etichette_attese: list[str],
) -> dict:
    """Verifica le risposte del modello su un insieme di controllo con esito noto.

    Per ogni frase la griglia classifica l'esito nella prima categoria che
    scatta, nell'ordine: `schema_invalido` (la risposta non è JSON valido o
    viola lo schema), `etichetta_errata` (lo schema è valido ma l'etichetta
    differisce da quella attesa), `motivazione_non_supportata` (l'etichetta è
    corretta ma la motivazione contiene parole di almeno quattro lettere
    assenti dal testo) e `coerente`. Il controllo della motivazione è un
    euristica dichiarata: segnala i sospetti da leggere a mano, non prova da
    sola l'allucinazione. Restituisce i conteggi per categoria e la lista dei
    dettagli.
    """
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

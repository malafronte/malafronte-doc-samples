"""Casi pubblici del LAB-AI-05 (LABAI05-01 … LABAI05-12).

Tutti i casi sono offline: nessuna chiamata di rete, nessuna chiave reale.
Con lo starter incompleto ogni test si ferma su `NotImplementedError`;
a completamento avvenuto la suite passa per intero.
"""

import json
import re
from io import BytesIO

import pytest

from servizio_ai import (
    ETICHETTA_SENTIMENT,
    PERCORSO_CONTROLLO,
    PERCORSO_SMS,
    SISTEMA_SENTIMENT,
    ClassificatoreSentiment,
    ClientOpenAICompatibile,
    ConfigurazioneAI,
    CredenzialiModelloNonValide,
    FiltroLessicaleSpam,
    RispostaModelloNonValida,
    ServizioModelloNonDisponibile,
    SpyModello,
    StubModello,
    carica_csv,
    classifica_lotto,
    estrai_json,
    griglia_controllo,
    matrice_confusione,
    riprova,
    valida_classificazione,
)

RISPOSTA_VALIDA = (
    '{"etichetta": "positivo", "confidenza": 0.9, '
    '"motivazione": "parola riscontrata: great"}'
)
RISPOSTA_RECINTATA = (
    "Ecco la classificazione:\n```json\n"
    '{"etichetta": "negativo", "confidenza": 0.8, '
    '"motivazione": "parola riscontrata: worst"}\n```\n'
)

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


class FakeSentimentoConDifetti:
    """Fake con lessici del capitolo e tre difetti iniettati su indici dichiarati.

    Gli indici 14, 22 e 27 dell'insieme di controllo ricevono rispettivamente
    un'etichetta invertita, una motivazione con parole assenti dal testo e un
    JSON troncato, per mostrare ciascuna categoria della griglia.
    """

    DIFETTO_ETICHETTA = 14
    DIFETTO_MOTIVAZIONE = 22
    DIFETTO_SCHEMA = 27
    MOTIVAZIONE_INVENTATA = (
        "the reviewer expresses pure delight and outstanding craftsmanship"
    )

    def __init__(self, frasi: list[str]) -> None:
        self._indici = {
            frasi[self.DIFETTO_ETICHETTA]: self.DIFETTO_ETICHETTA,
            frasi[self.DIFETTO_MOTIVAZIONE]: self.DIFETTO_MOTIVAZIONE,
            frasi[self.DIFETTO_SCHEMA]: self.DIFETTO_SCHEMA,
        }

    def completa(self, sistema: str, utente: str) -> str:
        if utente in self._indici:
            indice = self._indici[utente]
            if indice == self.DIFETTO_SCHEMA:
                risposta = self._risposta_base(utente)
                return risposta[: len(risposta) - 18]  # JSON troncato
            risposta = json.loads(self._risposta_base(utente))
            if indice == self.DIFETTO_ETICHETTA:
                risposta["etichetta"] = (
                    "negativo" if risposta["etichetta"] == "positivo" else "positivo"
                )
            if indice == self.DIFETTO_MOTIVAZIONE:
                risposta["motivazione"] = self.MOTIVAZIONE_INVENTATA
            return json.dumps(risposta, ensure_ascii=False)
        return self._risposta_base(utente)

    def _risposta_base(self, utente: str) -> str:
        parole = re.findall(r"[a-z']+", utente.lower())
        positive = [p for p in parole if p in PAROLE_POSITIVE]
        negative = [p for p in parole if p in PAROLE_NEGATIVE]
        etichetta = "positivo" if len(positive) > len(negative) else "negativo"
        divario = abs(len(positive) - len(negative))
        confidenza = round(min(0.95, 0.55 + 0.10 * divario), 2)
        riscontrate = positive if etichetta == "positivo" else negative
        motivazione = ", ".join(sorted(set(riscontrate))) if riscontrate else parole[0]
        return json.dumps(
            {
                "etichetta": etichetta,
                "confidenza": confidenza,
                "motivazione": motivazione,
            },
            ensure_ascii=False,
        )


class StubTransitorio:
    """Stub che solleva un errore transitorio alla prima chiamata."""

    def __init__(self) -> None:
        self.chiamate = 0

    def completa(self, sistema: str, utente: str) -> str:
        self.chiamate += 1
        if self.chiamate == 1:
            raise ServizioModelloNonDisponibile("HTTP 429 simulato")
        return RISPOSTA_VALIDA


class StubTransitorioInsistente:
    """Stub che solleva sempre l'errore transitorio."""

    def completa(self, sistema: str, utente: str) -> str:
        raise ServizioModelloNonDisponibile("rete assente")


class StubPermesso:
    """Stub che solleva sempre l'errore permanente di credenziali."""

    def completa(self, sistema: str, utente: str) -> str:
        raise CredenzialiModelloNonValide("401 simulato")


class StubTestoLibero:
    """Stub che risponde sempre con testo privo di JSON."""

    def completa(self, sistema: str, utente: str) -> str:
        return "Mi dispiace, non posso rispondere in JSON."


def scrivi_env(tmp_path, contenuto: str):
    percorso = tmp_path / ".env"
    percorso.write_text(contenuto, encoding="utf-8")
    return percorso


def pulisci_ambiente(monkeypatch):
    for nome in ("AI_BASE_URL", "AI_MODEL", "AI_API_KEY"):
        monkeypatch.delenv(nome, raising=False)


def test_labai05_01_configurazione_sicura(tmp_path, monkeypatch):
    pulisci_ambiente(monkeypatch)
    percorso = scrivi_env(
        tmp_path,
        "AI_BASE_URL=https://servizio.example.org/v1\n"
        "AI_MODEL=modello-prova\n"
        "AI_API_KEY=valore-fittizio-di-prova\n",
    )
    configurazione = ConfigurazioneAI.from_env(percorso)
    assert configurazione.base_url == "https://servizio.example.org/v1"
    assert configurazione.modello == "modello-prova"
    assert "valore-fittizio-di-prova" not in configurazione.rappresenta()

    pulisci_ambiente(monkeypatch)
    segnaposto = scrivi_env(
        tmp_path,
        "AI_BASE_URL=https://api.example.org/v1\n"
        "AI_MODEL=nome-modello\n"
        "AI_API_KEY=INSERIRE_CHIAVE_PERSONALE\n",
    )
    with pytest.raises(RuntimeError) as errore:
        ConfigurazioneAI.from_env(segnaposto)
    messaggio = str(errore.value)
    for campo in ("AI_BASE_URL", "AI_MODEL", "AI_API_KEY"):
        assert campo in messaggio
    assert "valore-fittizio" not in messaggio


def test_labai05_02_estrazione_json():
    dato = estrai_json(RISPOSTA_VALIDA)
    assert dato["etichetta"] == "positivo"
    dato_recintato = estrai_json(RISPOSTA_RECINTATA)
    assert dato_recintato["etichetta"] == "negativo"
    with pytest.raises(RispostaModelloNonValida):
        estrai_json("Mi dispiace, non posso rispondere in JSON.")
    with pytest.raises(RispostaModelloNonValida):
        estrai_json('{"etichetta": "positivo", "confidenza":')


def test_labai05_03_validazione_schema():
    dato = valida_classificazione(
        {"etichetta": "positivo", "confidenza": 1, "motivazione": "  ottimo  "}
    )
    assert dato["confidenza"] == 1.0
    assert dato["motivazione"] == "ottimo"
    for dato_rotto in (
        {"etichetta": "positivo", "confidenza": 0.8},
        {"etichetta": "positivo", "confidenza": 1.4, "motivazione": "x"},
        {"etichetta": "positivo", "confidenza": True, "motivazione": "x"},
        {"etichetta": "medio", "confidenza": 0.5, "motivazione": "x"},
        {"etichetta": "positivo", "confidenza": 0.5, "motivazione": "   "},
        ["positivo", 0.5],
    ):
        with pytest.raises(RispostaModelloNonValida):
            valida_classificazione(dato_rotto)
    with pytest.raises(RispostaModelloNonValida, match="chiave non ammessa: 'extra'"):
        valida_classificazione(
            {"etichetta": "positivo", "confidenza": 0.8, "motivazione": "x", "extra": 1}
        )
    with pytest.raises(RispostaModelloNonValida) as errore:
        valida_classificazione({"etichetta": "positivo", "confidenza": 1.4, "extra": 1})
    messaggio = str(errore.value)
    assert "manca la chiave obbligatoria 'motivazione'" in messaggio
    assert "chiave non ammessa: 'extra'" in messaggio
    assert "confidenza fuori intervallo" in messaggio
    spam = valida_classificazione(
        {"etichetta": "spam", "confidenza": 0.9, "motivazione": "recapito presente"},
        etichette=("spam", "lecito"),
    )
    assert spam["etichetta"] == "spam"


def test_labai05_04_classificatore_con_stub():
    classificatore = ClassificatoreSentiment(StubModello([RISPOSTA_RECINTATA]))
    dato = classificatore.classifica("Works great.")
    assert dato == {
        "etichetta": "negativo",
        "confidenza": 0.8,
        "motivazione": "parola riscontrata: worst",
    }


def test_labai05_05_stub_in_ordine_e_ultima_ripetuta():
    stub = StubModello(["prima", "seconda"])
    assert stub.completa(SISTEMA_SENTIMENT, "a") == "prima"
    assert stub.completa(SISTEMA_SENTIMENT, "b") == "seconda"
    assert stub.completa(SISTEMA_SENTIMENT, "c") == "seconda"
    with pytest.raises(ValueError):
        StubModello([])


def test_labai05_06_propagazione_errori_di_dominio():
    classificatore = ClassificatoreSentiment(StubTestoLibero())
    with pytest.raises(RispostaModelloNonValida):
        classificatore.classifica("Works great.")

    class StubGuasto:
        def completa(self, sistema: str, utente: str) -> str:
            raise ServizioModelloNonDisponibile("429 simulato")

    with pytest.raises(ServizioModelloNonDisponibile):
        ClassificatoreSentiment(StubGuasto()).classifica("Works great.")


def test_labai05_07_adattatore_e_risposte_simulate(tmp_path, monkeypatch):
    pulisci_ambiente(monkeypatch)
    percorso = scrivi_env(
        tmp_path,
        "AI_BASE_URL=https://servizio.example.org/v1\n"
        "AI_MODEL=modello-prova\n"
        "AI_API_KEY=valore-fittizio\n",
    )
    pulisci_ambiente(monkeypatch)
    client = ClientOpenAICompatibile(ConfigurazioneAI.from_env(percorso))
    corpo = client.costruisci_corpo(SISTEMA_SENTIMENT, "Works great.")
    assert corpo["model"] == "modello-prova"
    assert [m["role"] for m in corpo["messages"]] == ["system", "user"]
    assert corpo["messages"][0]["content"] == SISTEMA_SENTIMENT
    assert corpo["messages"][1]["content"] == "Works great."
    assert corpo["temperature"] == 0.0
    assert isinstance(corpo["max_tokens"], int)
    contenuto = client.estrai_contenuto(
        {"choices": [{"message": {"role": "assistant", "content": RISPOSTA_VALIDA}}]}
    )
    assert contenuto == RISPOSTA_VALIDA
    for risposta_rotta in (
        {},
        {"choices": []},
        {"choices": [{"message": {}}]},
        {"choices": [{"message": {"content": 42}}]},
    ):
        with pytest.raises(RispostaModelloNonValida):
            client.estrai_contenuto(risposta_rotta)
    for corpo in (b"<html>Pagina di accesso</html>", b"\xff"):
        monkeypatch.setattr(
            "urllib.request.urlopen",
            lambda *args, corpo=corpo, **kwargs: BytesIO(corpo),
        )
        with pytest.raises(RispostaModelloNonValida, match="JSON UTF-8 valido"):
            client.completa(SISTEMA_SENTIMENT, "Works great.")


def test_labai05_08_spy_registra_e_delega():
    spy = SpyModello(StubModello([RISPOSTA_VALIDA]))
    esito = spy.completa(SISTEMA_SENTIMENT, "Works great.")
    assert esito == RISPOSTA_VALIDA
    assert spy.conteggio == 1
    assert spy.chiamate[0]["esito"] == "ok"

    class StubGuasto:
        def completa(self, sistema: str, utente: str) -> str:
            raise ServizioModelloNonDisponibile("429 simulato")

    spy_guasto = SpyModello(StubGuasto())
    with pytest.raises(ServizioModelloNonDisponibile):
        spy_guasto.completa(SISTEMA_SENTIMENT, "a")
    assert spy_guasto.conteggio == 1
    assert spy_guasto.chiamate[0]["esito"] == "ServizioModelloNonDisponibile"


def test_labai05_09_riprova_solo_sui_transitori():
    stub = StubTransitorio()
    spy = SpyModello(stub)
    risposta = riprova(spy, SISTEMA_SENTIMENT, "Works great.", max_tentativi=2)
    assert risposta == RISPOSTA_VALIDA
    assert spy.conteggio == 2

    spy_permesso = SpyModello(StubPermesso())
    with pytest.raises(CredenzialiModelloNonValide):
        riprova(spy_permesso, SISTEMA_SENTIMENT, "Works great.", max_tentativi=3)
    assert spy_permesso.conteggio == 1

    spy_insistente = SpyModello(StubTransitorioInsistente())
    with pytest.raises(ServizioModelloNonDisponibile):
        riprova(spy_insistente, SISTEMA_SENTIMENT, "Works great.", max_tentativi=2)
    assert spy_insistente.conteggio == 2


def test_labai05_10_lotto_tollerante_ai_guasti():
    esiti = classifica_lotto(
        StubModello([RISPOSTA_VALIDA, "senza json", RISPOSTA_VALIDA]),
        ["a", "b", "c"],
    )
    assert esiti["successi"] == 2
    assert esiti["fallimenti"] == 1
    assert esiti["esiti"][1]["tipo"] == "RispostaModelloNonValida"
    esiti_liberi = classifica_lotto(StubTestoLibero(), ["a", "b"])
    assert esiti_liberi["fallimenti"] == 2
    assert esiti_liberi["successi"] == 0


def test_labai05_11_filtro_lessicale_sintetico_ed_estratto():
    filtro = FiltroLessicaleSpam()
    # won (3) + free (2) + prize (3) + claim (2) = 10.
    assert filtro.punteggio("You have WON a free prize, claim now") == 10.0
    assert filtro.filtro("You have WON a free prize, claim now") is True
    assert filtro.filtro("See you at the restaurant at eight") is False

    righe = carica_csv(PERCORSO_SMS)
    veri = ["spam" if riga["classe"] == "spam" else "lecito" for riga in righe]
    predetti = ["spam" if filtro.filtro(r["testo"]) else "lecito" for r in righe]
    matrice = matrice_confusione(veri, predetti, "spam")
    assert matrice == {"VP": 29, "VN": 346, "FP": 2, "FN": 23}


def test_labai05_12_griglia_di_controllo_con_difetti():
    righe = carica_csv(PERCORSO_CONTROLLO)
    frasi = [riga["testo"] for riga in righe]
    attese = [ETICHETTA_SENTIMENT[int(riga["sentiment"])] for riga in righe]
    griglia = griglia_controllo(FakeSentimentoConDifetti(frasi), frasi, attese)
    assert griglia["conteggi"] == {
        "schema_invalido": 1,
        "etichetta_errata": 19,
        "motivazione_non_supportata": 1,
        "coerente": 39,
    }
    categorie = {d["categoria"] for d in griglia["dettagli"]}
    assert categorie == {
        "schema_invalido",
        "etichetta_errata",
        "motivazione_non_supportata",
        "coerente",
    }
    inventata = next(
        d for d in griglia["dettagli"] if d["categoria"] == "motivazione_non_supportata"
    )
    assert "craftsmanship" in inventata["dettaglio"]
    with pytest.raises(ValueError):
        griglia_controllo(FakeSentimentoConDifetti(frasi), frasi, attese[:-1])

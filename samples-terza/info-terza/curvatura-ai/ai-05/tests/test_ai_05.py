"""Suite di verifica dei contratti del modulo `servizio_ai05`.

I test sono interamente offline: nessuna chiamata di rete, nessuna chiave,
nessun costo. L'adattatore HTTP è verificato nelle sue parti pure e con
corpi HTTP simulati che non si possono decodificare.
"""

import json
from io import BytesIO

import pytest

from servizio_ai05 import (
    SISTEMA_SENTIMENT,
    ClassificatoreSentiment,
    ClientOpenAICompatibile,
    ConfigurazioneAI,
    CredenzialiModelloNonValide,
    FakeModello,
    FiltroLessicaleSpam,
    RispostaModelloNonValida,
    ServizioModelloNonDisponibile,
    SpyModello,
    StubModello,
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


def test_estrai_json_plain_recintato_e_invalido():
    dato = estrai_json(RISPOSTA_VALIDA)
    assert dato["etichetta"] == "positivo"
    dato_recintato = estrai_json(RISPOSTA_RECINTATA)
    assert dato_recintato["etichetta"] == "negativo"
    with pytest.raises(RispostaModelloNonValida):
        estrai_json("Mi dispiace, non posso rispondere in JSON.")
    with pytest.raises(RispostaModelloNonValida):
        estrai_json('{"etichetta": "positivo", "confidenza":')


def test_valida_accetta_e_normalizza():
    dato = valida_classificazione(
        {"etichetta": "positivo", "confidenza": 1, "motivazione": "  ottimo  "}
    )
    assert dato["confidenza"] == 1.0
    assert dato["motivazione"] == "ottimo"


def test_valida_rifiuta_casi_limite():
    with pytest.raises(RispostaModelloNonValida):
        valida_classificazione({"etichetta": "positivo", "confidenza": 0.8})
    with pytest.raises(RispostaModelloNonValida):
        valida_classificazione(
            {"etichetta": "positivo", "confidenza": 1.4, "motivazione": "x"}
        )
    with pytest.raises(RispostaModelloNonValida):
        valida_classificazione(
            {"etichetta": "positivo", "confidenza": True, "motivazione": "x"}
        )
    with pytest.raises(RispostaModelloNonValida):
        valida_classificazione(
            {"etichetta": "medio", "confidenza": 0.5, "motivazione": "x"}
        )
    with pytest.raises(RispostaModelloNonValida):
        valida_classificazione(
            {"etichetta": "positivo", "confidenza": 0.5, "motivazione": "   "}
        )
    with pytest.raises(RispostaModelloNonValida):
        valida_classificazione(["positivo", 0.5])
    with pytest.raises(RispostaModelloNonValida, match="chiave non ammessa: 'extra'"):
        valida_classificazione(
            {"etichetta": "positivo", "confidenza": 0.8, "motivazione": "x", "extra": 1}
        )
    with pytest.raises(RispostaModelloNonValida) as errore:
        valida_classificazione({"etichetta": "positivo", "confidenza": 1.4, "extra": 1})
    assert str(errore.value) == (
        "manca la chiave obbligatoria 'motivazione'; chiave non ammessa: 'extra'; "
        "confidenza fuori intervallo: 1.4 (ammesso [0.0, 1.0])"
    )


def test_valida_con_etichette_di_dominio_spam():
    dato = valida_classificazione(
        {"etichetta": "spam", "confidenza": 0.9, "motivazione": "recapito presente"},
        etichette=("spam", "lecito"),
    )
    assert dato["etichetta"] == "spam"


def test_stub_restituisce_le_risposte_in_ordine_e_ripete_lultima():
    stub = StubModello(["prima", "seconda"])
    assert stub.completa(SISTEMA_SENTIMENT, "a") == "prima"
    assert stub.completa(SISTEMA_SENTIMENT, "b") == "seconda"
    assert stub.completa(SISTEMA_SENTIMENT, "c") == "seconda"
    with pytest.raises(ValueError):
        StubModello([])


def test_fake_produce_json_conforme_e_motivazioni_supportate():
    fake = FakeModello()
    risposta = fake.completa(SISTEMA_SENTIMENT, "The food was great and delicious")
    dato = valida_classificazione(estrai_json(risposta))
    assert dato["etichetta"] == "positivo"
    for parola in dato["motivazione"].lower().split():
        if len(parola) >= 4 and parola.isalpha():
            assert parola in "the food was great and delicious"
    risposta_negativa = fake.completa(SISTEMA_SENTIMENT, "Rude staff and cold food")
    assert (
        valida_classificazione(estrai_json(risposta_negativa))["etichetta"]
        == "negativo"
    )


def test_spy_registra_le_chiamate_e_delega():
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
    assert spy_guasto.chiamate[0]["esito"] == "ServizioModelloNonDisponibile"


class StubTransitorio:
    """Stub che solleva un errore transitorio al primo tentativo."""

    def __init__(self) -> None:
        self.chiamate = 0

    def completa(self, sistema: str, utente: str) -> str:
        self.chiamate += 1
        if self.chiamate == 1:
            raise ServizioModelloNonDisponibile("429 simulato")
        return RISPOSTA_VALIDA


class StubPermesso:
    """Stub che solleva sempre un errore permanente di credenziali."""

    def completa(self, sistema: str, utente: str) -> str:
        raise CredenzialiModelloNonValide("401 simulato")


def test_riprova_ritenta_il_transitorio_e_non_il_permanente():
    stub = StubTransitorio()
    risposta = riprova(stub, SISTEMA_SENTIMENT, "Works great.", max_tentativi=2)
    assert risposta == RISPOSTA_VALIDA
    assert stub.chiamate == 2
    with pytest.raises(CredenzialiModelloNonValide):
        riprova(StubPermesso(), SISTEMA_SENTIMENT, "Works great.", max_tentativi=3)
    with pytest.raises(ServizioModelloNonDisponibile):
        riprova(
            StubTransitorioCheInsiste(),
            SISTEMA_SENTIMENT,
            "Works great.",
            max_tentativi=2,
        )


class StubTransitorioCheInsiste:
    """Stub che solleva sempre l'errore transitorio."""

    def completa(self, sistema: str, utente: str) -> str:
        raise ServizioModelloNonDisponibile("rete assente")


def test_classificatore_con_stub_e_fake():
    classificatore = ClassificatoreSentiment(StubModello([RISPOSTA_RECINTATA]))
    dato = classificatore.classifica("Works great.")
    assert dato == {
        "etichetta": "negativo",
        "confidenza": 0.8,
        "motivazione": "parola riscontrata: worst",
    }
    fake = ClassificatoreSentiment(FakeModello())
    dato_fake = fake.classifica("I love this phone, great camera")
    assert dato_fake["etichetta"] == "positivo"


class StubMaiValido:
    """Stub che risponde sempre con testo privo di JSON."""

    def completa(self, sistema: str, utente: str) -> str:
        return "Testo libero senza JSON."


def test_lotto_tollerante_ai_guasti():
    esiti = classifica_lotto(
        StubModello([RISPOSTA_VALIDA, "senza json", RISPOSTA_VALIDA]),
        ["a", "b", "c"],
    )
    assert esiti["successi"] == 2
    assert esiti["fallimenti"] == 1
    assert esiti["esiti"][1]["tipo"] == "RispostaModelloNonValida"
    esiti_rete = classifica_lotto(StubMaiValido(), ["a", "b"])
    assert esiti_rete["fallimenti"] == 2


def test_filtro_lessicale_sintetico():
    filtro = FiltroLessicaleSpam()
    # won (3) + free (2) + prize (3) + claim (2) = 10.
    assert filtro.punteggio("You have WON a free prize, claim now") == 10.0
    assert filtro.filtro("You have WON a free prize, claim now") is True
    assert filtro.filtro("See you at the restaurant at eight") is False


def test_matrice_confusione_sintetica():
    matrice = matrice_confusione(
        ["spam", "lecito", "spam", "lecito", "spam"],
        ["spam", "spam", "lecito", "lecito", "spam"],
        "spam",
    )
    assert matrice == {"VP": 2, "VN": 1, "FP": 1, "FN": 1}
    with pytest.raises(ValueError):
        matrice_confusione(["spam"], [], "spam")


def test_adattatore_puro_corpo_e_contenuto():
    configurazione = ConfigurazioneAI(
        base_url="https://servizio.example.org/v1",
        modello="modello-prova",
        api_key="valore-fittizio",
    )
    client = ClientOpenAICompatibile(configurazione)
    corpo = client.costruisci_corpo(SISTEMA_SENTIMENT, "Works great.")
    assert corpo["model"] == "modello-prova"
    ruoli = [m["role"] for m in corpo["messages"]]
    assert ruoli == ["system", "user"]
    assert corpo["temperature"] == 0.0
    assert json.dumps(corpo)  # serializzabile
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
    assert "valore-fittizio" not in configurazione.rappresenta()


def test_adattatore_rifiuta_corpi_http_non_decodificabili(monkeypatch):
    client = ClientOpenAICompatibile(
        ConfigurazioneAI("https://servizio.example.org/v1", "prova", "valore-fittizio")
    )
    for corpo in (b"<html>Pagina di accesso</html>", b"\xff"):
        monkeypatch.setattr(
            "urllib.request.urlopen",
            lambda *args, corpo=corpo, **kwargs: BytesIO(corpo),
        )
        with pytest.raises(RispostaModelloNonValida, match="JSON UTF-8 valido"):
            client.completa(SISTEMA_SENTIMENT, "Works great.")


def test_configurazione_segna_i_campi_mancanti(tmp_path, monkeypatch):
    monkeypatch.delenv("AI_BASE_URL", raising=False)
    monkeypatch.delenv("AI_MODEL", raising=False)
    monkeypatch.delenv("AI_API_KEY", raising=False)
    with pytest.raises(RuntimeError) as errore:
        ConfigurazioneAI.from_env(tmp_path / ".env")
    messaggio = str(errore.value)
    assert "AI_BASE_URL" in messaggio
    assert "valore-fittizio" not in messaggio


def test_griglia_controllo_con_difetti_iniettati():
    frasi = ["Works great.", "Terrible service.", "I love it."]
    attese = ["positivo", "negativo", "positivo"]

    class FakeConDifetti(FakeModello):
        def completa(self, sistema: str, utente: str) -> str:
            if "Terrible" in utente:
                return RISPOSTA_VALIDA  # etichetta errata su frase negativa
            if "I love it." == utente:
                return (
                    '{"etichetta": "positivo", "confidenza": 0.9, '
                    '"motivazione": "pure delight and craft"}'
                )  # motivazione non supportata
            return super().completa(sistema, utente)

    griglia = griglia_controllo(FakeConDifetti(), frasi, attese)
    assert griglia["conteggi"]["coerente"] == 1
    assert griglia["conteggi"]["etichetta_errata"] == 1
    assert griglia["conteggi"]["motivazione_non_supportata"] == 1

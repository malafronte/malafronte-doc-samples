"""Esperimenti offline del capitolo AI-05.

Lo script riproduce le prove del capitolo senza alcuna chiamata di rete: il
validatore su quattro risposte simulate, la politica di `riprova` con uno
stub che fallisce una volta, la griglia di controllo su `sentiment_controllo.csv`
con un fake con difetti iniettati e il confronto su `sms_spam_estratto.csv`
fra il filtro lessicale esplicito e il fake di prova. I due test double di
dimostrazione (`FakeConDifetti` e `FakeModelloSpam`) sono definiti qui e
sostituiscono il provider: i loro errori mostrano il procedimento di
verifica, non la qualità di un modello commerciale.
"""

import csv
import json
from pathlib import Path

from servizio_ai05 import (
    SISTEMA_SENTIMENT,
    SISTEMA_SPAM,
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

CARTELLA_DATASET = Path(__file__).resolve().parents[1] / "dataset"
PERCORSO_SENTIMENT = CARTELLA_DATASET / "uci-331-sentiment" / "sentiment_estratto.csv"
PERCORSO_CONTROLLO = CARTELLA_DATASET / "uci-331-sentiment" / "sentiment_controllo.csv"
PERCORSO_SMS = CARTELLA_DATASET / "uci-228-sms-spam" / "sms_spam_estratto.csv"

ETICHETTA_SENTIMENT = {0: "negativo", 1: "positivo"}


def carica_csv(percorso: Path) -> list[dict]:
    """Legge un estratto UTF-8 come lista di dizionari."""
    with percorso.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


class FakeConDifetti(FakeModello):
    """Fake del capitolo con tre difetti iniettati su indici dichiarati.

    Il fake di base risponde sempre con JSON conforme e motivazioni
    supportate; qui tre frasi dell'insieme di controllo ricevono un difetto
    diverso, per mostrare ciascuna categoria della griglia: all'indice 14
    l'etichetta viene invertita, all'indice 22 la motivazione cita parole
    assenti dal testo, all'indice 27 il JSON viene troncato. Il costruttore
    riceve la lista delle frasi di controllo e ne ricorda le tre posizioni.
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
                risposta = super().completa(sistema, utente)
                return risposta[: len(risposta) - 18]  # JSON troncato
            risposta = json.loads(super().completa(sistema, utente))
            if indice == self.DIFETTO_ETICHETTA:
                risposta["etichetta"] = (
                    "negativo" if risposta["etichetta"] == "positivo" else "positivo"
                )
            if indice == self.DIFETTO_MOTIVAZIONE:
                risposta["motivazione"] = self.MOTIVAZIONE_INVENTATA
            return json.dumps(risposta, ensure_ascii=False)
        return super().completa(sistema, utente)


class FakeModelloSpam(FakeModello):
    """Fake di prova per il filtro antispam con una regola diversa dal filtro.

    La regola semplificata usa i segnaposto dei recapiti mascherati
    (`<URL>`, `<TEL>`) e la lunghezza del messaggio: i pattern dell'estratto
    sostituiscono i recapiti reali, quindi la regola non usa alcun dato
    personale. È volutamente diversa dal filtro lessicale, così il confronto
    mostra due procedimenti distinti e non la stessa regola due volte.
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


class StubConGuasto:
    """Stub minimale per `riprova`: fallisce la prima chiamata, poi risponde."""

    def __init__(self) -> None:
        self.chiamate = 0

    def completa(self, sistema: str, utente: str) -> str:
        self.chiamate += 1
        if self.chiamate == 1:
            raise ServizioModelloNonDisponibile("HTTP 429 simulato dallo stub")
        return (
            '{"etichetta": "positivo", "confidenza": 0.9, '
            '"motivazione": "parola riscontrata: great"}'
        )


def sezione_validatore() -> None:
    print("== 1. Il validatore su quattro risposte simulate ==")
    risposte = [
        '{"etichetta": "positivo", "confidenza": 0.9, "motivazione": "parola riscontrata: great"}',
        '{"etichetta": "negativo", "confidenza": 0.8}',
        '{"etichetta": "positivo", "confidenza": 1.4, "motivazione": "ottimo"}',
        "Mi dispiace, non posso rispondere in JSON.",
    ]
    for risposta in risposte:
        try:
            dato = valida_classificazione(estrai_json(risposta))
            print(
                f"  accettata: etichetta={dato['etichetta']!r} "
                f"confidenza={dato['confidenza']}"
            )
        except RispostaModelloNonValida as errore:
            print(f"  rifiutata: {errore}")


def sezione_stub_spy() -> None:
    print("== 2. Stub e spy su due frasi ==")
    stub = StubModello(
        [
            '{"etichetta": "positivo", "confidenza": 0.9, "motivazione": "parola riscontrata: great"}',
            '{"etichetta": "negativo", "confidenza": 0.85, "motivazione": "parola riscontrata: worst"}',
        ]
    )
    spy = SpyModello(stub)
    classificatore = classifica_lotto(
        spy,
        ["Works great.", "Terrible service, never again."],
    )
    print(f"  chiamate registrate dallo spy: {spy.conteggio}")
    print(f"  esiti della prima chiamata: {spy.chiamate[0]['esito']}")
    print(
        f"  lotto: {classificatore['successi']} successi, "
        f"{classificatore['fallimenti']} fallimenti"
    )


def sezione_riprova() -> None:
    print("== 3. riprova: un errore transitorio e poi il successo ==")
    stub = StubConGuasto()
    spy = SpyModello(stub)
    risposta = riprova(spy, SISTEMA_SENTIMENT, "Works great.", max_tentativi=2)
    dato = valida_classificazione(estrai_json(risposta))
    print(f"  chiamate al modello registrate dallo spy: {spy.conteggio}")
    print(f"  esito: {dato['etichetta']!r} con confidenza {dato['confidenza']}")


def sezione_controllo() -> None:
    print("== 4. Griglia di controllo su 60 frasi con fake con difetti ==")
    righe = carica_csv(PERCORSO_CONTROLLO)
    frasi = [riga["testo"] for riga in righe]
    attese = [ETICHETTA_SENTIMENT[int(riga["sentiment"])] for riga in righe]
    fake = FakeConDifetti(frasi)
    griglia = griglia_controllo(fake, frasi, attese)
    print(f"  conteggi: {griglia['conteggi']}")
    for dettaglio in griglia["dettagli"]:
        if dettaglio["categoria"] != "coerente" and dettaglio["categoria"] in (
            "schema_invalido",
            "motivazione_non_supportata",
        ):
            print(f"  {dettaglio['categoria']}: {dettaglio['dettaglio']}")


def sezione_sms() -> None:
    print("== 5. Confronto su SMS Spam: filtro lessicale contro fake di prova ==")
    righe = carica_csv(PERCORSO_SMS)
    veri = ["spam" if riga["classe"] == "spam" else "lecito" for riga in righe]
    testi = [riga["testo"] for riga in righe]

    filtro = FiltroLessicaleSpam()
    predetti_filtro = ["spam" if filtro.filtro(t) else "lecito" for t in testi]
    matrice_filtro = matrice_confusione(veri, predetti_filtro, "spam")

    fake = FakeModelloSpam()
    predetti_fake = []
    for testo in testi:
        dato = valida_classificazione(
            estrai_json(fake.completa(SISTEMA_SPAM, testo)),
            etichette=("spam", "lecito"),
        )
        predetti_fake.append(dato["etichetta"])
    matrice_fake = matrice_confusione(veri, predetti_fake, "spam")

    for nome, matrice in (("filtro", matrice_filtro), ("fake", matrice_fake)):
        totale = sum(matrice.values())
        accuratezza = (matrice["VP"] + matrice["VN"]) / totale
        print(
            f"  {nome}: {matrice} accuratezza {accuratezza:.4f} "
            f"falsi positivi {matrice['FP']}"
        )


def main() -> None:
    sezione_validatore()
    sezione_stub_spy()
    sezione_riprova()
    sezione_controllo()
    sezione_sms()


if __name__ == "__main__":
    main()

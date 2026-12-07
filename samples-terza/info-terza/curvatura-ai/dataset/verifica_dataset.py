# /// script
# requires-python = ">=3.14"
# dependencies = ["numpy==2.5.5"]
# ///
"""Verifica offline degli estratti e dei conteggi nelle schede AI-00."""

import csv
import hashlib
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
ASSENTI = {"", "nan"}
ASSI = [f"{tipo}_{asse}" for tipo in ("total_acc", "body_gyro") for asse in "xyz"]
INDICATORI = [
    f"t{tipo}-{stat}()-{asse}"
    for tipo in ("BodyAcc", "GravityAcc", "BodyGyro")
    for stat in ("mean", "std")
    for asse in "XYZ"
]
HAR = ["finestra", "gruppo", "split", "attivita"]
CSV = (
    ("uci-240-har", "har_segnali_estratto", ",", HAR + ["campione", "tempo_s"] + ASSI),
    ("uci-240-har", "har_feature_estratto", ",", HAR + INDICATORI),
    ("uci-222-bank-marketing", "bank_estratto", ";", [
        "age", "job", "marital", "education", "default", "housing", "loan",
        "contact", "month", "day_of_week", "duration", "campaign", "pdays",
        "previous", "poutcome", "emp.var.rate", "cons.price.idx", "cons.conf.idx",
        "euribor3m", "nr.employed", "y",
    ]),
    ("uci-320-student-performance", "student_por_estratto", ";", [
        "school", "sex", "address", "famsize", "Medu", "Fedu", "reason", "studytime",
        "failures", "schoolsup", "famsup", "activities", "higher", "internet",
        "absences", "G1", "G2", "G3",
    ]),
    ("arpa-lombardia-aria", "arpa_pm10_estratto", ",", [
        "data", "sensore", "stazione", "pm10_ug_m3", "stato",
    ]),
    ("uci-331-sentiment", "sentiment_estratto", ",", ["fonte", "testo", "sentiment"]),
    ("uci-331-sentiment", "sentiment_controllo", ",", ["fonte", "testo", "sentiment"]),
    ("uci-228-sms-spam", "sms_spam_estratto", ",", ["classe", "testo"]),
    ("domini-ai-06", "movielens_small_estratto", ",", [
        "movieId", "titolo", "generi", "n_valutazioni", "media",
    ]),
)


def richiedi(condizione, messaggio):
    if not condizione:
        raise ValueError(messaggio)


def riepilogo(conteggi):
    totale = sum(conteggi.values())
    return ", ".join(
        f"{nome}: {numero}/{totale} ({numero / totale:.2%})"
        for nome, numero in sorted(conteggi.items())
    )


def leggi_csv(file, separatore, colonne):
    with file.open(encoding="utf-8", newline="") as stream:
        lettore = csv.DictReader(stream, delimiter=separatore, strict=True)
        richiedi(lettore.fieldnames == colonne, f"{file.name}: intestazione inattesa")
        righe = list(lettore)
    richiedi(
        all(None not in riga and None not in riga.values() for riga in righe),
        f"{file.name}: numero di celle incoerente",
    )
    richiedi(
        all("[omesso]" not in valore.casefold() for riga in righe for valore in riga.values()),
        f"{file.name}: segnaposto [omesso] presente",
    )
    return righe


def dettagli_csv(nome, righe):
    etichetta = {
        "har_segnali_estratto": "attivita",
        "har_feature_estratto": "attivita",
        "bank_estratto": "y",
        "sentiment_estratto": "sentiment",
        "sentiment_controllo": "sentiment",
        "sms_spam_estratto": "classe",
    }.get(nome)
    dettaglio = riepilogo(Counter(riga[etichetta] for riga in righe)) if etichetta else "—"
    if etichetta == "attivita":
        per_split = Counter(riga["split"] for riga in righe)
        dettaglio += "; " + riepilogo(per_split)
    if etichetta == "sentiment":
        per_fonte = Counter(f'{riga["fonte"]}/{riga["sentiment"]}' for riga in righe)
        dettaglio += "; " + riepilogo(per_fonte)
    if nome == "arpa_pm10_estratto":
        sopra_soglia = sum(float(riga["pm10_ug_m3"]) > 50 for riga in righe)
        lacune = sum(riga["stato"] == "assente" for riga in righe)
        dettaglio = f"PM10 > 50: {sopra_soglia}; giorni assenti: {lacune}"
    return dettaglio


def misura_csv(file, nome, colonne, righe):
    celle = [valore for riga in righe for valore in riga.values()]
    assenti = sum(valore.casefold() in ASSENTI for valore in celle)
    unknown = sum(valore == "unknown" for valore in celle)
    pdays = Counter(riga.get("pdays") for riga in righe)
    richiedi(not pdays["999"], "pdays: sentinella originale rimasta nel CSV")
    forma = f"{len(righe)} × {len(colonne)}"
    return forma, assenti, unknown, pdays["-1"], dettagli_csv(nome, righe)


def misura_npz(file):
    with np.load(file, allow_pickle=False) as dati:
        richiedi(set(dati.files) == {"immagini", "etichette"}, "Fashion-MNIST: array inattesi")
        immagini = dati["immagini"]
        etichette = dati["etichette"]
    richiedi(immagini.shape == (400, 28, 28) and etichette.shape == (400,), "Fashion-MNIST: forma")
    richiedi(immagini.dtype == etichette.dtype == np.uint8, "Fashion-MNIST: atteso uint8")
    return "400 × 28 × 28 / 400", 0, 0, 0, riepilogo(Counter(etichette.tolist()))


def riga_scheda(file, misura):
    minimo = 1 if file.stem == "sentiment_controllo" else 10_000
    richiedi(minimo <= file.stat().st_size <= 300_000, f"{file.name}: dimensione fuori intervallo")
    forma, assenti, unknown, pdays, dettaglio = misura
    return f"| {file.name} | {forma} | {assenti} | {unknown} | {pdays} | {dettaglio} |"


def verifica_relazioni(dati):
    segnali = dati["har_segnali_estratto"]
    feature = {riga["finestra"]: riga for riga in dati["har_feature_estratto"]}
    campioni = defaultdict(list)
    gruppi = defaultdict(set)
    for riga in feature.values():
        gruppi[riga["split"]].add(riga["gruppo"])
    richiedi(gruppi == {"train": {"A", "B"}, "test": {"C"}}, "HAR: gruppi train/test")
    for riga in segnali:
        riferimento = feature[riga["finestra"]]
        richiedi(all(riga[nome] == riferimento[nome] for nome in HAR), "HAR: raccordo finestra")
        campione = int(riga["campione"])
        richiedi(float(riga["tempo_s"]) == campione / 50, "HAR: passo temporale")
        campioni[riga["finestra"]].append(campione)
    richiedi(
        len(campioni) == 18 and all(indici == list(range(128)) for indici in campioni.values()),
        "HAR: servono 18 finestre complete",
    )

    student = dati["student_por_estratto"]
    indirizzi = Counter(riga["address"] for riga in student)
    richiedi(indirizzi == {"U": 452, "R": 197}, "Student: righe per tipo di residenza")
    for colonna in ("G1", "G2", "G3", "absences"):
        valori = {int(riga[colonna]) for riga in student}
        massimo = 32 if colonna == "absences" else 20
        richiedi(
            len(valori) >= 10 and all(0 <= valore <= massimo for valore in valori),
            f"Student: {colonna} fuori dominio o ridotta a fasce",
        )

    bank = dati["bank_estratto"]
    richiedi(Counter(riga["y"] for riga in bank) == {"no": 1331, "yes": 169}, "Bank: classi")
    for colonna in ("job", "education"):
        richiedi(any(riga[colonna] == "unknown" for riga in bank), f"Bank: sentinella in {colonna}")
    richiedi(
        {riga["contact"] for riga in bank} == {"cellular", "telephone"}
        and {riga["poutcome"] for riga in bank} == {"failure", "nonexistent", "success"},
        "Bank: categorie di contact e poutcome",
    )

    frasi = {}
    for nome, per_gruppo in (("sentiment_estratto", 30), ("sentiment_controllo", 10)):
        righe = dati[nome]
        frasi[nome] = {riga["testo"].strip().casefold() for riga in righe}
        attesi = {
            (fonte, classe): per_gruppo
            for fonte in ("Amazon", "IMDb", "Yelp")
            for classe in ("0", "1")
        }
        richiedi(Counter((r["fonte"], r["sentiment"]) for r in righe) == attesi, f"{nome}: gruppi")
        richiedi("" not in frasi[nome] and len(frasi[nome]) == len(righe), f"{nome}: frasi vuote o duplicate")
    richiedi(frasi["sentiment_estratto"].isdisjoint(frasi["sentiment_controllo"]),
             "Sentiment: frase in entrambi i file")
    sms = dati["sms_spam_estratto"]
    richiedi(Counter(riga["classe"] for riga in sms) == {"ham": 348, "spam": 52}, "SMS: classi")
    richiedi(all(riga["testo"].strip() for riga in sms), "SMS: messaggi vuoti")
    richiedi(
        all(int(riga["n_valutazioni"]) >= 10 for riga in dati["movielens_small_estratto"]),
        "MovieLens: aggregato con meno di dieci valutazioni",
    )
    for sensore in ("10320", "6929"):
        giorni = [date.fromisoformat(riga["data"]) for riga in dati["arpa_pm10_estratto"]
                  if riga["sensore"] == sensore]
        richiedi(
            sorted(giorno.timetuple().tm_yday for giorno in giorni if giorno.year == 2025)
            == list(range(1, 366)),
            f"ARPA: copertura del calendario del sensore {sensore}",
        )


def main():
    dati = {}
    rapporti = {}
    for cartella, nome, separatore, colonne in CSV:
        file = ROOT / cartella / f"{nome}.csv"
        righe = leggi_csv(file, separatore, colonne)
        dati[nome] = righe
        rapporti[file] = riga_scheda(file, misura_csv(file, nome, colonne, righe))
    npz = ROOT / "domini-ai-06" / "fashion_mnist_estratto.npz"
    rapporti[npz] = riga_scheda(npz, misura_npz(npz))
    verifica_relazioni(dati)
    for file, riga in rapporti.items():
        scheda = (file.parent / "DATASET_CARD.md").read_text(encoding="utf-8")
        richiedi(riga in scheda.splitlines(), f"{file.name}: conteggi diversi dalla scheda\n{riga}")
        firma = hashlib.sha256(file.read_bytes()).hexdigest()
        richiedi(f"{firma}  {file.name}" in scheda.splitlines(), f"{file.name}: SHA-256 diverso")
        print(riga)
    print(f"OK: {len(rapporti)} file; dimensioni, schemi, conteggi, relazioni e SHA-256 verificati.")


if __name__ == "__main__":
    main()

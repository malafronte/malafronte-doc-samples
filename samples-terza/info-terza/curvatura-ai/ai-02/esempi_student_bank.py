"""Dal record-dizionario al DataFrame su Student Performance e Bank Marketing."""

import csv
from pathlib import Path

import pandas as pd

CARTELLA_DATASET = Path(__file__).resolve().parent.parent / "dataset"
PERCORSO_STUDENTI = (
    CARTELLA_DATASET / "uci-320-student-performance" / "student_por_estratto.csv"
)
PERCORSO_BANK = CARTELLA_DATASET / "uci-222-bank-marketing" / "bank_estratto.csv"
COLONNE_TESTUALI_BANK = ("job", "marital", "education", "default", "housing", "loan")
SENTINELLA_PDAYS = -1
# Estremi delle fasce d'età: (19, 30], (30, 45], (45, 60], (60, 100].
FASCE_ETA = (19, 30, 45, 60, 100)
ETICHETTE_FASCE_ETA = ("20-30", "31-45", "46-60", "oltre 60")


def carica_record_studenti(percorso: Path = PERCORSO_STUDENTI) -> list[dict[str, str]]:
    """Legge l'estratto come lista di dizionari, con i soli valori testuali del CSV."""
    with percorso.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter=";"))


def carica_studenti(percorso: Path = PERCORSO_STUDENTI) -> pd.DataFrame:
    """Legge l'estratto con `read_csv`, che deduce il tipo numerico delle colonne."""
    return pd.read_csv(percorso, sep=";", encoding="utf-8")


def carica_bank(percorso: Path = PERCORSO_BANK) -> pd.DataFrame:
    """Legge l'estratto Bank Marketing dichiarando separatore e codifica."""
    return pd.read_csv(percorso, sep=";", encoding="utf-8")


# --- La stessa domanda posta a una lista di dizionari e a un DataFrame ---


def frequenze_scuola_lista(records: list[dict[str, str]]) -> dict[str, int]:
    """Conta gli studenti per scuola scorrendo i record con un ciclo."""
    conteggio: dict[str, int] = {}
    for record in records:
        scuola = record["school"]
        conteggio[scuola] = conteggio.get(scuola, 0) + 1
    return conteggio


def media_voto_lista(records: list[dict[str, str]], colonna: str) -> float:
    """Calcola la media di una colonna numerica convertendo ogni valore letto come testo."""
    valori = [int(record[colonna]) for record in records]
    return sum(valori) / len(valori)


def filtrati_lista(
    records: list[dict[str, str]], studio_minimo: int, assenze_massime: int
) -> list[dict[str, str]]:
    """Seleziona i record con tempo di studio e assenze entro i limiti indicati."""
    return [
        record
        for record in records
        if int(record["studytime"]) >= studio_minimo
        and int(record["absences"]) <= assenze_massime
    ]


def filtrati_dataframe(
    studenti: pd.DataFrame, studio_minimo: int, assenze_massime: int
) -> pd.DataFrame:
    """Seleziona le righe con una maschera booleana composta con l'operatore `&`."""
    maschera = (studenti["studytime"] >= studio_minimo) & (
        studenti["absences"] <= assenze_massime
    )
    return studenti[maschera]


# --- Ricodifica delle sentinelle di Bank Marketing ---


def conta_unknown(bank: pd.DataFrame) -> int:
    """Conta le celle di testo uguali a ``"unknown"``; i mancanti non contano."""
    return sum(int((bank[colonna] == "unknown").sum()) for colonna in bank.columns)


def ricodifica_unknown(
    bank: pd.DataFrame, colonne: tuple[str, ...] = COLONNE_TESTUALI_BANK
) -> pd.DataFrame:
    """Sostituisce la sentinella ``"unknown"`` con un valore mancante; non modifica ``bank``."""
    risultato = bank.copy()
    for colonna in colonne:
        risultato[colonna] = risultato[colonna].replace("unknown", pd.NA)
    return risultato


def ricodifica_pdays(bank: pd.DataFrame) -> pd.DataFrame:
    """Sostituisce la sentinella ``-1`` di ``pdays`` con un valore mancante.

    Aggiunge tre colonne booleane: ``pdays_assente`` segnala la sentinella,
    ``contattato_in_precedenza`` deriva dalla colonna ``previous`` e
    ``mai_contattato`` è la sua negazione. Il DataFrame in ingresso non cambia.
    """
    risultato = bank.copy()
    risultato["pdays_assente"] = risultato["pdays"] == SENTINELLA_PDAYS
    risultato["contattato_in_precedenza"] = risultato["previous"] > 0
    risultato["mai_contattato"] = ~risultato["contattato_in_precedenza"]
    # Il tipo Int64 nullable conserva i giorni come interi e accetta <NA>.
    risultato["pdays"] = (
        risultato["pdays"].astype("Int64").mask(risultato["pdays_assente"])
    )
    return risultato


# --- Colonne derivate, frequenze e aggregazioni ---


def aggiungi_media_periodi(studenti: pd.DataFrame) -> pd.DataFrame:
    """Aggiunge la media dei voti dei primi due periodi; non modifica ``studenti``."""
    risultato = studenti.copy()
    risultato["media_g1_g2"] = (risultato["G1"] + risultato["G2"]) / 2
    return risultato


def fascia_eta(eta: pd.Series) -> pd.Series:
    """Suddivide l'età nelle fasce (19, 30], (30, 45], (45, 60] e (60, 100]."""
    return pd.cut(eta, bins=FASCE_ETA, labels=ETICHETTE_FASCE_ETA)


def tasso_adesione_per(bank: pd.DataFrame, colonna: str) -> pd.DataFrame:
    """Riassume righe, adesioni e tasso di adesione per ogni categoria di ``colonna``."""
    tabella = bank.assign(adesione=bank["y"] == "yes")
    riepilogo = tabella.groupby(colonna)["adesione"].agg(
        righe="size", adesioni="sum", tasso_yes_pct="mean"
    )
    riepilogo["tasso_yes_pct"] = (riepilogo["tasso_yes_pct"] * 100).round(2)
    return riepilogo.reset_index()


def main() -> None:
    records = carica_record_studenti()
    studenti = carica_studenti()
    bank = carica_bank()

    print("=== A. Lista di dizionari e DataFrame")
    print(f"Record: {len(records)} dizionari, primo record: {records[0]}")
    print(f"DataFrame: forma {studenti.shape}, dtype delle colonne:")
    print(studenti.dtypes.to_string())
    print(f"Scuole, versione lista: {frequenze_scuola_lista(records)}")
    print(f"Scuole, versione DataFrame: {studenti['school'].value_counts().to_dict()}")
    print(f"Media G3, versione lista: {media_voto_lista(records, 'G3'):.3f}")
    print(f"Media G3, versione DataFrame: {studenti['G3'].mean():.3f}")
    print(f"Filtrati, versione lista: {len(filtrati_lista(records, 3, 5))}")
    print(f"Filtrati, versione DataFrame: {len(filtrati_dataframe(studenti, 3, 5))}")

    print("=== B. Selezione per etichetta e per posizione")
    print("loc[1:3, ['school', 'G3']] (etichetta 3 inclusa):")
    print(studenti.loc[1:3, ["school", "G3"]].to_string())
    print("iloc[1:3, [0, 2]] (posizione 3 esclusa):")
    print(studenti.iloc[1:3, [0, 2]].to_string())

    print("=== C. Ricodifica delle sentinelle di Bank Marketing")
    print(
        f"Celle 'unknown' prima: {conta_unknown(bank)}; valori mancanti prima: {int(bank.isna().to_numpy().sum())}"
    )
    bank_na = ricodifica_unknown(bank)
    print(f"Valori mancanti dopo: {int(bank_na.isna().to_numpy().sum())}")
    print(bank_na.isna().sum()[bank_na.isna().sum() > 0].to_string())
    bank_pdays = ricodifica_pdays(bank)
    print(f"Sentinelle pdays == -1: {int(bank_pdays['pdays_assente'].sum())}")
    print(f"mai_contattato (previous == 0): {int(bank_pdays['mai_contattato'].sum())}")
    print(
        f"Sentinella con contatti dichiarati: {int((bank_pdays['pdays_assente'] & bank_pdays['contattato_in_precedenza']).sum())}"
    )
    print(
        f"pdays: dtype {bank_pdays['pdays'].dtype}, mancanti {int(bank_pdays['pdays'].isna().sum())}"
    )
    print(f"Bank originale intatto: {conta_unknown(bank)} celle 'unknown'")

    print("=== D. Colonne derivate, frequenze e groupby")
    studenti_der = aggiungi_media_periodi(studenti)
    print(studenti_der[["G1", "G2", "G3", "media_g1_g2"]].head(4).to_string())
    print(
        f"Quota per scuola (%): {(studenti['school'].value_counts(normalize=True) * 100).round(2).to_dict()}"
    )
    print("Media G3 per scuola:")
    print(
        studenti.groupby("school")["G3"]
        .agg(righe="size", media="mean", mediana="median")
        .round(3)
        .reset_index()
        .to_string(index=False)
    )
    bank_fasce = bank.assign(fascia_eta=fascia_eta(bank["age"]))
    print("Tasso di adesione per fascia d'età:")
    print(tasso_adesione_per(bank_fasce, "fascia_eta").to_string(index=False))
    print("Tasso di adesione per titolo di studio:")
    print(tasso_adesione_per(bank, "education").to_string(index=False))


if __name__ == "__main__":
    main()

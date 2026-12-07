"""Audit quantitativo ed etico di dataset tabellari prima della modellazione."""

import sys
from pathlib import Path

import pandas as pd

from esempi_student_bank import (
    COLONNE_TESTUALI_BANK,
    carica_bank,
    conta_unknown,
    fascia_eta,
    ricodifica_pdays,
    ricodifica_unknown,
    tasso_adesione_per,
)
from pipeline_pulizia_arpa import (
    COLONNA_MISURA,
    COLONNE_ARPA,
    carica_arpa,
    conteggio_mancanti,
    esporta_csv,
    esporta_json,
    imputa_mediana_per_gruppo,
    riepilogo_mancanti,
    scarta_mancanti,
    statistiche,
)

COLONNE_BANK = (
    "age",
    "job",
    "marital",
    "education",
    "default",
    "housing",
    "loan",
    "contact",
    "month",
    "day_of_week",
    "duration",
    "campaign",
    "pdays",
    "previous",
    "poutcome",
    "emp.var.rate",
    "cons.price.idx",
    "cons.conf.idx",
    "euribor3m",
    "nr.employed",
    "y",
)
COLONNE_NUMERICHE_BANK = (
    "age",
    "duration",
    "campaign",
    "pdays",
    "previous",
    "emp.var.rate",
    "cons.price.idx",
    "cons.conf.idx",
    "euribor3m",
    "nr.employed",
)
COLONNE_CATEGORICHE_BANK = (
    "job",
    "marital",
    "education",
    "default",
    "housing",
    "loan",
    "contact",
    "poutcome",
)
# Codici che una fonte può usare al posto di un dato assente.
SENTINELLE_TESTUALI = frozenset(
    {"unknown", "na", "n/a", "nan", "null", "none", "missing", "?"}
)
SOGLIA_QUOTA = 10.0
SOGLIA_NAN = 20.0
RIGHE_MINIME = 30

SCHEMA_ARPA = {
    "colonne_obbligatorie": COLONNE_ARPA,
    "tipi_attesi": {
        "data": "testo",
        "sensore": "numerico",
        "stazione": "testo",
        COLONNA_MISURA: "numerico",
        "stato": "testo",
    },
    # `NA` è una categoria della fonte ("misura non disponibile"), non un buco.
    "sentinelle_dichiarate": {"stato": ("NA",)},
}
SCHEMA_BANK = {
    "colonne_obbligatorie": COLONNE_BANK,
    "tipi_attesi": {
        **dict.fromkeys(COLONNE_NUMERICHE_BANK, "numerico"),
        **dict.fromkeys(COLONNE_CATEGORICHE_BANK, "testo"),
        "month": "testo",
        "day_of_week": "testo",
        "y": "testo",
    },
    "sentinelle_dichiarate": dict.fromkeys(COLONNE_TESTUALI_BANK, ("unknown",)),
}


# --- Normalizzazione e validazione ---


def _colonna_di_testo(serie: pd.Series) -> bool:
    """Dice se una colonna contiene testo (dtype `str` oppure `object`)."""
    return bool(
        pd.api.types.is_string_dtype(serie) or pd.api.types.is_object_dtype(serie)
    )


def conta_valore(serie: pd.Series, valore: object) -> int:
    """Conta le celle di una colonna uguali a ``valore``; i mancanti non contano."""
    return int((serie == valore).sum())


def normalizza_testo(serie: pd.Series, minuscole: bool = False) -> pd.Series:
    """Rimuove gli spazi iniziali e finali e, se richiesto, porta a minuscolo."""
    risultato = serie.str.strip()
    if minuscole:
        risultato = risultato.str.lower()
    return risultato


def valida_schema(
    df: pd.DataFrame,
    colonne_obbligatorie: tuple[str, ...],
    tipi_attesi: dict[str, str] | None = None,
    sentinelle_dichiarate: dict[str, tuple[str, ...]] | None = None,
) -> list[str]:
    """Verifica colonne obbligatorie, tipi effettivi e sentinelle dichiarate.

    Restituisce l'elenco dei problemi trovati: una lista vuota dichiara la
    tabella pronta per l'analisi. In ``tipi_attesi`` ogni colonna è dichiarata
    ``"numerico"`` oppure ``"testo"``. Una colonna con tipo atteso
    ``"numerico"`` deve avere un tipo numerico anche se tutti i valori sono
    convertibili: il controllo non modifica la tabella ricevuta. In
    ``sentinelle_dichiarate`` si elencano, per colonna, i codici sentinella
    attesi e accettati; ogni altro codice sentinella è un problema.
    """
    tipi_attesi = tipi_attesi or {}
    sentinelle_dichiarate = sentinelle_dichiarate or {}
    problemi: list[str] = []

    mancanti = [
        colonna for colonna in colonne_obbligatorie if colonna not in df.columns
    ]
    if mancanti:
        problemi.append(f"colonne mancanti: {', '.join(mancanti)}")

    for colonna, tipo in tipi_attesi.items():
        if colonna not in df.columns:
            continue
        if tipo == "numerico" and not pd.api.types.is_numeric_dtype(df[colonna]):
            convertita = pd.to_numeric(df[colonna], errors="coerce")
            non_convertibili = int(convertita.isna().sum() - df[colonna].isna().sum())
            if non_convertibili:
                problemi.append(
                    f"{colonna}: valori non convertibili in numero: {non_convertibili}"
                )
            else:
                problemi.append(
                    f"{colonna}: attesa una colonna numerica, trovato dtype {df[colonna].dtype}"
                )
        if tipo == "testo" and not _colonna_di_testo(df[colonna]):
            problemi.append(
                f"{colonna}: attesa una colonna di testo, trovato dtype {df[colonna].dtype}"
            )

    for colonna in df.columns:
        if not _colonna_di_testo(df[colonna]):
            continue
        valori = normalizza_testo(df[colonna], minuscole=True).dropna()
        dichiarate = {
            codice.strip().lower()
            for codice in sentinelle_dichiarate.get(colonna, ())
        }
        for sentinella in sorted(SENTINELLE_TESTUALI):
            celle = int((valori == sentinella).sum())
            if celle and sentinella not in dichiarate:
                problemi.append(
                    f"{colonna}: celle con la sentinella '{sentinella}' "
                    f"non dichiarata: {celle}"
                )
    return problemi


def valida_dominio(
    serie: pd.Series, min_val: float, max_val: float
) -> tuple[pd.Index, int]:
    """Trova i valori fuori dall'intervallo ``[min_val, max_val]``.

    Restituisce le etichette delle righe fuori dominio e il numero dei valori
    mancanti. I valori che non sono numeri diventano mancanti; il confronto con
    un valore mancante è falso, quindi i mancanti non entrano nel primo risultato.
    """
    numeri = pd.to_numeric(serie, errors="coerce")
    fuori = numeri[(numeri < min_val) | (numeri > max_val)]
    return fuori.index, conteggio_mancanti(numeri)


def deduplica(
    df: pd.DataFrame, chiave: tuple[str, ...], keep: str = "first"
) -> tuple[pd.DataFrame, int]:
    """Rimuove i duplicati sulla chiave composta ``chiave`` con una regola esplicita.

    ``keep="first"`` conserva la prima occorrenza nell'ordine della tabella,
    ``keep="last"`` l'ultima. Restituisce la tabella pulita, con indice
    numerato di nuovo da zero, e il numero di righe rimosse.
    """
    if keep not in ("first", "last"):
        raise ValueError("keep deve essere 'first' oppure 'last'")
    mancanti = [colonna for colonna in chiave if colonna not in df.columns]
    if mancanti:
        raise ValueError(f"colonne della chiave mancanti: {', '.join(mancanti)}")
    pulita = df.drop_duplicates(subset=list(chiave), keep=keep).reset_index(drop=True)
    return pulita, int(len(df) - len(pulita))


# --- I quattro indicatori dell'audit ---


def completezza_per_colonna(df: pd.DataFrame) -> pd.DataFrame:
    """Indicatore 1a: mancanti e percentuale di mancanti per ogni colonna."""
    righe = len(df)
    tabella = pd.DataFrame(
        {"colonna": pd.Index(df.columns), "mancanti": df.isna().sum().to_numpy()}
    )
    percentuale = tabella["mancanti"] / righe * 100 if righe else 0.0
    tabella["mancanti_pct"] = percentuale.round(2)
    return tabella


def completezza_per_sottogruppo(
    df: pd.DataFrame, colonna_valore: str, colonna_gruppo: str
) -> pd.DataFrame:
    """Indicatore 1b: mancanti di ``colonna_valore`` dentro ogni sottogruppo."""
    tabella = df.assign(mancante=df[colonna_valore].isna())
    return (
        tabella.groupby(colonna_gruppo, dropna=False)
        .agg(righe=(colonna_valore, "size"), mancanti=("mancante", "sum"))
        .assign(mancanti_pct=lambda r: (r["mancanti"] / r["righe"] * 100).round(2))
        .reset_index()
        .rename(columns={colonna_gruppo: "categoria"})
    )


def bilanciamento_target(df: pd.DataFrame, colonna_target: str) -> pd.DataFrame:
    """Indicatore 2: righe e quota di ogni categoria della variabile obiettivo."""
    tabella = (
        df[colonna_target].value_counts(dropna=False).rename("righe").reset_index()
    )
    tabella = tabella.rename(columns={colonna_target: "categoria"})
    tabella["quota_pct"] = (tabella["righe"] / len(df) * 100).round(2)
    return tabella


def rappresentativita_sottogruppi(
    df: pd.DataFrame, colonne: tuple[str, ...]
) -> pd.DataFrame:
    """Indicatore 3: quota di ogni categoria nelle colonne di sottogruppo."""
    pezzi = []
    for colonna in colonne:
        pezzo = bilanciamento_target(df, colonna)
        pezzo.insert(0, "colonna", colonna)
        pezzi.append(pezzo)
    return pd.concat(pezzi, ignore_index=True)


def audit_sottogruppi(
    df: pd.DataFrame,
    colonne: tuple[str, ...],
    soglia_quota: float = SOGLIA_QUOTA,
    soglia_nan: float = SOGLIA_NAN,
) -> pd.DataFrame:
    """Indicatore 4, soglie numeriche: categorie rare e colonne con troppi mancanti.

    Segnala le categorie con quota inferiore a ``soglia_quota`` (in percentuale
    delle righe) e le colonne con tasso di mancanti superiore a ``soglia_nan``.
    """
    colonne_uscita = ["colonna", "categoria", "righe", "quota_pct", "motivo"]
    if len(df) == 0:
        return pd.DataFrame(columns=colonne_uscita)
    segnalazioni = []
    for colonna in colonne:
        mancanti = int(df[colonna].isna().sum())
        tasso_mancanti = mancanti / len(df) * 100
        if tasso_mancanti > soglia_nan:
            segnalazioni.append(
                {
                    "colonna": colonna,
                    "categoria": "<NA>",
                    "righe": mancanti,
                    "quota_pct": round(tasso_mancanti, 2),
                    "motivo": f"mancanti oltre il {soglia_nan:g}%",
                }
            )
        for categoria, righe in df[colonna].value_counts().items():
            quota = righe / len(df) * 100
            if quota < soglia_quota:
                segnalazioni.append(
                    {
                        "colonna": colonna,
                        "categoria": categoria,
                        "righe": int(righe),
                        "quota_pct": round(quota, 2),
                        "motivo": f"quota sotto il {soglia_quota:g}%",
                    }
                )
    if not segnalazioni:
        return pd.DataFrame(columns=colonne_uscita)
    tabella = pd.DataFrame(segnalazioni)
    ordinata = tabella.sort_values(["colonna", "quota_pct"], kind="stable")
    return ordinata[colonne_uscita].reset_index(drop=True)


def gruppi_poco_numerosi(
    tasso_per_gruppo: pd.DataFrame, righe_minime: int = RIGHE_MINIME
) -> pd.DataFrame:
    """Indicatore 4, gruppi piccoli: il loro tasso è calcolato su pochi casi."""
    return tasso_per_gruppo[tasso_per_gruppo["righe"] < righe_minime].reset_index(
        drop=True
    )


def rischi_bias_bank(
    bank: pd.DataFrame, righe_minime: int = RIGHE_MINIME
) -> pd.DataFrame:
    """Indicatore 4, rischi di bias misurabili sull'estratto Bank Marketing.

    Ogni riga associa un rischio all'evidenza numerica che lo rende visibile:
    classi sbilanciate, categorie con pochissimi casi, gruppi troppo piccoli
    per un tasso affidabile e incoerenze fra la sentinella di ``pdays`` e la
    colonna ``previous``.
    """
    righe = len(bank)
    adesioni = int((bank["y"] == "yes").sum())
    rischi = [
        {
            "rischio": "classi sbilanciate",
            "evidenza": f"y = 'yes' in {adesioni / righe * 100:.2f}% delle righe ({adesioni} su {righe})",
            "origine": "campionamento",
        }
    ]
    for colonna in COLONNE_TESTUALI_BANK:
        if colonna not in bank.columns:
            continue
        conteggi = bank[colonna].value_counts()
        for categoria, casi in conteggi[conteggi < righe_minime].items():
            casi = int(casi)
            rischi.append(
                {
                    "rischio": "categoria con pochissimi casi",
                    "evidenza": (
                        f"{colonna} = '{categoria}' in {casi} "
                        f"rig{'a' if casi == 1 else 'he'} su {righe}"
                    ),
                    "origine": "rappresentatività",
                }
            )
    con_fasce = bank.assign(fascia_eta=fascia_eta(bank["age"]))
    for _, riga in gruppi_poco_numerosi(
        tasso_adesione_per(con_fasce, "fascia_eta"), righe_minime
    ).iterrows():
        rischi.append(
            {
                "rischio": "tasso calcolato su un gruppo piccolo",
                "evidenza": (
                    f"fascia_eta = '{riga['fascia_eta']}': {riga['tasso_yes_pct']}% "
                    f"di adesioni su {int(riga['righe'])} righe"
                ),
                "origine": "campionamento",
            }
        )
    if {"pdays_assente", "contattato_in_precedenza"} <= set(bank.columns):
        assente, contattato = bank["pdays_assente"], bank["contattato_in_precedenza"]
    else:
        ricodificato = ricodifica_pdays(bank)
        assente, contattato = (
            ricodificato["pdays_assente"],
            ricodificato["contattato_in_precedenza"],
        )
    incoerenti = int((assente & contattato).sum())
    if incoerenti:
        rischi.append(
            {
                "rischio": "sentinella incoerente con un'altra colonna",
                "evidenza": f"pdays == -1 con previous > 0 in {incoerenti} righe",
                "origine": "qualità dei dati",
            }
        )
    return pd.DataFrame(rischi, columns=["rischio", "evidenza", "origine"])


# --- Confronto fra politiche e pipeline integrata ---


def variazione_pct(nuovo: float, vecchio: float) -> float:
    """Variazione percentuale di ``nuovo`` rispetto a ``vecchio``."""
    if vecchio == 0:
        return 0.0 if nuovo == 0 else float("nan")
    return (nuovo - vecchio) / vecchio * 100


def confronta_strategie(
    df: pd.DataFrame, colonna: str, colonna_gruppo: str
) -> pd.DataFrame:
    """Confronta scarto e imputazione dei mancanti di ``colonna`` per gruppo.

    Restituisce una riga per strategia (originale, scarto, imputazione) con
    righe, statistiche e variazione percentuale rispetto all'originale per
    media, deviazione standard e numero di valori validi.
    """
    versioni = {
        "originale": df[colonna],
        "scarto": scarta_mancanti(df, colonna)[colonna],
        "imputazione": imputa_mediana_per_gruppo(df, colonna, colonna_gruppo)[colonna],
    }
    tabella = pd.DataFrame(
        {nome: statistiche(serie) for nome, serie in versioni.items()}
    ).T
    for misura in ("media", "deviazione_std", "valide"):
        base = tabella.loc["originale", misura]
        tabella[f"delta_{misura}_pct"] = [
            round(variazione_pct(valore, base), 2) for valore in tabella[misura]
        ]
    tabella.index.name = "strategia"
    return tabella.reset_index()


def audit_arpa(arpa: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Applica gli indicatori di audit all'estratto ARPA Lombardia."""
    return {
        "completezza_colonne": completezza_per_colonna(arpa),
        "completezza_stazioni": completezza_per_sottogruppo(
            arpa, COLONNA_MISURA, "stazione"
        ),
        "completezza_stato": completezza_per_sottogruppo(arpa, COLONNA_MISURA, "stato"),
        "mancanti_per_stazione_e_stato": riepilogo_mancanti(arpa),
    }


def audit_bank(bank: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Applica gli indicatori di audit all'estratto Bank Marketing ricodificato."""
    return {
        "completezza_colonne": completezza_per_colonna(bank),
        "bilanciamento_y": bilanciamento_target(bank, "y"),
        "rappresentativita": rappresentativita_sottogruppi(
            bank, COLONNE_CATEGORICHE_BANK
        ),
        "soglie": audit_sottogruppi(bank, COLONNE_CATEGORICHE_BANK),
        "rischi_bias": rischi_bias_bank(bank),
    }


def pipeline_integrata(
    arpa: pd.DataFrame,
    bank: pd.DataFrame,
    cartella_uscita: Path | None = None,
) -> dict:
    """Valida, pulisce e audita i due estratti senza modificarli.

    1. valida gli schemi delle due tabelle e solleva ``ValueError`` se non
       sono conformi;
    2. scarta le righe ARPA senza misura e ricodifica le sentinelle di Bank
       Marketing (``"unknown"`` e ``pdays == -1``);
    3. misura righe e celle mancanti prima e dopo;
    4. calcola le tabelle di audit dell'estratto ARPA originale e della
       tabella Bank Marketing ricodificata;
    5. con ``cartella_uscita`` scrive i due CSV puliti e il report JSON dei
       conteggi, tutti in UTF-8 senza BOM.
    """
    problemi = valida_schema(arpa, **SCHEMA_ARPA) + valida_schema(bank, **SCHEMA_BANK)
    if problemi:
        raise ValueError("schema non valido: " + "; ".join(problemi))

    arpa_pulito = scarta_mancanti(arpa)
    bank_pulito = ricodifica_pdays(ricodifica_unknown(bank))

    unknown_prima = conta_unknown(bank)
    sentinelle_prima = conta_valore(bank["pdays"], -1)
    misure = pd.DataFrame(
        [
            {
                "dataset": "ARPA Lombardia",
                "indicatore": "righe",
                "prima": len(arpa),
                "dopo": len(arpa_pulito),
            },
            {
                "dataset": "ARPA Lombardia",
                "indicatore": "celle mancanti",
                "prima": int(arpa.isna().to_numpy().sum()),
                "dopo": int(arpa_pulito.isna().to_numpy().sum()),
            },
            {
                "dataset": "Bank Marketing",
                "indicatore": "righe",
                "prima": len(bank),
                "dopo": len(bank_pulito),
            },
            {
                "dataset": "Bank Marketing",
                "indicatore": "celle con la sentinella 'unknown'",
                "prima": unknown_prima,
                "dopo": conta_unknown(bank_pulito),
            },
            {
                "dataset": "Bank Marketing",
                "indicatore": "celle con la sentinella pdays == -1",
                "prima": sentinelle_prima,
                "dopo": conta_valore(bank_pulito["pdays"], -1),
            },
            {
                "dataset": "Bank Marketing",
                "indicatore": "celle mancanti",
                "prima": int(bank.isna().to_numpy().sum()),
                "dopo": int(bank_pulito.isna().to_numpy().sum()),
            },
        ]
    )
    audit = {"arpa": audit_arpa(arpa), "bank": audit_bank(bank_pulito)}
    if cartella_uscita is not None:
        esporta_csv(arpa_pulito, cartella_uscita / "arpa_pm10_pulito.csv")
        esporta_csv(bank_pulito, cartella_uscita / "bank_ricodificato.csv")
        esporta_json(misure, cartella_uscita / "misure_prima_dopo.json")
    return {
        "arpa_pulito": arpa_pulito,
        "bank_pulito": bank_pulito,
        "misure": misure,
        "audit": audit,
    }


def main() -> None:
    """Stampa l'audit dei due estratti ed esegue la pipeline integrata."""
    arpa = carica_arpa()
    bank = carica_bank()
    print(f"Problemi di schema ARPA: {valida_schema(arpa, **SCHEMA_ARPA)}")
    print(f"Problemi di schema Bank: {valida_schema(bank, **SCHEMA_BANK)}")

    print("=== Audit ARPA Lombardia")
    for nome, tabella in audit_arpa(arpa).items():
        print(f"--- {nome}")
        print(tabella.to_string(index=False))
    print("--- confronto fra politiche per i mancanti")
    print(
        confronta_strategie(arpa, COLONNA_MISURA, "stazione")
        .round(2)
        .to_string(index=False)
    )

    print("=== Audit Bank Marketing")
    bank_pulito = ricodifica_pdays(ricodifica_unknown(bank))
    for nome, tabella in audit_bank(bank_pulito).items():
        print(f"--- {nome}")
        print(tabella.to_string(index=False))

    cartella = Path(sys.argv[1]) if len(sys.argv) == 2 else None
    risultato = pipeline_integrata(arpa, bank, cartella)
    print("=== Pipeline integrata: conteggi prima e dopo")
    print(risultato["misure"].to_string(index=False))
    if cartella is not None:
        print(f"File scritti in {cartella}")


if __name__ == "__main__":
    main()

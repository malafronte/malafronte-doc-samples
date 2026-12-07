"""Pulizia riproducibile dei dati PM10 ARPA Lombardia con Pandas."""

import sys
from pathlib import Path

import pandas as pd

PERCORSO_ARPA = (
    Path(__file__).resolve().parent.parent
    / "dataset"
    / "arpa-lombardia-aria"
    / "arpa_pm10_estratto.csv"
)
COLONNE_ARPA = ("data", "sensore", "stazione", "pm10_ug_m3", "stato")
COLONNA_MISURA = "pm10_ug_m3"
SOGLIA_PM10 = 50.0


def carica_arpa(percorso: Path = PERCORSO_ARPA) -> pd.DataFrame:
    """Legge l'estratto ARPA conservando la categoria ``NA`` della colonna ``stato``.

    Senza ``keep_default_na=False`` la lettura predefinita considererebbe
    ``NA`` un valore mancante, trasformando una categoria della fonte in un
    buco della tabella. Restano mancanti soltanto le celle scritte ``NaN``.
    """
    return pd.read_csv(
        percorso,
        sep=",",
        encoding="utf-8",
        keep_default_na=False,
        na_values=["NaN"],
    )


def conteggio_mancanti(serie: pd.Series) -> int:
    """Conta i valori mancanti di una colonna."""
    return int(serie.isna().sum())


def riepilogo_mancanti(arpa: pd.DataFrame) -> pd.DataFrame:
    """Conta righe e misure mancanti per ogni combinazione di stazione e stato."""
    return (
        arpa.groupby(["stazione", "stato"])
        .agg(
            righe=(COLONNA_MISURA, "size"),
            mancanti=(COLONNA_MISURA, conteggio_mancanti),
        )
        .reset_index()
    )


def percentuale_mancanti_per_stazione(arpa: pd.DataFrame) -> pd.DataFrame:
    """Riporta righe, mancanti e percentuale di mancanti della misura per stazione."""
    tabella = arpa.assign(mancante=arpa[COLONNA_MISURA].isna())
    return (
        tabella.groupby("stazione")
        .agg(righe=("data", "size"), mancanti=("mancante", "sum"))
        .assign(mancanti_pct=lambda r: (r["mancanti"] / r["righe"] * 100).round(2))
        .reset_index()
    )


# --- Le due politiche per i valori mancanti ---


def scarta_mancanti(arpa: pd.DataFrame, colonna: str = COLONNA_MISURA) -> pd.DataFrame:
    """Restituisce una copia priva delle righe con valore mancante in ``colonna``."""
    return arpa.dropna(subset=[colonna]).reset_index(drop=True)


def imputa_mediana_per_gruppo(
    df: pd.DataFrame, colonna: str, colonna_gruppo: str
) -> pd.DataFrame:
    """Sostituisce i mancanti di ``colonna`` con la mediana del proprio gruppo.

    La mediana viene calcolata con ``transform``, che la ripete su ogni riga del
    gruppo restando allineata all'indice. Un gruppo con tutti i valori mancanti
    non ha una mediana: i suoi valori restano mancanti. Una colonna intera
    su cui si imputa passa a ``Float64`` per conservare le mediane frazionarie.
    ``df`` non cambia.
    """
    risultato = df.copy()
    mediana_del_gruppo = risultato.groupby(colonna_gruppo)[colonna].transform("median")
    misure = risultato[colonna]
    da_imputare = misure.isna() & mediana_del_gruppo.notna()
    if pd.api.types.is_integer_dtype(misure.dtype) and da_imputare.any():
        misure = misure.astype("Float64")
    risultato[colonna] = misure.fillna(mediana_del_gruppo)
    return risultato


# --- Misura dell'effetto e uscite ---


def statistiche(serie: pd.Series) -> dict[str, float]:
    """Riassume una colonna numerica ignorando i valori mancanti."""
    valide = serie.dropna().astype("float64")
    return {
        "righe": float(len(serie)),
        "valide": float(len(valide)),
        "media": float(valide.mean()),
        "deviazione_std": float(valide.std()),
        "mediana": float(valide.median()),
        "minimo": float(valide.min()),
        "massimo": float(valide.max()),
    }


def tabella_statistiche(versioni: dict[str, pd.Series]) -> pd.DataFrame:
    """Affianca le statistiche di più versioni della stessa colonna numerica."""
    return pd.DataFrame({nome: statistiche(serie) for nome, serie in versioni.items()})


def aggiungi_superamento(arpa: pd.DataFrame) -> pd.DataFrame:
    """Aggiunge la colonna booleana dei superamenti stretti della soglia PM10."""
    risultato = arpa.copy()
    risultato["superamento"] = risultato[COLONNA_MISURA] > SOGLIA_PM10
    return risultato


def esporta_csv(tabella: pd.DataFrame, percorso: Path) -> None:
    """Salva la tabella in CSV UTF-8 senza BOM, senza la colonna dell'indice."""
    percorso.parent.mkdir(parents=True, exist_ok=True)
    tabella.to_csv(percorso, index=False, encoding="utf-8")


def esporta_json(tabella: pd.DataFrame, percorso: Path) -> None:
    """Salva la tabella come elenco JSON di record in UTF-8 senza BOM."""
    percorso.parent.mkdir(parents=True, exist_ok=True)
    tabella.to_json(percorso, orient="records", force_ascii=False, indent=2)


def _verifica_schema_arpa(arpa: pd.DataFrame) -> None:
    """Solleva ``ValueError`` se la tabella non ha le colonne attese."""
    if list(arpa.columns) != list(COLONNE_ARPA):
        raise ValueError(
            f"colonne attese {list(COLONNE_ARPA)}, trovate {list(arpa.columns)}"
        )
    if not pd.api.types.is_numeric_dtype(arpa[COLONNA_MISURA]):
        raise ValueError(f"la colonna '{COLONNA_MISURA}' deve essere numerica")


def pipeline_arpa(arpa: pd.DataFrame, percorso_uscita: Path | None = None) -> dict:
    """Pulisce l'estratto ARPA senza modificare ``arpa`` e misura l'effetto.

    Confronta le due politiche per le righe senza misura (scarto e imputazione
    con la mediana della stazione), riporta le statistiche prima e dopo e
    restituisce la tabella pulita con la politica di scarto. Con
    ``percorso_uscita`` scrive inoltre il CSV pulito in UTF-8 senza BOM.
    """
    _verifica_schema_arpa(arpa)
    scarto = scarta_mancanti(arpa)
    imputata = imputa_mediana_per_gruppo(arpa, COLONNA_MISURA, "stazione")
    report = {
        "righe_prima": len(arpa),
        "righe_dopo": len(scarto),
        "righe_rimosse": int(len(arpa) - len(scarto)),
        "mancanti_prima": conteggio_mancanti(arpa[COLONNA_MISURA]),
        "mancanti_dopo_scarto": conteggio_mancanti(scarto[COLONNA_MISURA]),
        "mancanti_dopo_imputazione": conteggio_mancanti(imputata[COLONNA_MISURA]),
        "prima_dopo": tabella_statistiche(
            {
                "prima": arpa[COLONNA_MISURA],
                "scarto": scarto[COLONNA_MISURA],
                "imputazione": imputata[COLONNA_MISURA],
            }
        ).round(2),
    }
    if percorso_uscita is not None:
        esporta_csv(scarto, percorso_uscita)
    return {"pulito": scarto, "imputata": imputata, "report": report}


def main() -> None:
    """Analizza i mancanti, esegue la pipeline ed esporta sul percorso indicato."""
    if len(sys.argv) != 2:
        raise SystemExit(
            "Uso: uv run python pipeline_pulizia_arpa.py <percorso_uscita.csv>"
        )
    arpa = carica_arpa()
    print(f"Forma dell'estratto: {arpa.shape}")
    print("Mancanti per colonna:")
    print(arpa.isna().sum().to_string())
    print("Mancanti per stazione:")
    print(percentuale_mancanti_per_stazione(arpa).to_string(index=False))
    print("Mancanti per stazione e stato:")
    print(riepilogo_mancanti(arpa).to_string(index=False))

    risultato = pipeline_arpa(arpa, Path(sys.argv[1]))
    report = risultato["report"]
    print(
        f"Righe prima: {report['righe_prima']}, dopo lo scarto: {report['righe_dopo']}"
    )
    print(f"Righe rimosse: {report['righe_rimosse']}")
    print(f"Mancanti prima: {report['mancanti_prima']}")
    print(f"Mancanti dopo lo scarto: {report['mancanti_dopo_scarto']}")
    print(f"Mancanti dopo l'imputazione: {report['mancanti_dopo_imputazione']}")
    print("Statistiche prima e dopo:")
    print(report["prima_dopo"].to_string())
    print(f"CSV pulito salvato in {sys.argv[1]}")


if __name__ == "__main__":
    main()

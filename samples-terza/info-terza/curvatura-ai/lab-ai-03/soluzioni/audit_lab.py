"""LAB-AI-03 — Esplorazione, pulizia, quartili e audit visivo di un dataset.

Soluzione di riferimento del laboratorio guidato LAB-AI-03 della Curvatura AI:
una possibile realizzazione completa delle dieci funzioni dello starter
`src/audit_lab.py`, del quale riprende costanti e percorsi; il contratto di ogni
funzione resta nel docstring dello starter. I dieci casi pubblici in
`tests/test_lab_03.py` (LABAI03-01 … LABAI03-10) passano con questo modulo al
posto dello starter, senza modificare `src/`:

    uv run pytest -q -o pythonpath=soluzioni

I due estratti si trovano nella cartella `dataset/` della Curvatura AI:
`arpa_pm10_estratto.csv` (730 righe, 20 valori mancanti in `pm10_ug_m3`, sigla
`NA` legittima nella colonna `stato`) e `student_por_estratto.csv` (649 righe,
separatore `;`, nessun valore mancante).
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

CARTELLA_DATASET = Path(__file__).resolve().parents[2] / "dataset"
PERCORSO_ARPA = CARTELLA_DATASET / "arpa-lombardia-aria" / "arpa_pm10_estratto.csv"
PERCORSO_STUDENTI = (
    CARTELLA_DATASET / "uci-320-student-performance" / "student_por_estratto.csv"
)
COLONNE_ARPA = ("data", "sensore", "stazione", "pm10_ug_m3", "stato")
SENTINELLE = ("unknown", -1)
SOGLIA_PM10 = 50.0
FATTORE_IQR = 1.5
MILANO = "Milano v. Senato"


def carica_arpa(percorso: Path = PERCORSO_ARPA) -> pd.DataFrame:
    return pd.read_csv(
        percorso,
        sep=",",
        encoding="utf-8",
        keep_default_na=False,
        na_values=["NaN"],
    )


def carica_studenti(percorso: Path = PERCORSO_STUDENTI) -> pd.DataFrame:
    return pd.read_csv(percorso, sep=";", encoding="utf-8")


def ispeziona(df: pd.DataFrame) -> dict:
    mancanti = df.isna().sum()
    return {
        "righe": len(df),
        "colonne": len(df.columns),
        "tipi": {colonna: str(dtype) for colonna, dtype in df.dtypes.items()},
        "mancanti": {colonna: int(n) for colonna, n in mancanti.items() if n > 0},
    }


def conta_sentinelle(df: pd.DataFrame, sentinelle: tuple = SENTINELLE) -> int:
    totale = 0
    for colonna in df.columns:
        for sentinella in sentinelle:
            totale += int((df[colonna] == sentinella).sum())
    return totale


def rimuovi_mancanti(df: pd.DataFrame, colonna: str) -> pd.DataFrame:
    return df.dropna(subset=[colonna]).reset_index(drop=True)


def _mediana(ordinati: list[float]) -> float:
    n = len(ordinati)
    centro = n // 2
    if n % 2 == 1:
        return float(ordinati[centro])
    return (ordinati[centro - 1] + ordinati[centro]) / 2


def quartili(valori: list[float]) -> dict[str, float]:
    ordinati = sorted(valori)
    n = len(ordinati)
    if n == 0:
        raise ValueError("la lista è vuota")
    centro = n // 2
    if n % 2 == 1:
        inferiore, superiore = ordinati[: centro + 1], ordinati[centro:]
    else:
        inferiore, superiore = ordinati[:centro], ordinati[centro:]
    return {
        "q1": _mediana(inferiore),
        "mediana": _mediana(ordinati),
        "q3": _mediana(superiore),
    }


def outlier_iqr(valori: list[float], k: float = FATTORE_IQR) -> list[int]:
    q = quartili(valori)
    iqr = q["q3"] - q["q1"]
    sotto, sopra = q["q1"] - k * iqr, q["q3"] + k * iqr
    return [i for i, v in enumerate(valori) if v < sotto or v > sopra]


def istogramma(valori: list[float], k: int) -> dict[str, list[float]]:
    if k < 1 or not valori:
        raise ValueError("k deve essere almeno 1 e la lista non vuota")
    minimo, massimo = min(valori), max(valori)
    ampiezza = (massimo - minimo) / k
    conteggi = [0] * k
    for v in valori:
        if ampiezza == 0:
            indice = 0
        elif v == massimo:
            indice = k - 1
        else:
            indice = int((v - minimo) / ampiezza + 1e-9)
        conteggi[indice] += 1
    estremi = [minimo + ampiezza * i for i in range(k + 1)]
    return {"conteggi": conteggi, "estremi": estremi}


def scheda_audit(
    df: pd.DataFrame, colonne: list[str], soglia_quota: float = 10.0
) -> pd.DataFrame:
    colonne_uscita = ["colonna", "categoria", "righe", "quota_pct"]
    righe = []
    for colonna in colonne:
        for categoria, n in df[colonna].value_counts().items():
            quota = round(n / len(df) * 100, 2)
            if quota < soglia_quota:
                righe.append(
                    {
                        "colonna": colonna,
                        "categoria": categoria,
                        "righe": int(n),
                        "quota_pct": quota,
                    }
                )
    if not righe:
        return pd.DataFrame(columns=colonne_uscita)
    return (
        pd.DataFrame(righe)
        .sort_values(["colonna", "quota_pct"], kind="stable")[colonne_uscita]
        .reset_index(drop=True)
    )


def figura_eda(arpa: pd.DataFrame, percorso_png: Path) -> Path:
    percorso_png = Path(percorso_png)
    percorso_png.parent.mkdir(parents=True, exist_ok=True)
    stazioni = sorted(arpa["stazione"].unique())
    milano = arpa[arpa["stazione"] == MILANO].reset_index(drop=True).copy()
    milano["data"] = pd.to_datetime(milano["data"])

    fig, assi = plt.subplots(1, 3, figsize=(15, 4.5))
    assi[0].hist(
        arpa["pm10_ug_m3"].dropna(), bins=20, color="#0e6b85", edgecolor="white"
    )
    assi[0].set_title("Distribuzione del PM10 giornaliero")
    assi[0].set_xlabel("PM10 (µg/m³)")
    assi[0].set_ylabel("giorni")
    assi[1].boxplot(
        [arpa.loc[arpa["stazione"] == s, "pm10_ug_m3"].dropna() for s in stazioni],
        tick_labels=stazioni,
    )
    assi[1].set_title("PM10 per stazione")
    assi[1].set_xlabel("stazione")
    assi[1].set_ylabel("PM10 (µg/m³)")
    assi[2].plot(
        milano["data"], milano["pm10_ug_m3"], color="#0e6b85", label="Milano v. Senato"
    )
    assi[2].axhline(
        SOGLIA_PM10, color="#c2551f", linestyle="--", label="soglia 50 µg/m³"
    )
    assi[2].set_title("PM10 giornaliero a Milano v. Senato nel 2025")
    assi[2].set_xlabel("data")
    assi[2].set_ylabel("PM10 (µg/m³)")
    assi[2].legend()
    for ax in assi:
        ax.grid(alpha=0.4)
        ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(percorso_png, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return percorso_png

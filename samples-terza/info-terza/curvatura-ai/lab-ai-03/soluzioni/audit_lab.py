"""LAB-AI-03 — Esplorazione, pulizia, quartili e audit visivo di un dataset.

Soluzione di riferimento del laboratorio guidato LAB-AI-03 della Curvatura AI:
una possibile realizzazione completa delle dieci funzioni dello starter
`src/audit_lab.py`, del quale riprende costanti, percorsi e docstring di
contratto. I dieci casi pubblici in `tests/test_lab_03.py` (LABAI03-01 …
LABAI03-10) passano con questo modulo al posto dello starter, senza modificare
`src/`:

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
    """Legge l'estratto ARPA con separatore `,` e codifica UTF-8.

    La lettura deve conservare la sigla `NA` della colonna `stato` come categoria
    e riconoscere come valore mancante soltanto il testo `NaN` della misura.
    Risultato atteso: forma `(730, 5)`, 15 righe con `stato == "NA"` e 20 valori
    mancanti in `pm10_ug_m3`.
    """
    return pd.read_csv(
        percorso,
        sep=",",
        encoding="utf-8",
        keep_default_na=False,
        na_values=["NaN"],
    )


def carica_studenti(percorso: Path = PERCORSO_STUDENTI) -> pd.DataFrame:
    """Legge l'estratto Student Performance con separatore `;` e codifica UTF-8.

    Risultato atteso: forma `(649, 18)`, `G3` di tipo intero, nessun valore
    mancante.
    """
    return pd.read_csv(percorso, sep=";", encoding="utf-8")


def ispeziona(df: pd.DataFrame) -> dict:
    """Riassume forma, tipi e valori mancanti di una tabella.

    Restituisce un dizionario con le chiavi:
    `righe` (intero), `colonne` (intero), `tipi` (dizionario colonna → nome del
    dtype come stringa) e `mancanti` (dizionario colonna → numero di valori
    mancanti, solo per le colonne con almeno un mancante).
    """
    mancanti = df.isna().sum()
    return {
        "righe": len(df),
        "colonne": len(df.columns),
        "tipi": {colonna: str(dtype) for colonna, dtype in df.dtypes.items()},
        "mancanti": {colonna: int(n) for colonna, n in mancanti.items() if n > 0},
    }


def conta_sentinelle(df: pd.DataFrame, sentinelle: tuple = SENTINELLE) -> int:
    """Conta le celle esattamente uguali a una delle sentinelle (testo o numero)."""
    totale = 0
    for colonna in df.columns:
        for sentinella in sentinelle:
            totale += int((df[colonna] == sentinella).sum())
    return totale


def rimuovi_mancanti(df: pd.DataFrame, colonna: str) -> pd.DataFrame:
    """Copia della tabella senza le righe con valore mancante in `colonna`.

    L'indice del risultato è rinumerato da `0`; la tabella ricevuta non cambia.
    """
    return df.dropna(subset=[colonna]).reset_index(drop=True)


def _mediana(ordinati: list[float]) -> float:
    n = len(ordinati)
    centro = n // 2
    if n % 2 == 1:
        return float(ordinati[centro])
    return (ordinati[centro - 1] + ordinati[centro]) / 2


def quartili(valori: list[float]) -> dict[str, float]:
    """Primo quartile, mediana e terzo quartile con le mediane delle due metà.

    Con `n` dispari la mediana entra in entrambe le metà; con `n` pari le metà
    hanno la stessa lunghezza. Lista vuota: sollevare `ValueError`. Chiavi del
    risultato: `q1`, `mediana`, `q3`. Non usare funzioni statistiche di NumPy o
    Pandas: servono `sorted`, indici e mediana.
    """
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
    """Posizioni dei valori minori di Q1 - k·IQR o maggiori di Q3 + k·IQR.

    Lista vuota: sollevare `ValueError`. Una lista con uno, due o tre valori non
    produce valori anomali.
    """
    q = quartili(valori)
    iqr = q["q3"] - q["q1"]
    sotto, sopra = q["q1"] - k * iqr, q["q3"] + k * iqr
    return [i for i, v in enumerate(valori) if v < sotto or v > sopra]


def istogramma(valori: list[float], k: int) -> dict[str, list[float]]:
    """Conteggi in `k` intervalli uniformi fra minimo e massimo.

    Ogni intervallo è chiuso a sinistra e aperto a destra; l'ultimo include anche
    il valore massimo. Chiavi del risultato: `conteggi` (lista di `k` interi) ed
    `estremi` (lista di `k + 1` estremi). `k` minore di 1 o lista vuota:
    sollevare `ValueError`. Se tutti i valori coincidono, vanno nel primo
    intervallo. L'appartenenza si decide confrontando i valori con gli estremi
    restituiti.
    """
    if k < 1 or not valori:
        raise ValueError("k deve essere almeno 1 e la lista non vuota")
    minimo, massimo = min(valori), max(valori)
    estremi = [minimo]
    for i in range(1, k):
        quota = i / k
        if minimo < 0 < massimo:
            estremo = minimo * (1 - quota) + massimo * quota
        else:
            estremo = minimo + (massimo - minimo) * quota
        estremi.append(estremo)
    estremi.append(massimo)
    conteggi = [0] * k
    if minimo == massimo:
        conteggi[0] = len(valori)
    else:
        for valore in valori:
            sinistra, destra = 0, k - 1
            while sinistra < destra:
                centro = (sinistra + destra) // 2
                if valore < estremi[centro + 1]:
                    destra = centro
                else:
                    sinistra = centro + 1
            conteggi[sinistra] += 1
    return {"conteggi": conteggi, "estremi": estremi}


def scheda_audit(
    df: pd.DataFrame, colonne: list[str], soglia_quota: float = 10.0
) -> pd.DataFrame:
    """Categorie sottorappresentate: quota sul totale delle righe sotto `soglia_quota`.

    Restituisce un `DataFrame` con le colonne `colonna`, `categoria`, `righe` e
    `quota_pct` (arrotondata a due decimali), ordinato per colonna e poi per quota
    crescente. Senza categorie sotto soglia restituisce una tabella vuota con le
    quattro colonne.
    """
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
    """Genera la scheda grafica EDA a tre pannelli e la salva in `percorso_png`.

    Pannelli affiancati (`1 × 3`): istogramma del PM10 valido, boxplot del PM10 per
    stazione e serie giornaliera di Milano v. Senato con la soglia di 50 µg/m³.
    Ogni pannello ha titolo, assi con unità di misura e griglia. La funzione usa il
    modello `Figure`/`Axes`, crea la directory di destinazione se manca, salva con
    `fig.savefig(..., dpi=150, bbox_inches="tight")`, chiama `plt.close(fig)` e
    restituisce il percorso del file. Non deve chiamare `plt.show()` né modificare
    la tabella ricevuta.
    """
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

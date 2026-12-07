"""LAB-AI-03 — Esplorazione, pulizia, quartili e audit visivo di un dataset.

Starter da completare. Ogni funzione marcata con `NotImplementedError` va
realizzata seguendo il contratto descritto nel docstring; i test pubblici in
`tests/test_lab_03.py` (casi LABAI03-01 … LABAI03-10) verificano il risultato.

I due estratti si trovano nella cartella `dataset/` della Curvatura AI:
`arpa_pm10_estratto.csv` (730 righe, 20 valori mancanti in `pm10_ug_m3`, sigla
`NA` legittima nella colonna `stato`) e `student_por_estratto.csv` (649 righe,
separatore `;`, nessun valore mancante).
"""

from pathlib import Path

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


def carica_arpa(percorso: Path = PERCORSO_ARPA) -> pd.DataFrame:
    """Legge l'estratto ARPA con separatore `,` e codifica UTF-8.

    La lettura deve conservare la sigla `NA` della colonna `stato` come categoria
    e riconoscere come valore mancante soltanto il testo `NaN` della misura.
    Risultato atteso: forma `(730, 5)`, 15 righe con `stato == "NA"` e 20 valori
    mancanti in `pm10_ug_m3`.
    """
    raise NotImplementedError("Completare carica_arpa: vedere il docstring")


def carica_studenti(percorso: Path = PERCORSO_STUDENTI) -> pd.DataFrame:
    """Legge l'estratto Student Performance con separatore `;` e codifica UTF-8.

    Risultato atteso: forma `(649, 18)`, `G3` di tipo intero, nessun valore
    mancante.
    """
    raise NotImplementedError("Completare carica_studenti: vedere il docstring")


def ispeziona(df: pd.DataFrame) -> dict:
    """Riassume forma, tipi e valori mancanti di una tabella.

    Restituisce un dizionario con le chiavi:
    `righe` (intero), `colonne` (intero), `tipi` (dizionario colonna → nome del
    dtype come stringa) e `mancanti` (dizionario colonna → numero di valori
    mancanti, solo per le colonne con almeno un mancante).
    """
    raise NotImplementedError("Completare ispeziona: vedere il docstring")


def conta_sentinelle(df: pd.DataFrame, sentinelle: tuple = SENTINELLE) -> int:
    """Conta le celle esattamente uguali a una delle sentinelle (testo o numero)."""
    raise NotImplementedError("Completare conta_sentinelle: vedere il docstring")


def rimuovi_mancanti(df: pd.DataFrame, colonna: str) -> pd.DataFrame:
    """Copia della tabella senza le righe con valore mancante in `colonna`.

    L'indice del risultato è rinumerato da `0`; la tabella ricevuta non cambia.
    """
    raise NotImplementedError("Completare rimuovi_mancanti: vedere il docstring")


def quartili(valori: list[float]) -> dict[str, float]:
    """Primo quartile, mediana e terzo quartile con le mediane delle due metà.

    Con `n` dispari la mediana entra in entrambe le metà; con `n` pari le metà
    hanno la stessa lunghezza. Lista vuota: sollevare `ValueError`. Chiavi del
    risultato: `q1`, `mediana`, `q3`. Non usare funzioni statistiche di NumPy o
    Pandas: servono `sorted`, indici e mediana.
    """
    raise NotImplementedError("Completare quartili: vedere il docstring")


def outlier_iqr(valori: list[float], k: float = FATTORE_IQR) -> list[int]:
    """Posizioni dei valori minori di Q1 - k·IQR o maggiori di Q3 + k·IQR.

    Lista vuota: sollevare `ValueError`. Una lista con uno, due o tre valori non
    produce valori anomali.
    """
    raise NotImplementedError("Completare outlier_iqr: vedere il docstring")


def istogramma(valori: list[float], k: int) -> dict[str, list[float]]:
    """Conteggi in `k` intervalli uniformi fra minimo e massimo.

    Ogni intervallo è chiuso a sinistra e aperto a destra; l'ultimo include anche
    il valore massimo. Chiavi del risultato: `conteggi` (lista di `k` interi) ed
    `estremi` (lista di `k + 1` estremi). `k` minore di 1 o lista vuota:
    sollevare `ValueError`. Se tutti i valori coincidono, vanno nel primo
    intervallo. L'appartenenza si decide confrontando i valori con gli estremi
    restituiti.
    """
    raise NotImplementedError("Completare istogramma: vedere il docstring")


def scheda_audit(
    df: pd.DataFrame, colonne: list[str], soglia_quota: float = 10.0
) -> pd.DataFrame:
    """Categorie sottorappresentate: quota sul totale delle righe sotto `soglia_quota`.

    Restituisce un `DataFrame` con le colonne `colonna`, `categoria`, `righe` e
    `quota_pct` (arrotondata a due decimali), ordinato per colonna e poi per quota
    crescente. Senza categorie sotto soglia restituisce una tabella vuota con le
    quattro colonne.
    """
    raise NotImplementedError("Completare scheda_audit: vedere il docstring")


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
    raise NotImplementedError("Completare figura_eda: vedere il docstring")

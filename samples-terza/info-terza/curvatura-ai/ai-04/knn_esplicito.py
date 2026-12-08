"""AI-04 — Classificatore k-NN esplicito e strumenti di valutazione.

Il modulo implementa il procedimento «prima il procedimento esplicito, poi la
libreria»: la distanza euclidea, il classificatore *k-Nearest Neighbors* con
voto di maggioranza e spareggio deterministico, la normalizzazione *min-max*
calcolata soltanto sull'insieme di addestramento, il classificatore banale di
maggioranza, la matrice di confusione binaria e multiclasse e le metriche
*accuracy*, *precision* e *recall*.

Gli estratti del corso si leggono con i percorsi relativi alla cartella
`dataset/` della Curvatura AI; `esperimento_har.py` ne fa uso per riprodurre i
numeri del capitolo.
"""

from pathlib import Path

import numpy as np
import pandas as pd

CARTELLA_DATASET = Path(__file__).resolve().parents[1] / "dataset"
PERCORSO_HAR = CARTELLA_DATASET / "uci-240-har" / "har_feature_estratto.csv"
PERCORSO_BANK = CARTELLA_DATASET / "uci-222-bank-marketing" / "bank_estratto.csv"
PERCORSO_STUDENTI = (
    CARTELLA_DATASET / "uci-320-student-performance" / "student_por_estratto.csv"
)
PERCORSO_ARPA = CARTELLA_DATASET / "arpa-lombardia-aria" / "arpa_pm10_estratto.csv"

NOMI_ATTIVITA = {
    1: "camminata",
    2: "salita scale",
    3: "discesa scale",
    4: "posizione seduta",
    5: "in piedi",
    6: "distesa",
}

FEATURE_HAR = (
    "tBodyAcc-mean()-X",
    "tBodyAcc-mean()-Y",
    "tBodyAcc-mean()-Z",
    "tBodyAcc-std()-X",
    "tBodyAcc-std()-Y",
    "tBodyAcc-std()-Z",
    "tGravityAcc-mean()-X",
    "tGravityAcc-mean()-Y",
    "tGravityAcc-mean()-Z",
    "tGravityAcc-std()-X",
    "tGravityAcc-std()-Y",
    "tGravityAcc-std()-Z",
    "tBodyGyro-mean()-X",
    "tBodyGyro-mean()-Y",
    "tBodyGyro-mean()-Z",
    "tBodyGyro-std()-X",
    "tBodyGyro-std()-Y",
    "tBodyGyro-std()-Z",
)


def carica_har(percorso: Path = PERCORSO_HAR) -> pd.DataFrame:
    """Legge l'estratto delle feature HAR (216 righe, 22 colonne)."""
    return pd.read_csv(percorso, sep=",", encoding="utf-8")


def carica_bank(percorso: Path = PERCORSO_BANK) -> pd.DataFrame:
    """Legge l'estratto Bank Marketing (1500 righe, separatore `;`)."""
    return pd.read_csv(percorso, sep=";", encoding="utf-8")


def carica_studenti(percorso: Path = PERCORSO_STUDENTI) -> pd.DataFrame:
    """Legge l'estratto Student Performance (649 righe, separatore `;`)."""
    return pd.read_csv(percorso, sep=";", encoding="utf-8")


def distanza_euclidea(a: np.ndarray, b: np.ndarray) -> float:
    """Distanza euclidea fra due vettori della stessa lunghezza.

    I due argomenti sono convertiti in `ndarray` a virgola mobile; lunghezze
    diverse sollevano `ValueError`. Il risultato è la radice quadrata della
    somma dei quadrati delle differenze componente per componente.
    """
    u = np.asarray(a, dtype=float)
    v = np.asarray(b, dtype=float)
    if u.shape != v.shape:
        raise ValueError(f"i due vettori hanno lunghezze diverse: {u.size} e {v.size}")
    return float(np.sqrt(np.sum((u - v) ** 2)))


def normalizzazione_minmax(X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Parametri *min-max* di ogni colonna, calcolati sull'insieme ricevuto.

    La funzione restituisce la coppia `(minimi, massimi)`, due vettori con un
    valore per colonna. Una colonna costante ha `massimi == minimi`; il fattore
    di scala vale 1 e la colonna normalizzata vale 0 (vedi
    `applica_normalizzazione`). I parametri si calcolano **solo** sull'insieme
    di addestramento e si applicano poi anche all'insieme di prova.
    """
    matrice = np.asarray(X, dtype=float)
    if matrice.ndim != 2:
        raise ValueError("X deve essere una matrice a due dimensioni")
    return matrice.min(axis=0), matrice.max(axis=0)


def applica_normalizzazione(
    X: np.ndarray, minimi: np.ndarray, massimi: np.ndarray
) -> np.ndarray:
    """Applica i parametri *min-max* già calcolati a una matrice.

    Ogni colonna è trasformata in `(valore - minimo) / (massimo - minimo)`.
    Una colonna con `massimo == minimo` (costante) viene portata a 0 per
    convenzione dichiarata, evitando la divisione per zero. I parametri non
    vengono ricalcolati: per l'insieme di prova valgono quelli del train.
    """
    matrice = np.asarray(X, dtype=float)
    ampiezze = np.asarray(massimi, dtype=float) - np.asarray(minimi, dtype=float)
    fattori = np.where(ampiezze == 0, 1.0, ampiezze)
    normalizzata = (matrice - np.asarray(minimi, dtype=float)) / fattori
    colonne_costanti = ampiezze == 0
    if colonne_costanti.any():
        normalizzata[:, colonne_costanti] = 0.0
    return normalizzata


class ClassificatoreKNN:
    """Classificatore *k-Nearest Neighbors* con voto di maggioranza.

    Il metodo `adatta(X, y)` conserva copie della matrice delle feature e delle
    etichette; il metodo `predici(x)` calcola la distanza euclidea fra `x` e
    ogni esempio di addestramento, ordina gli indici per distanza crescente e, a
    parità di distanza, per indice crescente, seleziona i primi `k` e assegna
    l'etichetta più votata. In caso di parità dei voti vince l'etichetta che
    compare per prima nell'ordine crescente delle etichette di addestramento:
    la regola rende la predizione deterministica.
    """

    def __init__(self, k: int = 3) -> None:
        if k < 1:
            raise ValueError("k deve essere almeno 1")
        self.k = k
        self._X: np.ndarray | None = None
        self._y: np.ndarray | None = None
        self._etichette: np.ndarray | None = None

    def adatta(self, X: np.ndarray, y: np.ndarray | list) -> "ClassificatoreKNN":
        """Conserva i dati di addestramento e l'ordine crescente delle etichette."""
        feature = np.array(X, dtype=float, copy=True)
        if feature.ndim != 2:
            raise ValueError("X deve essere una matrice a due dimensioni")
        etichette = np.array(y, copy=True)
        if len(etichette) != len(feature):
            raise ValueError("X e y devono avere lo stesso numero di righe")
        self._etichette = np.unique(etichette)
        self._X = feature
        self._y = etichette
        return self

    def predici(self, x: np.ndarray) -> np.integer | str:
        """Etichetta del punto `x` per voto di maggioranza dei `k` vicini."""
        if self._X is None or self._y is None or self._etichette is None:
            raise RuntimeError("il classificatore va adattato prima di predire")
        punto = np.asarray(x, dtype=float)
        distanze = np.array(
            [distanza_euclidea(punto, riga) for riga in self._X], dtype=float
        )
        # Ordine deterministico: distanza crescente, poi indice crescente.
        ordine = np.lexsort((np.arange(len(distanze)), distanze))
        vicini = self._y[ordine[: self.k]]
        voti = {etichetta: 0 for etichetta in self._etichette}
        for etichetta in vicini:
            voti[etichetta] += 1
        massimo_voti = max(voti.values())
        per_prima_etichetta = min(
            etichetta for etichetta, n_voti in voti.items() if n_voti == massimo_voti
        )
        return per_prima_etichetta

    def predici_tutti(self, X: np.ndarray) -> np.ndarray:
        """Predizioni per ogni riga della matrice `X`."""
        matrice = np.asarray(X, dtype=float)
        return np.array([self.predici(riga) for riga in matrice])

    def errore(self, X: np.ndarray, y: np.ndarray | list) -> float:
        """Frazione di predizioni sbagliate sulla matrice `X`."""
        y = np.asarray(y)
        predizioni = self.predici_tutti(X)
        return float(np.mean(predizioni != y))


def classificatore_maggioranza(y: np.ndarray | list) -> np.integer | str:
    """Etichetta più frequente dell'insieme ricevuto.

    È il modello banale di riferimento: predice sempre la stessa classe, quella
    più numerosa. In caso di parità vince l'etichetta minore. Restituisce
    l'etichetta come oggetto NumPy (o stringa) senza tipi aggiuntivi.
    """
    etichette = np.asarray(y)
    valori, conteggi = np.unique(etichette, return_counts=True)
    massimo = conteggi.max()
    return min(v for v, n in zip(valori, conteggi, strict=True) if n == massimo)


def matrice_confusione_binaria(
    y_veri: np.ndarray | list, y_predetti: np.ndarray | list, positivo: object
) -> dict[str, int]:
    """Matrice di confusione binaria con la classe positiva dichiarata.

    Restituisce il dizionario con le chiavi `VP` (veri positivi), `VN` (veri
    negativi), `FP` (falsi positivi) e `FN` (falsi negativi). Le etichette
    diverse da `positivo` sono trattate come classe negativa.
    """
    if len(y_veri) != len(y_predetti):
        raise ValueError("y_veri e y_predetti devono avere la stessa lunghezza")
    vp = vn = fp = fn = 0
    for vero, predetto in zip(y_veri, y_predetti, strict=True):
        vero_positivo = vero == positivo
        predetto_positivo = predetto == positivo
        if vero_positivo and predetto_positivo:
            vp += 1
        elif not vero_positivo and not predetto_positivo:
            vn += 1
        elif not vero_positivo and predetto_positivo:
            fp += 1
        else:
            fn += 1
    return {"VP": vp, "VN": vn, "FP": fp, "FN": fn}


def matrice_confusione_multiclasse(
    y_veri: np.ndarray | list, y_predetti: np.ndarray | list, etichette: list
) -> np.ndarray:
    """Matrice di confusione C×C nell'ordine delle etichette ricevute.

    La cella `[i, j]` conta gli esempi veri di classe `etichette[i]` assegnati
    alla classe `etichette[j]`: la diagonale contiene i correcti.
    """
    if len(y_veri) != len(y_predetti):
        raise ValueError("y_veri e y_predetti devono avere la stessa lunghezza")
    indici = {etichetta: posizione for posizione, etichetta in enumerate(etichette)}
    matrice = np.zeros((len(etichette), len(etichette)), dtype=int)
    for vero, predetto in zip(y_veri, y_predetti, strict=True):
        matrice[indici[vero], indici[predetto]] += 1
    return matrice


def metriche_da_matrice(vp: int, vn: int, fp: int, fn: int) -> dict[str, float]:
    """Metriche binarie da una matrice di confusione.

    Restituisce `accuracy`, `precision`, `recall` e `f1`. Un denominatore nullo
    produce il valore convenzionale `0.0`, dichiarato nella pagina del capitolo.
    """
    totale = vp + vn + fp + fn
    accuracy = (vp + vn) / totale if totale else 0.0
    precision = vp / (vp + fp) if (vp + fp) else 0.0
    recall = vp / (vp + fn) if (vp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }

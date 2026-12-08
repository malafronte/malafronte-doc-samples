"""LAB-AI-04 — Soluzione di riferimento di `src/knn_lab.py`.

Realizzazione completa dei contratti descritti nello starter. Si consulta
dopo il tentativo autonomo; la verifica si esegue dalla cartella `lab-ai-04/`
con `uv run pytest -q -o pythonpath=soluzioni` (12 test attesi superati).
"""

from pathlib import Path

import numpy as np
import pandas as pd

CARTELLA_DATASET = Path(__file__).resolve().parents[2] / "dataset"
PERCORSO_HAR = CARTELLA_DATASET / "uci-240-har" / "har_feature_estratto.csv"
PERCORSO_BANK = CARTELLA_DATASET / "uci-222-bank-marketing" / "bank_estratto.csv"

COLONNE_HAR = (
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
SEMINE_SPLIT = 20261207
N_TRAIN_BANK = 1050


def carica_har(percorso: Path = PERCORSO_HAR) -> pd.DataFrame:
    """Legge l'estratto HAR delle feature con separatore `,` e codifica UTF-8."""
    return pd.read_csv(percorso, sep=",", encoding="utf-8")


def carica_bank(percorso: Path = PERCORSO_BANK) -> pd.DataFrame:
    """Legge l'estratto Bank Marketing con separatore `;` e codifica UTF-8."""
    return pd.read_csv(percorso, sep=";", encoding="utf-8")


def separa_per_soggetto(har: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separa le righe secondo la colonna `split` fornita dalla fonte."""
    train = har[har["split"] == "train"]
    test = har[har["split"] == "test"]
    return train, test


def distanza_euclidea(a: np.ndarray, b: np.ndarray) -> float:
    """Distanza euclidea fra due vettori della stessa lunghezza."""
    u = np.asarray(a, dtype=float)
    v = np.asarray(b, dtype=float)
    if u.shape != v.shape:
        raise ValueError(f"i due vettori hanno lunghezze diverse: {u.size} e {v.size}")
    return float(np.sqrt(np.sum((u - v) ** 2)))


def normalizzazione_minmax(X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Parametri min-max per colonna, calcolati soltanto sull'insieme ricevuto."""
    matrice = np.asarray(X, dtype=float)
    if matrice.ndim != 2:
        raise ValueError("X deve essere una matrice a due dimensioni")
    return matrice.min(axis=0), matrice.max(axis=0)


def applica_normalizzazione(
    X: np.ndarray, minimi: np.ndarray, massimi: np.ndarray
) -> np.ndarray:
    """Applica parametri min-max già calcolati a una matrice."""
    matrice = np.asarray(X, dtype=float)
    ampiezze = np.asarray(massimi, dtype=float) - np.asarray(minimi, dtype=float)
    fattori = np.where(ampiezze == 0, 1.0, ampiezze)
    normalizzata = (matrice - np.asarray(minimi, dtype=float)) / fattori
    colonne_costanti = ampiezze == 0
    if colonne_costanti.any():
        normalizzata[:, colonne_costanti] = 0.0
    return normalizzata


def classificatore_maggioranza(y: np.ndarray | list) -> np.integer | str:
    """Etichetta più frequente dell'insieme ricevuto; parità: etichetta minore."""
    etichette = np.asarray(y)
    valori, conteggi = np.unique(etichette, return_counts=True)
    massimo = conteggi.max()
    return min(v for v, n in zip(valori, conteggi, strict=True) if n == massimo)


class ClassificatoreKNN:
    """Classificatore k-Nearest Neighbors con voto di maggioranza deterministico."""

    def __init__(self, k: int = 3) -> None:
        if k < 1:
            raise ValueError("k deve essere almeno 1")
        self.k = k
        self._X: np.ndarray | None = None
        self._y: np.ndarray | None = None
        self._etichette: np.ndarray | None = None

    def adatta(self, X: np.ndarray, y: np.ndarray | list) -> "ClassificatoreKNN":
        """Conserva copie dei dati di addestramento e restituisce il modello."""
        self._X = np.array(X, dtype=float, copy=True)
        if self._X.ndim != 2:
            raise ValueError("X deve essere una matrice a due dimensioni")
        self._y = np.array(y, copy=True)
        if len(self._y) != len(self._X):
            raise ValueError("X e y devono avere lo stesso numero di righe")
        self._etichette = np.unique(self._y)
        return self

    def predici(self, x: np.ndarray) -> np.integer | str:
        """Etichetta del punto `x` per voto di maggioranza dei `k` vicini."""
        if self._X is None or self._y is None or self._etichette is None:
            raise RuntimeError("il classificatore va adattato prima di predire")
        punto = np.asarray(x, dtype=float)
        distanze = np.array(
            [distanza_euclidea(punto, riga) for riga in self._X], dtype=float
        )
        ordine = np.lexsort((np.arange(len(distanze)), distanze))
        vicini = self._y[ordine[: self.k]]
        voti = {etichetta: 0 for etichetta in self._etichette}
        for etichetta in vicini:
            voti[etichetta] += 1
        massimo_voti = max(voti.values())
        return min(
            etichetta for etichetta, n_voti in voti.items() if n_voti == massimo_voti
        )

    def predici_tutti(self, X: np.ndarray) -> np.ndarray:
        """Predizioni per ogni riga della matrice `X`."""
        matrice = np.asarray(X, dtype=float)
        return np.array([self.predici(riga) for riga in matrice])

    def errore(self, X: np.ndarray, y: np.ndarray | list) -> float:
        """Frazione di predizioni sbagliate sulla matrice `X`."""
        y = np.asarray(y)
        predizioni = self.predici_tutti(X)
        return float(np.mean(predizioni != y))


def matrice_confusione_binaria(
    y_veri: np.ndarray | list, y_predetti: np.ndarray | list, positivo: object
) -> dict[str, int]:
    """Matrice di confusione binaria con la classe positiva dichiarata."""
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
    """Matrice di confusione C×C nell'ordine delle etichette ricevute."""
    if len(y_veri) != len(y_predetti):
        raise ValueError("y_veri e y_predetti devono avere la stessa lunghezza")
    indici = {etichetta: posizione for posizione, etichetta in enumerate(etichette)}
    matrice = np.zeros((len(etichette), len(etichette)), dtype=int)
    for vero, predetto in zip(y_veri, y_predetti, strict=True):
        matrice[indici[vero], indici[predetto]] += 1
    return matrice


def metriche_da_matrice(vp: int, vn: int, fp: int, fn: int) -> dict[str, float]:
    """Metriche binarie da una matrice di confusione; denominatore nullo: 0.0."""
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


def split_bank(
    bank: pd.DataFrame, seme: int = SEMINE_SPLIT, n_train: int = N_TRAIN_BANK
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Divide Bank Marketing in train e test con permutazione deterministica."""
    permutazione = np.random.default_rng(seme).permutation(len(bank))
    indici_train = permutazione[:n_train]
    indici_test = permutazione[n_train:]
    return bank.iloc[indici_train], bank.iloc[indici_test]


def valuta_k(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    k: int,
) -> dict[str, float]:
    """Adatta un `ClassificatoreKNN` con il valore `k` e misura i due errori."""
    modello = ClassificatoreKNN(k=k).adatta(X_train, y_train)
    return {
        "errore_train": modello.errore(X_train, y_train),
        "errore_test": modello.errore(X_test, y_test),
    }

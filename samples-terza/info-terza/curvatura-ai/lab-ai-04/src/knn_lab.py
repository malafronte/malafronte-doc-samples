"""LAB-AI-04 — Dal classificatore esplicito k-NN alla matrice di confusione.

Starter da completare. Ogni funzione o metodo marcato con `NotImplementedError`
va realizzato seguendo il contratto descritto nel docstring; i test pubblici in
`tests/test_lab_04.py` (casi LABAI04-01 … LABAI04-12) verificano il risultato.

Gli estratti si trovano nella cartella `dataset/` della Curvatura AI:
`har_feature_estratto.csv` (216 righe, 22 colonne, colonna `split` fornita dalla
fonte e gruppi A, B, C) e `bank_estratto.csv` (1500 righe, separatore `;`,
classi sbilanciate con 169 risposte `yes`).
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
    """Legge l'estratto HAR delle feature con separatore `,` e codifica UTF-8.

    Risultato atteso: forma `(216, 22)`; le colonne `finestra`, `gruppo`,
    `split` e `attivita` accompagnano le 18 feature numeriche in `COLONNE_HAR`.
    """
    raise NotImplementedError("Completare carica_har: vedere il docstring")


def carica_bank(percorso: Path = PERCORSO_BANK) -> pd.DataFrame:
    """Legge l'estratto Bank Marketing con separatore `;` e codifica UTF-8.

    Risultato atteso: forma `(1500, 21)`; la colonna `y` contiene `yes` (169
    righe) e `no` (1331 righe).
    """
    raise NotImplementedError("Completare carica_bank: vedere il docstring")


def separa_per_soggetto(har: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separa le righe secondo la colonna `split` fornita dalla fonte.

    Restituisce la coppia `(train, test)`: il train contiene i gruppi A e B
    (144 righe), il test il gruppo C (72 righe). I due `DataFrame` restituiti
    non condividono alcun gruppo; la tabella ricevuta non viene modificata.
    """
    raise NotImplementedError("Completare separa_per_soggetto: vedere il docstring")


def distanza_euclidea(a: np.ndarray, b: np.ndarray) -> float:
    """Distanza euclidea fra due vettori della stessa lunghezza.

    Restituisce la radice quadrata della somma dei quadrati delle differenze.
    Vettori di lunghezza diversa: sollevare `ValueError`.
    """
    raise NotImplementedError("Completare distanza_euclidea: vedere il docstring")


def normalizzazione_minmax(X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Parametri min-max per colonna, calcolati soltanto sull'insieme ricevuto.

    Restituisce `(minimi, massimi)`, due vettori con un valore per colonna.
    I parametri si calcolano una sola volta, sull'insieme di addestramento.
    """
    raise NotImplementedError("Completare normalizzazione_minmax: vedere il docstring")


def applica_normalizzazione(
    X: np.ndarray, minimi: np.ndarray, massimi: np.ndarray
) -> np.ndarray:
    """Applica parametri min-max già calcolati a una matrice.

    Ogni colonna diventa `(valore - minimo) / (massimo - minimo)`; una colonna
    costante (massimo uguale a minimo) viene portata a `0.0` senza divisione
    per zero. I parametri non vanno ricalcolati: per l'insieme di prova valgono
    quelli del train.
    """
    raise NotImplementedError("Completare applica_normalizzazione: vedere il docstring")


def classificatore_maggioranza(y: np.ndarray | list) -> np.integer | str:
    """Etichetta più frequente dell'insieme ricevuto.

    In caso di parità vince l'etichetta minore. È il modello banale di
    riferimento usato per valutare l'effetto dello sbilanciamento delle classi.
    """
    raise NotImplementedError(
        "Completare classificatore_maggioranza: vedere il docstring"
    )


class ClassificatoreKNN:
    """Classificatore k-Nearest Neighbors con voto di maggioranza.

    `adatta(X, y)` conserva copie della matrice delle feature e delle etichette;
    `predici(x)` calcola la distanza euclidea fra `x` e ogni esempio di
    addestramento, ordina gli indici per distanza crescente e, a parità di
    distanza, per indice crescente, seleziona i primi `k` e assegna l'etichetta
    più votata. In caso di parità dei voti vince l'etichetta che compare per
    prima nell'ordine crescente delle etichette di addestramento: la regola
    rende la predizione deterministica.
    """

    def __init__(self, k: int = 3) -> None:
        if k < 1:
            raise ValueError("k deve essere almeno 1")
        self.k = k
        self._X: np.ndarray | None = None
        self._y: np.ndarray | None = None
        self._etichette: np.ndarray | None = None

    def adatta(self, X: np.ndarray, y: np.ndarray | list) -> "ClassificatoreKNN":
        """Conserva copie dei dati di addestramento e restituisce il modello.

        La matrice `X` ha una riga per esempio e una colonna per feature; `y`
        ha una etichetta per riga. Lunghezze diverse: sollevare `ValueError`.
        """
        raise NotImplementedError("Completare adatta: vedere il docstring")

    def predici(self, x: np.ndarray) -> np.integer | str:
        """Etichetta del punto `x` per voto di maggioranza dei `k` vicini.

        Prima di qualunque predizione il modello deve essere adattato:
        altrimenti sollevare `RuntimeError`.
        """
        raise NotImplementedError("Completare predici: vedere il docstring")

    def predici_tutti(self, X: np.ndarray) -> np.ndarray:
        """Predizioni per ogni riga della matrice `X`."""
        raise NotImplementedError("Completare predici_tutti: vedere il docstring")

    def errore(self, X: np.ndarray, y: np.ndarray | list) -> float:
        """Frazione di predizioni sbagliate sulla matrice `X`."""
        raise NotImplementedError("Completare errore: vedere il docstring")


def matrice_confusione_binaria(
    y_veri: np.ndarray | list, y_predetti: np.ndarray | list, positivo: object
) -> dict[str, int]:
    """Matrice di confusione binaria con la classe positiva dichiarata.

    Restituisce il dizionario con le chiavi `VP` (veri positivi), `VN` (veri
    negativi), `FP` (falsi positivi) e `FN` (falsi negativi); ogni etichetta
    diversa da `positivo` è trattata come classe negativa. Lunghezze diverse:
    sollevare `ValueError`.
    """
    raise NotImplementedError(
        "Completare matrice_confusione_binaria: vedere il docstring"
    )


def matrice_confusione_multiclasse(
    y_veri: np.ndarray | list, y_predetti: np.ndarray | list, etichette: list
) -> np.ndarray:
    """Matrice di confusione C×C nell'ordine delle etichette ricevute.

    La cella `[i, j]` conta gli esempi veri di classe `etichette[i]` assegnati
    alla classe `etichette[j]`: la diagonale contiene le predizioni corrette.
    """
    raise NotImplementedError(
        "Completare matrice_confusione_multiclasse: vedere il docstring"
    )


def metriche_da_matrice(vp: int, vn: int, fp: int, fn: int) -> dict[str, float]:
    """Metriche binarie da una matrice di confusione.

    Restituisce `accuracy` = (VP+VN)/totale, `precision` = VP/(VP+FP),
    `recall` = VP/(VP+FN) e `f1` = 2·precision·recall/(precision+recall).
    Un denominatore nullo produce il valore convenzionale `0.0`.
    """
    raise NotImplementedError("Completare metriche_da_matrice: vedere il docstring")


def split_bank(
    bank: pd.DataFrame, seme: int = SEMINE_SPLIT, n_train: int = N_TRAIN_BANK
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Divide Bank Marketing in train e test con permutazione deterministica.

    La permutazione degli indici usa `np.random.default_rng(seme)`: il train ha
    `n_train` righe (1050) e il test le restanti (450). Restituire la coppia
    `(train, test)`; la tabella ricevuta non viene modificata e con lo stesso
    seme la divisione è identica.
    """
    raise NotImplementedError("Completare split_bank: vedere il docstring")


def valuta_k(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    k: int,
) -> dict[str, float]:
    """Adatta un `ClassificatoreKNN` con il valore `k` e misura i due errori.

    Restituisce `{"errore_train": ..., "errore_test": ...}`: la frazione di
    predizioni sbagliate rispettivamente sugli esempi di addestramento e su
    quelli di prova.
    """
    raise NotImplementedError("Completare valuta_k: vedere il docstring")

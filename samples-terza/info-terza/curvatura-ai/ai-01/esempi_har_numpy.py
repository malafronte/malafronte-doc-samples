"""Modulo, statistiche e prodotto matrice-vettore sulle accelerazioni HAR."""

import csv
from math import sqrt
from pathlib import Path

import numpy as np

PERCORSO_HAR = (
    Path(__file__).resolve().parent.parent
    / "dataset"
    / "uci-240-har"
    / "har_segnali_estratto.csv"
)
ASSI = ("total_acc_x", "total_acc_y", "total_acc_z")


def carica_finestra(finestra: int = 1) -> list[list[float]]:
    """Legge in ordine di campione i tre assi dell'accelerazione totale in g."""
    campioni = []
    with PERCORSO_HAR.open(encoding="utf-8", newline="") as file:
        for record in csv.DictReader(file):
            if int(record["finestra"]) == finestra:
                valori = [float(record[asse]) for asse in ASSI]
                campioni.append((int(record["campione"]), valori))
    if not campioni:
        raise ValueError(f"Finestra HAR assente: {finestra}")
    campioni.sort()
    return [valori for _, valori in campioni]


def moduli_python(misure: list[list[float]]) -> list[float]:
    moduli = []
    for ax, ay, az in misure:
        moduli.append(sqrt(ax**2 + ay**2 + az**2))
    return moduli


def moduli_numpy(misure: np.ndarray) -> np.ndarray:
    return np.sqrt(misure[:, 0] ** 2 + misure[:, 1] ** 2 + misure[:, 2] ** 2)


def statistiche_python(
    misure: list[list[float]], asse: int
) -> tuple[list[float], list[float]]:
    if asse == 0:
        gruppi = [[riga[j] for riga in misure] for j in range(len(misure[0]))]
    elif asse == 1:
        gruppi = misure
    else:
        raise ValueError("Asse atteso: 0 oppure 1")
    medie = []
    deviazioni = []
    for gruppo in gruppi:
        totale = 0.0
        for valore in gruppo:
            totale += valore
        media = totale / len(gruppo)
        quadrati = 0.0
        for valore in gruppo:
            quadrati += (valore - media) ** 2
        medie.append(media)
        deviazioni.append(sqrt(quadrati / len(gruppo)))
    return medie, deviazioni


def statistiche_numpy(misure: np.ndarray, asse: int) -> tuple[np.ndarray, np.ndarray]:
    if asse not in (0, 1):
        raise ValueError("Asse atteso: 0 oppure 1")
    return misure.mean(axis=asse), misure.std(axis=asse)


def prodotto_python(misure: list[list[float]], pesi: list[float]) -> list[float]:
    risultati = []
    for riga in misure:
        totale = 0.0
        for misura, peso in zip(riga, pesi, strict=True):
            totale += misura * peso
        risultati.append(totale)
    return risultati


def prodotto_numpy(misure: np.ndarray, pesi: np.ndarray) -> np.ndarray:
    return misure @ pesi


def main() -> None:
    lista = carica_finestra()
    matrice = np.array(lista, dtype=np.float64)
    pesi = [0.5, 0.3, 0.2]
    print(f"HAR, finestra 1: {matrice.shape}, {matrice.dtype}")
    print("Primi tre moduli in g (Python):", moduli_python(lista)[:3])
    print("Primi tre moduli in g (NumPy):", moduli_numpy(matrice)[:3])
    for asse in (0, 1):
        medie, deviazioni = statistiche_python(lista, asse)
        medie_np, deviazioni_np = statistiche_numpy(matrice, asse)
        print(f"Asse {asse}, medie e deviazioni (Python):", medie[:3], deviazioni[:3])
        print(
            f"Asse {asse}, medie e deviazioni (NumPy):", medie_np[:3], deviazioni_np[:3]
        )
    print("Primi tre prodotti (Python):", prodotto_python(lista, pesi)[:3])
    print("Primi tre prodotti (NumPy):", prodotto_numpy(matrice, np.array(pesi))[:3])


if __name__ == "__main__":
    main()

"""Normalizzazione per stazione sui giorni con due misure PM10 finite."""

import csv
from math import isfinite
from pathlib import Path

import numpy as np

PERCORSO_ARPA = (
    Path(__file__).resolve().parent.parent
    / "dataset"
    / "arpa-lombardia-aria"
    / "arpa_pm10_estratto.csv"
)
SENSORI = ("10320", "6929")


def carica_pm10_allineato() -> tuple[list[str], list[list[float]]]:
    """Ordina le date comuni e conserva soltanto le coppie finite."""
    per_sensore = {sensore: {} for sensore in SENSORI}
    with PERCORSO_ARPA.open(encoding="utf-8", newline="") as file:
        for record in csv.DictReader(file):
            sensore = record["sensore"]
            if sensore in per_sensore:
                per_sensore[sensore][record["data"]] = float(record["pm10_ug_m3"])

    milano = per_sensore["10320"]
    merate = per_sensore["6929"]
    date_valide = []
    misure = []
    for data in sorted(milano.keys() & merate.keys()):
        if isfinite(milano[data]) and isfinite(merate[data]):
            date_valide.append(data)
            misure.append([milano[data], merate[data]])
    return date_valide, misure


def minmax_python(misure: list[list[float]]) -> list[list[float]]:
    """Normalizza una matrice rettangolare non vuota con misure finite."""
    minimi = misure[0].copy()
    massimi = misure[0].copy()
    for riga in misure:
        for colonna, valore in enumerate(riga):
            minimi[colonna] = min(minimi[colonna], valore)
            massimi[colonna] = max(massimi[colonna], valore)

    normalizzate = []
    for riga in misure:
        nuova_riga = []
        for colonna, valore in enumerate(riga):
            ampiezza = massimi[colonna] - minimi[colonna]
            if ampiezza == 0:
                nuova_riga.append(0.0)
            else:
                nuova_riga.append((valore - minimi[colonna]) / ampiezza)
        normalizzate.append(nuova_riga)
    return normalizzate


def minmax_numpy(misure: np.ndarray) -> np.ndarray:
    """Normalizza una matrice rettangolare non vuota con misure finite."""
    minimi = misure.min(axis=0)
    ampiezze = misure.max(axis=0) - minimi
    risultato = np.zeros(misure.shape, dtype=np.float64)
    np.divide(misure - minimi, ampiezze, out=risultato, where=ampiezze != 0)
    return risultato


def main() -> None:
    date, lista = carica_pm10_allineato()
    matrice = np.array(lista, dtype=np.float64)
    valori_python = minmax_python(lista)
    valori_numpy = minmax_numpy(matrice)
    print(f"Giorni con due misure finite: {len(date)}")
    print(f"Prima data comune: {date[0]}, misure PM10: {lista[0]}")
    print("Prima riga normalizzata (Python):", valori_python[0])
    print("Prima riga normalizzata (NumPy):", valori_numpy[0])


if __name__ == "__main__":
    main()

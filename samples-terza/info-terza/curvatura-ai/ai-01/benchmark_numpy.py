"""Confronta media e deviazione standard mobili sul segnale HAR."""

from math import sqrt
from statistics import median
from time import perf_counter

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from esempi_har_numpy import carica_finestra

TAGLIE = (1_000, 10_000, 100_000)
AMPIEZZA = 16
RIPETIZIONI = 5


def controlla_ampiezza(n: int, k: int) -> None:
    if not 1 <= k <= n:
        raise ValueError("L'ampiezza k deve essere compresa fra 1 e n")


def statistiche_mobili_python(
    segnale: list[float], k: int
) -> tuple[list[float], list[float]]:
    controlla_ampiezza(len(segnale), k)
    medie = []
    deviazioni = []
    for inizio in range(len(segnale) - k + 1):
        totale = 0.0
        for indice in range(inizio, inizio + k):
            totale += segnale[indice]
        media = totale / k
        quadrati = 0.0
        for indice in range(inizio, inizio + k):
            quadrati += (segnale[indice] - media) ** 2
        medie.append(media)
        deviazioni.append(sqrt(quadrati / k))
    return medie, deviazioni


def statistiche_mobili_numpy(
    segnale: np.ndarray, k: int
) -> tuple[np.ndarray, np.ndarray]:
    controlla_ampiezza(len(segnale), k)
    finestre = sliding_window_view(segnale, k)
    return finestre.mean(axis=1), finestre.std(axis=1)


def main() -> None:
    asse_x = [riga[0] for riga in carica_finestra()]
    print("n | uscite | mediana Python (ms) | mediana NumPy (ms) | rapporto")
    for n in TAGLIE:
        lista = (asse_x * ((n + len(asse_x) - 1) // len(asse_x)))[:n]
        array = np.array(lista, dtype=np.float64)
        medie_py, std_py = statistiche_mobili_python(lista, AMPIEZZA)
        medie_np, std_np = statistiche_mobili_numpy(array, AMPIEZZA)
        np.testing.assert_allclose(medie_np, medie_py, atol=1e-12)
        np.testing.assert_allclose(std_np, std_py, atol=1e-12)

        tempi_python = []
        tempi_numpy = []
        misure = [
            (statistiche_mobili_python, lista, tempi_python),
            (statistiche_mobili_numpy, array, tempi_numpy),
        ]
        for prova in range(RIPETIZIONI):
            # Alterna l'ordine per ridurre l'effetto della sequenza delle prove.
            for funzione, dati, tempi in misure[:: 1 if prova % 2 == 0 else -1]:
                inizio = perf_counter()
                risultato = funzione(dati, AMPIEZZA)
                fine = perf_counter()
                tempi.append(fine - inizio)
                del risultato

        tempo_python = median(tempi_python)
        tempo_numpy = median(tempi_numpy)
        print(
            f"{n:>6} | {n - AMPIEZZA + 1:>6} | {tempo_python * 1000:>19.3f} | "
            f"{tempo_numpy * 1000:>18.3f} | {tempo_python / tempo_numpy:.2f}"
        )


if __name__ == "__main__":
    main()

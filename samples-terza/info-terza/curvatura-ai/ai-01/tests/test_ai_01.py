import numpy as np
import pytest

from benchmark_numpy import statistiche_mobili_numpy, statistiche_mobili_python
from esempi_har_numpy import (
    carica_finestra,
    moduli_numpy,
    moduli_python,
    prodotto_numpy,
    prodotto_python,
    statistiche_numpy,
    statistiche_python,
)
from normalizzazione_arpa import carica_pm10_allineato, minmax_numpy, minmax_python


def test_moduli_finestra_har():
    misure = carica_finestra()
    matrice = np.array(misure, dtype=np.float64)
    assert matrice.shape == (128, 3)
    assert matrice[0] == pytest.approx([1.387865, -0.3367674, -0.05730443])
    assert moduli_numpy(matrice) == pytest.approx(moduli_python(misure))
    assert moduli_numpy(np.array([[3.0, 4.0, 0.0]])) == pytest.approx([5.0])


@pytest.mark.parametrize(("asse", "forma"), [(0, (3,)), (1, (128,))])
def test_statistiche_assi_har(asse, forma):
    misure = carica_finestra()
    medie, deviazioni = statistiche_python(misure, asse)
    medie_np, deviazioni_np = statistiche_numpy(np.array(misure), asse)
    assert medie_np.shape == deviazioni_np.shape == forma
    assert medie_np == pytest.approx(medie)
    assert deviazioni_np == pytest.approx(deviazioni)


def test_prodotto_matrice_vettore_har():
    misure = carica_finestra()
    pesi = [0.5, 0.3, 0.2]
    proiezione = prodotto_numpy(np.array(misure), np.array(pesi))
    assert proiezione.shape == (128,)
    assert proiezione == pytest.approx(prodotto_python(misure, pesi))
    assert proiezione[0] == pytest.approx(0.581441394)


def test_minmax_dati_arpa():
    date, misure = carica_pm10_allineato()
    dati = np.array(misure)
    assert dati.shape[0] == len(date)
    assert 0 < len(date) < 365
    assert date == sorted(set(date))
    assert np.isfinite(dati).all()
    assert dati[0, 0] == 169
    risultato = minmax_numpy(dati)
    assert risultato == pytest.approx(np.array(minmax_python(misure)))
    assert risultato.min(axis=0) == pytest.approx([0.0, 0.0])
    assert risultato.max(axis=0) == pytest.approx([1.0, 1.0])


@pytest.mark.parametrize(
    ("misure", "atteso"),
    [
        ([[7.0, 20.0], [7.0, 30.0], [7.0, 40.0]], [[0, 0], [0, 0.5], [0, 1]]),
        ([[7.0, 20.0]], [[0, 0]]),
    ],
)
def test_minmax_colonne_costanti(misure, atteso):
    risultato = minmax_numpy(np.array(misure))
    assert risultato == pytest.approx(np.array(atteso))
    assert risultato == pytest.approx(np.array(minmax_python(misure)))


@pytest.mark.parametrize("k", [1, 16, 128])
def test_finestre_mobili_har(k):
    segnale = [riga[0] for riga in carica_finestra()]
    medie, deviazioni = statistiche_mobili_python(segnale, k)
    medie_np, deviazioni_np = statistiche_mobili_numpy(np.array(segnale), k)
    assert medie_np.size == deviazioni_np.size == 128 - k + 1
    assert medie_np == pytest.approx(medie)
    assert deviazioni_np == pytest.approx(deviazioni)
    if k == 1:
        assert medie_np == pytest.approx(segnale)
        assert not deviazioni_np.any()


def test_finestre_mobili_risultato_noto():
    medie, deviazioni = statistiche_mobili_numpy(np.array([1.0, 3.0, 5.0]), 2)
    assert medie == pytest.approx([2.0, 4.0])
    assert deviazioni == pytest.approx([1.0, 1.0])


@pytest.mark.parametrize("k", [0, 4])
def test_finestre_mobili_ampiezza_non_valida(k):
    with pytest.raises(ValueError, match="compresa fra 1 e n"):
        statistiche_mobili_python([1.0, 3.0, 5.0], k)
    with pytest.raises(ValueError, match="compresa fra 1 e n"):
        statistiche_mobili_numpy(np.array([1.0, 3.0, 5.0]), k)

"""Casi pubblici del LAB-AI-04 (LABAI04-01 … LABAI04-12).

Con lo starter incompleto ogni test fallisce con `NotImplementedError`: è
l'esito atteso prima del completamento di `src/knn_lab.py`. Le predizioni del
classificatore sono deterministiche: nessun test dipende dalla casualità, e gli
splits con seme dichiarato sono riproducibili.
"""

import numpy as np
import pandas as pd
import pytest
from sklearn.neighbors import KNeighborsClassifier

from knn_lab import (
    COLONNE_HAR,
    N_TRAIN_BANK,
    ClassificatoreKNN,
    applica_normalizzazione,
    carica_bank,
    carica_har,
    classificatore_maggioranza,
    distanza_euclidea,
    matrice_confusione_binaria,
    matrice_confusione_multiclasse,
    metriche_da_matrice,
    normalizzazione_minmax,
    separa_per_soggetto,
    split_bank,
    valuta_k,
)


def test_labai04_01_caricamento_degli_estratti():
    har = carica_har()
    bank = carica_bank()
    assert har.shape == (216, 22)
    assert bank.shape == (1500, 21)
    assert int((bank["y"] == "yes").sum()) == 169
    assert int((bank["y"] == "no").sum()) == 1331
    assert next(iter(COLONNE_HAR)) == "tBodyAcc-mean()-X"


def test_labai04_02_separazione_per_soggetto():
    har = carica_har()
    istantanea = har.copy()
    train, test = separa_per_soggetto(har)
    assert len(train) == 144 and len(test) == 72
    assert set(train["gruppo"]) == {"A", "B"}
    assert set(test["gruppo"]) == {"C"}
    assert not set(train["gruppo"]) & set(test["gruppo"])
    assert (train["attivita"].value_counts() == 24).all()
    assert (test["attivita"].value_counts() == 12).all()
    pd.testing.assert_frame_equal(har, istantanea)


def test_labai04_03_distanza_euclidea():
    assert distanza_euclidea([0, 0], [3, 4]) == 5.0
    assert distanza_euclidea([2.0], [2.0]) == 0.0
    assert distanza_euclidea(
        np.array([0.0, 0.0]), np.array([1.0, 1.0])
    ) == pytest.approx(np.sqrt(2))
    with pytest.raises(ValueError):
        distanza_euclidea([1.0, 2.0], [1.0, 2.0, 3.0])


def test_labai04_04_normalizzazione_senza_leakage():
    X_train = np.array([[0.0, 10.0], [2.0, 30.0], [4.0, 20.0]])
    minimi, massimi = normalizzazione_minmax(X_train)
    assert minimi.tolist() == [0.0, 10.0]
    assert massimi.tolist() == [4.0, 30.0]
    X_test = np.array([[8.0, 0.0], [2.0, 30.0]])
    normalizzato = applica_normalizzazione(X_test, minimi, massimi)
    assert normalizzato[0].tolist() == [2.0, -0.5]
    assert normalizzato[1].tolist() == [0.5, 1.0]
    X_costante = np.array([[5.0], [5.0]])
    mini_c, massi_c = normalizzazione_minmax(X_costante)
    assert applica_normalizzazione(X_costante, mini_c, massi_c).tolist() == [
        [0.0],
        [0.0],
    ]


def test_labai04_05_adatta_conserva_copie_e_valida():
    X = np.array([[0.0, 0.0], [0.4, 0.1], [10.0, 10.0], [9.6, 9.9]])
    y = np.array([0, 0, 1, 1])
    modello = ClassificatoreKNN(k=3).adatta(X, y)
    X_modificata = X.copy()
    X_modificata[0, 0] = 50.0
    assert modello.predici([0.2, 0.0]) == 0  # la copia conservata non cambia
    assert modello.predici_tutti(X).tolist() == [0, 0, 1, 1]
    assert modello.errore(X, y) == 0.0
    with pytest.raises(ValueError):
        ClassificatoreKNN(k=3).adatta(X, y[:-1])
    with pytest.raises(RuntimeError):
        ClassificatoreKNN(k=3).predici([0.0, 0.0])
    with pytest.raises(ValueError):
        ClassificatoreKNN(k=0)


def test_labai04_06_voto_di_maggioranza_e_spareggio():
    X = np.array(
        [[1.0, 1.0], [1.5, 2.0], [2.0, 1.0], [6.0, 5.0], [7.0, 6.0], [5.5, 6.5]]
    )
    y = np.array([0, 0, 0, 1, 1, 1])
    punto = np.array([4.0, 4.0])
    assert ClassificatoreKNN(k=1).adatta(X, y).predici(punto) == 1
    assert ClassificatoreKNN(k=3).adatta(X, y).predici(punto) == 1
    assert ClassificatoreKNN(k=4).adatta(X, y).predici(punto) == 0  # parità 2-2
    assert ClassificatoreKNN(k=5).adatta(X, y).predici(punto) == 1


def test_labai04_07_classificatore_banale_su_bank():
    bank = carica_bank()
    assert classificatore_maggioranza(bank["y"].tolist()) == "no"
    assert classificatore_maggioranza([1, 1, 2, 2]) == 1
    y = bank["y"].to_numpy()
    predizioni = np.full(len(y), classificatore_maggioranza(y))
    matrice = matrice_confusione_binaria(y, predizioni, positivo="yes")
    assert matrice == {"VP": 0, "VN": 1331, "FP": 0, "FN": 169}
    metriche = metriche_da_matrice(
        matrice["VP"], matrice["VN"], matrice["FP"], matrice["FN"]
    )
    assert metriche["accuracy"] == pytest.approx(0.8873, abs=1e-4)
    assert metriche["precision"] == 0.0
    assert metriche["recall"] == 0.0


def test_labai04_08_matrice_binaria_e_metriche():
    y_veri = ["yes", "no", "yes", "no", "no", "yes"]
    y_predetti = ["yes", "no", "no", "no", "yes", "no"]
    matrice = matrice_confusione_binaria(y_veri, y_predetti, positivo="yes")
    assert matrice == {"VP": 1, "VN": 2, "FP": 1, "FN": 2}
    metriche = metriche_da_matrice(
        matrice["VP"], matrice["VN"], matrice["FP"], matrice["FN"]
    )
    assert metriche["accuracy"] == pytest.approx(0.5)
    assert metriche["precision"] == pytest.approx(0.5)
    assert metriche["recall"] == pytest.approx(1 / 3)
    assert metriche["f1"] == pytest.approx(0.4)
    vuota = metriche_da_matrice(0, 0, 0, 0)
    assert vuota == {"accuracy": 0.0, "precision": 0.0, "recall": 0.0, "f1": 0.0}
    with pytest.raises(ValueError):
        matrice_confusione_binaria(["yes"], ["yes", "no"], positivo="yes")


def test_labai04_09_matrice_multiclasse():
    y_veri = [1, 1, 2, 3, 3, 3]
    y_predetti = [1, 2, 2, 3, 1, 3]
    matrice = matrice_confusione_multiclasse(y_veri, y_predetti, [1, 2, 3])
    assert matrice.tolist() == [[1, 1, 0], [0, 1, 0], [1, 0, 2]]
    assert int(matrice.diagonal().sum()) == 4
    assert int(matrice.sum()) == 6


def test_labai04_10_errore_train_e_test_su_har():
    har = carica_har()
    train, test = separa_per_soggetto(har)
    X_train = train[list(COLONNE_HAR)].to_numpy()
    y_train = train["attivita"].to_numpy()
    X_test = test[list(COLONNE_HAR)].to_numpy()
    y_test = test["attivita"].to_numpy()
    minimi, massimi = normalizzazione_minmax(X_train)
    X_train_n = applica_normalizzazione(X_train, minimi, massimi)
    X_test_n = applica_normalizzazione(X_test, minimi, massimi)
    risultato_1 = valuta_k(X_train_n, y_train, X_test_n, y_test, 1)
    assert risultato_1["errore_train"] == pytest.approx(0.0)
    assert risultato_1["errore_test"] == pytest.approx(0.2917, abs=1e-4)
    risultato_15 = valuta_k(X_train_n, y_train, X_test_n, y_test, 15)
    assert risultato_15["errore_train"] == pytest.approx(0.2361, abs=1e-4)
    assert risultato_15["errore_test"] == pytest.approx(0.3056, abs=1e-4)


def test_labai04_11_equivalenza_con_scikit_learn():
    har = carica_har()
    train, test = separa_per_soggetto(har)
    X_train = train[list(COLONNE_HAR)].to_numpy()
    y_train = train["attivita"].to_numpy()
    X_test = test[list(COLONNE_HAR)].to_numpy()
    y_test = test["attivita"].to_numpy()
    minimi, massimi = normalizzazione_minmax(X_train)
    X_train_n = applica_normalizzazione(X_train, minimi, massimi)
    X_test_n = applica_normalizzazione(X_test, minimi, massimi)
    for k in (3, 7):
        nostro = ClassificatoreKNN(k=k).adatta(X_train_n, y_train)
        p_nostre = nostro.predici_tutti(X_test_n)
        libreria = KNeighborsClassifier(
            n_neighbors=k, metric="euclidean", algorithm="brute"
        )
        libreria.fit(X_train_n, y_train)
        p_libreria = libreria.predict(X_test_n)
        assert float(np.mean(p_nostre == p_libreria)) == 1.0
        assert float(np.mean(p_libreria == y_test)) == pytest.approx(
            nostro.errore(X_test_n, y_test), abs=1e-12
        ) or float(np.mean(p_libreria == y_test)) == pytest.approx(
            1 - nostro.errore(X_test_n, y_test), abs=1e-12
        )


def test_labai04_12_split_bank_deterministico_e_leakage_duration():
    bank = carica_bank()
    istantanea = bank.copy()
    train, test = split_bank(bank)
    pd.testing.assert_frame_equal(bank, istantanea)
    assert len(train) == N_TRAIN_BANK == 1050 and len(test) == 450
    assert not set(train.index) & set(test.index)
    train_2, test_2 = split_bank(bank)
    pd.testing.assert_frame_equal(train, train_2)
    pd.testing.assert_frame_equal(test, test_2)
    y_train = train["y"].to_numpy()
    y_test = test["y"].to_numpy()
    assert int((y_train == "yes").sum()) == 112
    assert int((y_test == "yes").sum()) == 57
    esiti = {}
    for colonne, nome in (
        (["age", "campaign", "pdays"], "senza"),
        (["age", "campaign", "pdays", "duration"], "con"),
    ):
        X_train = train[colonne].to_numpy()
        X_test = test[colonne].to_numpy()
        minimi, massimi = normalizzazione_minmax(X_train)
        modello = ClassificatoreKNN(k=7).adatta(
            applica_normalizzazione(X_train, minimi, massimi), y_train
        )
        predizioni = modello.predici_tutti(
            applica_normalizzazione(X_test, minimi, massimi)
        )
        matrice = matrice_confusione_binaria(y_test, predizioni, positivo="yes")
        esiti[nome] = metriche_da_matrice(
            matrice["VP"], matrice["VN"], matrice["FP"], matrice["FN"]
        )
    assert esiti["senza"]["accuracy"] == pytest.approx(0.8756, abs=1e-4)
    assert esiti["senza"]["recall"] == pytest.approx(0.1404, abs=1e-4)
    assert esiti["con"]["accuracy"] == pytest.approx(0.8867, abs=1e-4)
    assert esiti["con"]["recall"] == pytest.approx(0.2281, abs=1e-4)

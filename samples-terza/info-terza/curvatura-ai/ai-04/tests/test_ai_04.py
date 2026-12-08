"""Suite di verifica del modulo `knn_esplicito` (capitolo AI-04).

I test controllano i contratti delle funzioni su casi sintetici noti, la
separazione per soggetto dell'estratto HAR, l'equivalenza delle predizioni con
`KNeighborsClassifier` di scikit-learn e i casi limite (colonne costanti,
denominatori nulli, matrice vuota).
"""

import numpy as np
import pandas as pd
import pytest
from sklearn.neighbors import KNeighborsClassifier

from knn_esplicito import (
    FEATURE_HAR,
    ClassificatoreKNN,
    applica_normalizzazione,
    carica_bank,
    carica_har,
    carica_studenti,
    classificatore_maggioranza,
    distanza_euclidea,
    matrice_confusione_binaria,
    matrice_confusione_multiclasse,
    metriche_da_matrice,
    normalizzazione_minmax,
)


def test_distanza_euclidea_casi_noti():
    assert distanza_euclidea([0, 0], [3, 4]) == 5.0
    assert distanza_euclidea([1.0], [1.0]) == 0.0
    assert distanza_euclidea([2, -1], [-1, 3]) == 5.0
    con_numpy = distanza_euclidea(np.array([0.0, 0.0, 0.0]), np.array([1.0, 2.0, 2.0]))
    assert con_numpy == 3.0
    with pytest.raises(ValueError):
        distanza_euclidea([1, 2], [1, 2, 3])


def test_normalizzazione_minmax_solo_sul_train():
    X_train = np.array([[0.0, 10.0], [2.0, 30.0], [4.0, 20.0]])
    minimi, massimi = normalizzazione_minmax(X_train)
    assert minimi.tolist() == [0.0, 10.0]
    assert massimi.tolist() == [4.0, 30.0]
    X_test = np.array([[8.0, 0.0], [2.0, 30.0]])
    normalizzato = applica_normalizzazione(X_test, minimi, massimi)
    # Il valore 8 esce dall'intervallo del train: il risultato è maggiore di 1.
    assert normalizzato[0].tolist() == [2.0, -0.5]
    assert normalizzato[1].tolist() == [0.5, 1.0]
    # Colonna costante: fattore 1 e colonna portata a 0.
    X_costante = np.array([[5.0], [5.0]])
    mini_c, massi_c = normalizzazione_minmax(X_costante)
    assert applica_normalizzazione(X_costante, mini_c, massi_c).tolist() == [
        [0.0],
        [0.0],
    ]


def test_classificatore_knn_su_due_gruppi():
    # Due gruppi lineari: i punti vicini a (0, 0) sono di classe 0, a (10, 10) di classe 1.
    X = np.array(
        [[0.0, 0.0], [0.5, 0.2], [0.2, 0.4], [10.0, 10.0], [9.5, 9.8], [9.8, 9.4]]
    )
    y = np.array([0, 0, 0, 1, 1, 1])
    modello = ClassificatoreKNN(k=3).adatta(X, y)
    assert modello.predici([0.3, 0.1]) == 0
    assert modello.predici([9.9, 9.9]) == 1
    assert modello.errore(X, y) == 0.0
    with pytest.raises(RuntimeError):
        ClassificatoreKNN(k=3).predici([0.0, 0.0])
    with pytest.raises(ValueError):
        ClassificatoreKNN(k=0)


def test_adatta_conserva_copie_di_feature_ed_etichette():
    X = np.array([[0.0], [10.0]])
    y = np.array([0, 1])
    modello = ClassificatoreKNN(k=1).adatta(X, y)

    X[0, 0] = 50.0
    assert modello.predici([0.0]) == 0
    y[0] = 1
    assert modello.predici([0.0]) == 0


def test_spareggio_deterministico_del_voto():
    # Con k = 4 e due vicini per classe il voto è 2 a 2: vince l'etichetta minore.
    X = np.array([[0.0, 0.0], [0.1, 0.0], [1.0, 0.0], [1.1, 0.0]])
    y = np.array([1, 1, 0, 0])
    modello = ClassificatoreKNN(k=4).adatta(X, y)
    assert modello.predici([0.55, 0.0]) == 0  # parità 2-2: vince la classe 0
    modello_k1 = ClassificatoreKNN(k=1).adatta(X, y)
    assert modello_k1.predici([0.54, 0.0]) == 1  # il vicino più prossimo è di classe 1


def test_classificatore_maggioranza_e_parita():
    assert classificatore_maggioranza(["no", "no", "yes"]) == "no"
    assert classificatore_maggioranza([1, 1, 2, 2]) == 1  # parità: etichetta minore
    assert classificatore_maggioranza(np.array([3, 3, 3])) == 3


def test_matrice_confusione_binaria_casi_noti():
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
    # Denominatori nulli: il valore convenzionale è 0.0.
    banale = matrice_confusione_binaria(["no", "no"], ["no", "no"], positivo="yes")
    assert banale == {"VP": 0, "VN": 2, "FP": 0, "FN": 0}
    metriche_banali = metriche_da_matrice(0, 2, 0, 0)
    assert metriche_banali["precision"] == 0.0
    assert metriche_banali["recall"] == 0.0
    assert metriche_banali["accuracy"] == 1.0
    with pytest.raises(ValueError):
        matrice_confusione_binaria(["yes"], ["yes", "no"], positivo="yes")


def test_matrice_confusione_multiclasse():
    y_veri = [1, 1, 2, 3, 3, 3]
    y_predetti = [1, 2, 2, 3, 1, 3]
    matrice = matrice_confusione_multiclasse(y_veri, y_predetti, [1, 2, 3])
    assert matrice.tolist() == [[1, 1, 0], [0, 1, 0], [1, 0, 2]]
    assert matrice.diagonal().sum() == 4


def test_estratto_har_split_per_soggetto_disgiunto():
    har = carica_har()
    assert har.shape == (216, 22)
    train = har[har["split"] == "train"]
    test = har[har["split"] == "test"]
    assert set(train["gruppo"]) == {"A", "B"}
    assert set(test["gruppo"]) == {"C"}
    assert len(train) == 144 and len(test) == 72
    assert not set(train["gruppo"]) & set(test["gruppo"])
    assert (train["attivita"].value_counts() == 24).all()
    assert (test["attivita"].value_counts() == 12).all()


def test_estratti_bank_e_studenti():
    bank = carica_bank()
    assert bank.shape == (1500, 21)
    assert int((bank["y"] == "yes").sum()) == 169
    studenti = carica_studenti()
    assert studenti.shape == (649, 18)
    assert int((studenti["G3"] >= 10).sum()) == 549


def test_equivalenza_con_scikit_learn():
    har = carica_har()
    train = har[har["split"] == "train"]
    test = har[har["split"] == "test"]
    X_train = train[list(FEATURE_HAR)].to_numpy()
    y_train = train["attivita"].to_numpy()
    X_test = test[list(FEATURE_HAR)].to_numpy()
    minimi, massimi = normalizzazione_minmax(X_train)
    X_train_n = applica_normalizzazione(X_train, minimi, massimi)
    X_test_n = applica_normalizzazione(X_test, minimi, massimi)
    for k in (1, 3, 7, 25):
        nostro = ClassificatoreKNN(k=k).adatta(X_train_n, y_train)
        p_nostre = nostro.predici_tutti(X_test_n)
        libreria = KNeighborsClassifier(
            n_neighbors=k, metric="euclidean", algorithm="brute"
        )
        libreria.fit(X_train_n, y_train)
        p_libreria = libreria.predict(X_test_n)
        assert float(np.mean(p_nostre == p_libreria)) == 1.0


def test_knn_har_errori_train_test_attesi():
    har = carica_har()
    train = har[har["split"] == "train"]
    test = har[har["split"] == "test"]
    X_train = train[list(FEATURE_HAR)].to_numpy()
    y_train = train["attivita"].to_numpy()
    X_test = test[list(FEATURE_HAR)].to_numpy()
    y_test = test["attivita"].to_numpy()
    minimi, massimi = normalizzazione_minmax(X_train)
    X_train_n = applica_normalizzazione(X_train, minimi, massimi)
    X_test_n = applica_normalizzazione(X_test, minimi, massimi)
    modello1 = ClassificatoreKNN(k=1).adatta(X_train_n, y_train)
    assert modello1.errore(X_train_n, y_train) == pytest.approx(0.0)
    assert modello1.errore(X_test_n, y_test) == pytest.approx(0.2917, abs=1e-4)
    modello25 = ClassificatoreKNN(k=25).adatta(X_train_n, y_train)
    assert modello25.errore(X_train_n, y_train) == pytest.approx(0.2708, abs=1e-4)
    assert modello25.errore(X_test_n, y_test) == pytest.approx(0.3333, abs=1e-4)


def test_metriche_serie_studenti_tabelle_invariate():
    studenti = carica_studenti()
    istantanea = studenti.copy()
    assert studenti["G3"].dtype == "int64"
    pd.testing.assert_frame_equal(studenti, istantanea)
    assert int(studenti["absences"].max()) == 32

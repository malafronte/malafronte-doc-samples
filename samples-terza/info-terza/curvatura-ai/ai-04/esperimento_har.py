"""AI-04 — Esperimenti del capitolo su UCI #240 HAR, Bank Marketing e Student Performance.

Lo script riproduce, in sequenza, i numeri stampati nel capitolo:

1. separazione train/test per soggetto dell'estratto HAR e normalizzazione
   *min-max* calcolata soltanto sul train;
2. errore di addestramento e di prova del classificatore `ClassificatoreKNN`
   per `k` = 1, 3, 7, 15, 25;
3. matrice di confusione multiclasse su test con `k` = 7 e lettura degli errori
   fra attività simili;
4. confronto con `KNeighborsClassifier` di scikit-learn sulle stesse feature;
5. controesempio di *data leakage*: divisione casuale per riga al posto della
   separazione per soggetto;
6. classificatore banale di maggioranza e colonna `duration` su Bank Marketing;
7. previsione della sufficienza in `G3` con e senza i voti `G1`/`G2` su
   Student Performance.

Esecuzione dalla cartella `ai-04`: `uv run python esperimento_har.py`.
"""

import numpy as np
from sklearn.neighbors import KNeighborsClassifier

from knn_esplicito import (
    FEATURE_HAR,
    NOMI_ATTIVITA,
    ClassificatoreKNN,
    applica_normalizzazione,
    carica_bank,
    carica_har,
    carica_studenti,
    classificatore_maggioranza,
    matrice_confusione_binaria,
    matrice_confusione_multiclasse,
    metriche_da_matrice,
    normalizzazione_minmax,
)


def separa_per_soggetto(har):
    """Separa le righe dell'estratto HAR secondo la colonna `split` della fonte."""
    addestramento = har[har["split"] == "train"]
    prova = har[har["split"] == "test"]
    return addestramento, prova


def main() -> None:
    har = carica_har()
    train, test = separa_per_soggetto(har)
    print("== 1. Separazione per soggetto ==")
    print(
        "gruppi in train:", sorted(train["gruppo"].unique()), "-", len(train), "righe"
    )
    print("gruppi in test:", sorted(test["gruppo"].unique()), "-", len(test), "righe")
    X_train = train[list(FEATURE_HAR)].to_numpy()
    y_train = train["attivita"].to_numpy()
    X_test = test[list(FEATURE_HAR)].to_numpy()
    y_test = test["attivita"].to_numpy()

    print("== 2. Errore train e test al variare di k ==")
    minimi, massimi = normalizzazione_minmax(X_train)
    X_train_n = applica_normalizzazione(X_train, minimi, massimi)
    X_test_n = applica_normalizzazione(X_test, minimi, massimi)
    for k in (1, 3, 7, 15, 25):
        modello = ClassificatoreKNN(k=k).adatta(X_train_n, y_train)
        print(
            f"k = {k}: errore train = {modello.errore(X_train_n, y_train):.4f}, "
            f"errore test = {modello.errore(X_test_n, y_test):.4f}"
        )

    print("== 3. Matrice di confusione multiclasse su test, k = 7 ==")
    modello7 = ClassificatoreKNN(k=7).adatta(X_train_n, y_train)
    predizioni = modello7.predici_tutti(X_test_n)
    etichette = list(range(1, 7))
    matrice = matrice_confusione_multiclasse(y_test, predizioni, etichette)
    print("righe = classe vera, colonne = classe predetta; ordine 1..6:")
    print(matrice)
    sbagliate = [
        (int(vero), int(p), NOMI_ATTIVITA[int(vero)], NOMI_ATTIVITA[int(p)])
        for vero, p in zip(y_test, predizioni, strict=True)
        if vero != p
    ]
    print("errori su test:", len(sbagliate))
    for vero, predetto, nome_vero, nome_predetto in sbagliate:
        print(f"  {nome_vero} -> {nome_predetto} ({vero} -> {predetto})")
    print("accuracy su test:", round(float((predizioni == y_test).mean()), 4))

    print("== 4. Confronto con scikit-learn ==")
    for k in (1, 3, 7, 25):
        nostro = ClassificatoreKNN(k=k).adatta(X_train_n, y_train)
        p_nostre = nostro.predici_tutti(X_test_n)
        libreria = KNeighborsClassifier(
            n_neighbors=k, metric="euclidean", algorithm="brute"
        )
        libreria.fit(X_train_n, y_train)
        p_libreria = libreria.predict(X_test_n)
        uguali = float(np.mean(p_nostre == p_libreria))
        print(
            f"k = {k}: predizioni identiche su test = {uguali:.4f}, "
            f"accuracy libreria = {(p_libreria == y_test).mean():.4f}"
        )

    print("== 5. Controesempio: split casuale per riga (leakage per soggetto) ==")
    indici = np.arange(len(har))
    rng = np.random.default_rng(20261207)
    permutazione = rng.permutation(indici)
    n_train = len(train)
    indici_train_casuali = permutazione[:n_train]
    indici_test_casuali = permutazione[n_train:]
    feature_tutte = har[list(FEATURE_HAR)].to_numpy()
    attivita_tutte = har["attivita"].to_numpy()
    X_train_c = feature_tutte[indici_train_casuali]
    y_train_c = attivita_tutte[indici_train_casuali]
    X_test_c = feature_tutte[indici_test_casuali]
    y_test_c = attivita_tutte[indici_test_casuali]
    minimi_c, massimi_c = normalizzazione_minmax(X_train_c)
    X_train_c_n = applica_normalizzazione(X_train_c, minimi_c, massimi_c)
    X_test_c_n = applica_normalizzazione(X_test_c, minimi_c, massimi_c)
    modello_c = ClassificatoreKNN(k=7).adatta(X_train_c_n, y_train_c)
    soggetti_test_c = har["gruppo"].to_numpy()[indici_test_casuali]
    print("soggetti finiti nel test casuale:", sorted(set(soggetti_test_c)))
    print(
        f"k = 7: errore test con split casuale = {modello_c.errore(X_test_c_n, y_test_c):.4f}"
    )
    modello_c1 = ClassificatoreKNN(k=1).adatta(X_train_c_n, y_train_c)
    print(
        f"k = 1: errore test con split casuale = {modello_c1.errore(X_test_c_n, y_test_c):.4f}"
    )

    print("== 6. Bank Marketing: classificatore banale e colonna duration ==")
    bank = carica_bank()
    y = bank["y"].to_numpy()
    etichetta_banale = classificatore_maggioranza(y)
    predizioni_banali = np.full(len(y), etichetta_banale)
    matrice_banale = matrice_confusione_binaria(y, predizioni_banali, positivo="yes")
    metriche_banali = metriche_da_matrice(
        matrice_banale["VP"],
        matrice_banale["VN"],
        matrice_banale["FP"],
        matrice_banale["FN"],
    )
    print("etichetta banale:", etichetta_banale)
    print("matrice banale:", matrice_banale)
    print("metriche banali:", {c: round(v, 4) for c, v in metriche_banali.items()})

    rng_bank = np.random.default_rng(20261207)
    indici_bank = rng_bank.permutation(len(bank))
    n_train_bank = 1050
    train_b = bank.iloc[indici_bank[:n_train_bank]]
    test_b = bank.iloc[indici_bank[n_train_bank:]]
    y_tr_b = train_b["y"].to_numpy()
    y_te_b = test_b["y"].to_numpy()
    print(
        "sì nel train:",
        int((y_tr_b == "yes").sum()),
        "sì nel test:",
        int((y_te_b == "yes").sum()),
        "su",
        len(y_te_b),
    )
    matrice_no = matrice_confusione_binaria(y_te_b, np.full(len(y_te_b), "no"), "yes")
    print(
        "tutto-no sul test:", matrice_no, "accuracy:", round((y_te_b == "no").mean(), 4)
    )
    for colonne, nome in (
        (["age", "campaign", "pdays"], "senza duration"),
        (["age", "campaign", "pdays", "duration"], "con duration"),
        (["duration"], "solo duration"),
    ):
        X_tr = train_b[colonne].to_numpy()
        X_te = test_b[colonne].to_numpy()
        mini, massi = normalizzazione_minmax(X_tr)
        m = ClassificatoreKNN(k=7).adatta(
            applica_normalizzazione(X_tr, mini, massi), y_tr_b
        )
        p = m.predici_tutti(applica_normalizzazione(X_te, mini, massi))
        matri = matrice_confusione_binaria(y_te_b, p, "yes")
        metriche = metriche_da_matrice(
            matri["VP"], matri["VN"], matri["FP"], matri["FN"]
        )
        print(
            f"k-NN {nome}: accuracy = {metriche['accuracy']:.4f}, "
            f"precision = {metriche['precision']:.4f}, "
            f"recall = {metriche['recall']:.4f}"
        )

    print("== 7. Student Performance: G3 sufficiente con e senza G1/G2 ==")
    studenti = carica_studenti()
    rng_stud = np.random.default_rng(20261207)
    perm = rng_stud.permutation(len(studenti))
    n_train_stud = 455
    train_s = studenti.iloc[perm[:n_train_stud]]
    test_s = studenti.iloc[perm[n_train_stud:]]
    obiettivo_tr = (train_s["G3"] >= 10).astype(int).to_numpy()
    obiettivo_te = (test_s["G3"] >= 10).astype(int).to_numpy()
    for colonne, nome in (
        (["G1", "G2"], "con G1 e G2"),
        (["studytime", "failures", "absences", "Medu", "Fedu"], "senza G1 e G2"),
    ):
        X_tr = train_s[colonne].to_numpy()
        X_te = test_s[colonne].to_numpy()
        mini, massi = normalizzazione_minmax(X_tr)
        m = ClassificatoreKNN(k=7).adatta(
            applica_normalizzazione(X_tr, mini, massi), obiettivo_tr
        )
        p = m.predici_tutti(applica_normalizzazione(X_te, mini, massi))
        print(f"k-NN {nome}: accuracy su test = {(p == obiettivo_te).mean():.4f}")
    print(
        "sufficienze in G3 su test:", int(obiettivo_te.sum()), "su", len(obiettivo_te)
    )


if __name__ == "__main__":
    main()

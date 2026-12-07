"""Verifiche del modulo `eda_matplotlib.py`: casi sintetici, dati reali e casi limite.

I grafici si generano senza finestre: il backend `Agg` viene selezionato prima
di importare `pyplot`, come in uno script batch.
"""

from io import BytesIO
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from eda_matplotlib import (
    MERATE,
    MILANO,
    carica_arpa,
    carica_bank,
    carica_har,
    carica_studenti,
    figura_barre,
    figura_boxplot,
    figura_dispersione,
    figura_istogramma,
    figura_linea,
    finestra_har,
    istogramma,
    limiti_iqr,
    mediana,
    outlier_iqr,
    quartili,
    riepilogo_iqr_gruppi,
    salva_figura,
    scheda_eda,
    serie_stazione,
)
from grafici_fuorvianti import (
    corretto_asse_da_zero,
    corretto_scale_condivise,
    fuorviante_asse_troncato,
    fuorviante_scale_disomogenee,
    istogramma_con_intervalli,
    medie_mensili,
)


@pytest.fixture(autouse=True)
def _chiudi_figure():
    yield
    plt.close("all")


# --- Caricamento degli estratti ---


def test_carica_studenti_forma_e_tipi():
    studenti = carica_studenti()
    assert studenti.shape == (649, 18)
    assert studenti["G3"].dtype == "int64" and studenti["school"].dtype == "str"
    assert int(studenti.isna().to_numpy().sum()) == 0


def test_carica_arpa_conserva_la_sigla_na():
    arpa = carica_arpa()
    assert arpa.shape == (730, 5)
    assert int((arpa["stato"] == "NA").sum()) == 15
    assert int(arpa["pm10_ug_m3"].isna().sum()) == 20


def test_carica_har_e_finestra():
    segnali = carica_har()
    assert segnali.shape == (2304, 12)
    camminata = finestra_har(segnali, 1)
    assert len(camminata) == 128 and camminata["campione"].tolist() == list(range(128))
    assert camminata["tempo_s"].iloc[-1] == pytest.approx(2.54)
    assert camminata["finestra"].unique().tolist() == [1]


def test_serie_stazione_ordinate_per_data():
    milano = serie_stazione(carica_arpa(), MILANO)
    assert len(milano) == 365 and milano.index.tolist() == list(range(365))
    assert milano["data"].is_monotonic_increasing
    assert str(milano["data"].iloc[0].date()) == "2025-01-01"


# --- Quartili e regola IQR ---


def test_mediana_pari_dispari_e_vuota():
    assert mediana([3, 1, 2]) == 2
    assert mediana([4, 1, 3, 2]) == 2.5
    with pytest.raises(ValueError, match="vuota"):
        mediana([])


def test_quartili_sintetici():
    assert quartili([1, 2, 3, 4, 5]) == {"q1": 2, "mediana": 3, "q3": 4}
    assert quartili([1, 2, 3, 4]) == {"q1": 1.5, "mediana": 2.5, "q3": 3.5}
    assert quartili([7]) == {"q1": 7, "mediana": 7, "q3": 7}
    with pytest.raises(ValueError, match="vuota"):
        quartili([])


def test_quartili_coincidono_con_numpy_con_n_dispari():
    valori = [3, 7, 8, 5, 12, 14, 21, 13, 18]
    q = quartili(valori)
    attesi = np.percentile(valori, [25, 50, 75])
    assert [q["q1"], q["mediana"], q["q3"]] == pytest.approx(attesi.tolist())


def test_limiti_e_outlier_su_assenze_reali():
    assenze = carica_studenti()["absences"].tolist()
    limiti = limiti_iqr(assenze)
    assert limiti == {
        "q1": 0,
        "mediana": 2,
        "q3": 6,
        "iqr": 6,
        "limite_inferiore": -9,
        "limite_superiore": 15,
    }
    indici = outlier_iqr(assenze)
    assert len(indici) == 21
    valori = sorted(assenze[i] for i in indici)
    assert valori[0] == 16 and valori[-1] == 32
    assert valori.count(16) == 10 and valori.count(18) == 3
    assert all(v > 15 for v in valori)


def test_outlier_con_fattore_diverso():
    pm10 = serie_stazione(carica_arpa(), MILANO)["pm10_ug_m3"].dropna().tolist()
    assert len(outlier_iqr(pm10, 1.5)) == 9
    assert len(outlier_iqr(pm10, 3.0)) == 3


def test_lista_corta_non_produce_anomali():
    assert outlier_iqr([5]) == []
    assert outlier_iqr([1, 2]) == []
    assert outlier_iqr([1, 2, 3]) == []


def test_riepilogo_iqr_per_tempo_di_studio():
    tabella = riepilogo_iqr_gruppi(carica_studenti(), "studytime", "G3").set_index(
        "studytime"
    )
    assert tabella["righe"].to_dict() == {1: 212, 2: 305, 3: 97, 4: 35}
    assert tabella["mediana"].to_dict() == {1: 11, 2: 12, 3: 13, 4: 13}
    assert tabella["anomali"].to_dict() == {1: 10, 2: 8, 3: 0, 4: 0}


# --- Istogramma per intervalli ---


def test_istogramma_conserva_il_totale_e_include_il_massimo():
    risultato = istogramma([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5)
    assert risultato["conteggi"] == [2, 2, 2, 2, 2]
    assert sum(risultato["conteggi"]) == 10
    assert risultato["estremi"] == pytest.approx([1, 2.8, 4.6, 6.4, 8.2, 10])
    assert sum(risultato["frequenze_relative"]) == pytest.approx(1.0)
    singolo = istogramma([0, 0, 0], 4)
    assert singolo["conteggi"] == [3, 0, 0, 0]
    assert istogramma([0, 20], 4)["conteggi"] == [1, 0, 0, 1]
    with pytest.raises(ValueError):
        istogramma([1, 2], 0)
    with pytest.raises(ValueError):
        istogramma([], 3)


def test_istogramma_coincide_con_numpy_histogram():
    assenze = carica_studenti()["absences"].tolist()
    conteggi, estremi = np.histogram(assenze, bins=5, range=(0, 32))
    esplicito = istogramma([float(v) for v in assenze], 5)
    # Senza `range` NumPy usa minimo e massimo dei dati: 0 e 32 coincidono.
    assert esplicito["conteggi"] == conteggi.tolist() == [527, 90, 24, 5, 3]
    assert esplicito["estremi"] == pytest.approx(estremi.tolist())


def test_istogramma_sugli_estremi_in_virgola_mobile():
    decimi = [i / 10 for i in range(11)]
    esplicito = istogramma(decimi, 10)
    assert esplicito["estremi"] == decimi
    assert esplicito["conteggi"] == [1] * 9 + [2]
    assert np.histogram(decimi, bins=10)[0].tolist() != [1] * 9 + [2]
    assert istogramma([0.5, 0.5, 0.25, 0.75], 4)["conteggi"] == [1, 0, 2, 1]
    assert istogramma([0, 0.4999999999, 1], 2)["conteggi"] == [2, 1]
    assert istogramma([0, 0.9999999999, 1], 2)["conteggi"] == [1, 2]
    assert istogramma([0, 0.9], 3)["estremi"][-1] == 0.9


# --- Grafici senza finestre ---


def test_figure_non_vuote_e_chiuse():
    assenze = carica_studenti()["absences"]
    figure = [
        figura_istogramma(assenze, bins=5),
        figura_barre(["a", "b"], [3.0, 5.0]),
        figura_barre(["a", "b"], [3.0, 5.0], orizzontale=True),
        figura_linea([0, 1, 2], [2, 3, 5], soglia=4, etichetta="serie"),
        figura_dispersione([1, 2, 3], [3, 2, 5]),
        figura_boxplot([[1, 2, 3, 4], [2, 3, 4, 8]], ["x", "y"]),
    ]
    for fig in figure:
        assert len(fig.axes) == 1 and fig.axes[0].has_data()
    assert len(plt.get_fignums()) == len(figure)
    plt.close("all")


def test_salva_figura_scrive_file_e_chiude(tmp_path: Path):
    fig = figura_linea([0, 1, 2], [2, 3, 5])
    assert fig.axes[0].lines[0].get_ydata().tolist() == [2, 3, 5]
    atteso = BytesIO()
    fig.savefig(atteso, format="png", dpi=150, bbox_inches="tight")
    uscita = salva_figura(fig, tmp_path / "grafici" / "linea.png")
    assert uscita.read_bytes() == atteso.getvalue()
    assert plt.get_fignums() == []
    fig = figura_barre(["a"], [1.0])
    fig.axes[0].patches[0].set_gid("barra-a")
    svg = salva_figura(fig, tmp_path / "barre.svg")
    contenuto = svg.read_text(encoding="utf-8")
    assert "<svg" in contenuto and 'id="barra-a"' in contenuto
    assert plt.get_fignums() == []


def test_le_funzioni_di_grafico_non_modificano_i_dati():
    studenti = carica_studenti()
    prima = studenti.copy()
    figura_boxplot(
        [studenti.loc[studenti["studytime"] == k, "G3"] for k in (1, 2)], ["1", "2"]
    )
    plt.close("all")
    pd.testing.assert_frame_equal(studenti, prima)


def test_scheda_eda_report_e_file(tmp_path: Path):
    studenti, arpa = carica_studenti(), carica_arpa()
    istantanee = studenti.copy(), arpa.copy()
    uscita = tmp_path / "scheda.png"
    report = scheda_eda(studenti, arpa, uscita)
    assert uscita.exists() and plt.get_fignums() == []
    assert (
        report["assenze"]["limite_superiore"] == 15
        and len(report["anomali_assenze"]) == 21
    )
    assert report["superamenti_milano"] == 31 and report["mancanti_milano"] == 14
    pd.testing.assert_frame_equal(studenti, istantanee[0])
    pd.testing.assert_frame_equal(arpa, istantanee[1])
    tabella = report["g3_per_studytime"]
    assert tabella.loc[tabella["studytime"] == 3, "mediana"].iloc[0] == 13
    # Senza percorso la funzione non scrive nulla e restituisce lo stesso report.
    report2 = scheda_eda(studenti, arpa)
    assert report2["superamenti_milano"] == 31 and plt.get_fignums() == []


def test_merate_ha_nove_valori_anomali():
    merate = serie_stazione(carica_arpa(), MERATE)["pm10_ug_m3"].dropna().tolist()
    limiti = limiti_iqr(merate)
    assert (limiti["q1"], limiti["mediana"], limiti["q3"], limiti["iqr"]) == (
        13,
        20,
        34,
        21,
    )
    assert len(outlier_iqr(merate)) == 9


def test_bank_contatti_per_tipo():
    bank = carica_bank()
    conteggi = bank["contact"].value_counts()
    assert conteggi.to_dict() == {"cellular": 988, "telephone": 512}


# --- Controesempi del modulo `grafici_fuorvianti` ---


def test_asse_troncato_amplifica_il_rapporto_tra_le_barre():
    categorie, valori = ["cellulare", "telefono"], [988, 512]
    fig = fuorviante_asse_troncato(categorie, valori, ylim=(400, 1000))
    assert fig.axes[0].get_ylim() == (400.0, 1000.0)
    # Altezza visiva con l'asse troncato contro altezza reale.
    assert (988 - 400) / (512 - 400) == pytest.approx(5.25)
    assert 988 / 512 == pytest.approx(1.93, abs=0.01)
    fig_corretto = corretto_asse_da_zero(categorie, valori)
    assert fig_corretto.axes[0].get_ylim()[0] == 0


def test_scale_indipendenti_e_condivise():
    centri, milano = medie_mensili(MILANO)
    _, merate = medie_mensili(MERATE)
    assert milano.round(1).tolist() == [
        39.9,
        43.0,
        27.3,
        20.7,
        16.6,
        26.2,
        17.0,
        20.0,
        21.0,
        33.2,
        34.1,
        35.5,
    ]
    assert centri.tolist() == [15, 46, 74, 105, 135, 166, 196, 227, 258, 288, 319, 349]
    indipendenti = fuorviante_scale_disomogenee(centri, milano, merate)
    assert indipendenti.axes[0].get_ylim() != indipendenti.axes[1].get_ylim()
    condivise = corretto_scale_condivise(centri, milano, merate)
    assert condivise.axes[0].get_ylim() == condivise.axes[1].get_ylim()


def test_istogramma_con_intervalli():
    assenze = carica_studenti()["absences"]
    fig = istogramma_con_intervalli(assenze, 5, (0, 33), "cinque intervalli")
    assert fig.axes[0].patches[0].get_height() == 527


def test_commento_critico_della_scheda(tmp_path: Path):
    import scheda_eda as scheda_cli

    assert scheda_cli.main([]) == 1
    report = scheda_eda(carica_studenti(), carica_arpa(), tmp_path / "scheda.png")
    commento = scheda_cli.commento_critico(report)
    assert (
        "IQR = 6" in commento and "21 studenti" in commento and "10 con 16" in commento
    )
    assert "31 giorni sopra 50" in commento and "14 giorni senza misura" in commento

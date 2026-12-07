"""Casi pubblici del LAB-AI-03 (LABAI03-01 … LABAI03-10).

I test si eseguono con il backend non interattivo `Agg`, come in uno script
batch. Con lo starter incompleto ogni test fallisce con `NotImplementedError`:
è l'esito atteso prima del completamento di `src/audit_lab.py`.
"""

import struct
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from audit_lab import (
    FATTORE_IQR,
    PERCORSO_ARPA,
    PERCORSO_STUDENTI,
    SOGLIA_PM10,
    carica_arpa,
    carica_studenti,
    conta_sentinelle,
    figura_eda,
    ispeziona,
    istogramma,
    outlier_iqr,
    quartili,
    rimuovi_mancanti,
    scheda_audit,
)


@pytest.fixture(autouse=True)
def _chiudi_figure():
    yield
    plt.close("all")


def test_labai03_01_caricamento_degli_estratti():
    arpa, studenti = carica_arpa(), carica_studenti()
    assert arpa.shape == (730, 5) and studenti.shape == (649, 18)
    assert int((arpa["stato"] == "NA").sum()) == 15
    assert int(arpa["pm10_ug_m3"].isna().sum()) == 20
    assert studenti["G3"].dtype == "int64"
    assert int(studenti.isna().to_numpy().sum()) == 0
    assert PERCORSO_ARPA.exists() and PERCORSO_STUDENTI.exists()


def test_labai03_02_ispezione_e_sentinelle():
    ispettato = ispeziona(carica_arpa())
    assert ispettato["righe"] == 730 and ispettato["colonne"] == 5
    assert ispettato["mancanti"] == {"pm10_ug_m3": 20}
    assert ispettato["tipi"]["pm10_ug_m3"] == "float64"
    assert ispettato["tipi"]["stato"] == "str"
    sintetica = pd.DataFrame({"job": ["admin.", "unknown"], "pdays": [-1, 3]})
    assert conta_sentinelle(sintetica) == 2
    assert conta_sentinelle(carica_arpa()) == 0
    assert conta_sentinelle(carica_studenti()) == 0


def test_labai03_03_rimozione_dei_mancanti():
    arpa = carica_arpa()
    istantanea = arpa.copy()
    pulita = rimuovi_mancanti(arpa, "pm10_ug_m3")
    assert len(pulita) == 710 and pulita.index.tolist() == list(range(710))
    assert int(pulita["pm10_ug_m3"].isna().sum()) == 0
    pd.testing.assert_frame_equal(arpa, istantanea)


def test_labai03_04_quartili_espliciti():
    assert quartili([1, 2, 3, 4, 5]) == {"q1": 2, "mediana": 3, "q3": 4}
    assert quartili([4, 1, 3, 2]) == {"q1": 1.5, "mediana": 2.5, "q3": 3.5}
    assenze = carica_studenti()["absences"].tolist()
    assert quartili(assenze) == {"q1": 0, "mediana": 2, "q3": 6}
    with pytest.raises(ValueError):
        quartili([])


def test_labai03_05_valori_anomali_con_la_regola_iqr():
    assenze = carica_studenti()["absences"].tolist()
    anomali = outlier_iqr(assenze)
    assert len(anomali) == 21 and FATTORE_IQR == 1.5
    assert all(assenze[i] > 15 for i in anomali)
    assert sorted(assenze[i] for i in anomali)[:3] == [16, 16, 16]
    assert (
        outlier_iqr([5]) == []
        and outlier_iqr([1, 2]) == []
        and outlier_iqr([1, 2, 3]) == []
    )
    with pytest.raises(ValueError):
        outlier_iqr([])


def test_labai03_06_istogramma_per_intervalli():
    risultato = istogramma([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5)
    assert risultato["conteggi"] == [2, 2, 2, 2, 2]
    assert sum(risultato["conteggi"]) == 10
    assert risultato["estremi"] == pytest.approx([1, 2.8, 4.6, 6.4, 8.2, 10])
    assert istogramma([0, 0, 0], 4)["conteggi"] == [3, 0, 0, 0]
    assert istogramma([0, 20], 4)["conteggi"] == [1, 0, 0, 1]
    assert istogramma([0, 0.4999999999, 1], 2)["conteggi"] == [2, 1]
    assert istogramma([0, 0.9999999999, 1], 2)["conteggi"] == [1, 2]
    assert istogramma([0, 0.9], 3)["estremi"][-1] == 0.9
    assenze = [float(v) for v in carica_studenti()["absences"]]
    assert istogramma(assenze, 5)["conteggi"] == [527, 90, 24, 5, 3]
    with pytest.raises(ValueError):
        istogramma([1, 2], 0)
    with pytest.raises(ValueError):
        istogramma([], 3)


def test_labai03_07_scheda_di_audit():
    tabella = scheda_audit(carica_studenti(), ["school", "studytime", "Medu"])
    assert list(tabella.columns) == ["colonna", "categoria", "righe", "quota_pct"]
    assert set(zip(tabella["colonna"], tabella["categoria"])) == {
        ("studytime", 4),
        ("Medu", 0),
    }
    riga = tabella.query("colonna == 'studytime'").iloc[0]
    assert riga["righe"] == 35 and riga["quota_pct"] == 5.39
    vuota = scheda_audit(carica_studenti(), ["school"], soglia_quota=5.0)
    assert vuota.empty and list(vuota.columns) == [
        "colonna",
        "categoria",
        "righe",
        "quota_pct",
    ]


def _dimensioni_png(percorso: Path) -> tuple[int, int]:
    """Legge larghezza e altezza dal blocco IHDR di un file PNG."""
    intestazione = percorso.read_bytes()[:24]
    assert intestazione[:8] == b"\x89PNG\r\n\x1a\n", "il file non è un PNG"
    return struct.unpack(">II", intestazione[16:24])


def test_labai03_08_scheda_grafica_salvata_senza_finestre(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        plt,
        "show",
        lambda *a, **k: pytest.fail("figura_eda non deve chiamare plt.show()"),
    )
    uscita = tmp_path / "grafici" / "scheda_eda.png"
    risultato = figura_eda(carica_arpa(), uscita)
    assert risultato == uscita and uscita.exists()
    assert plt.get_fignums() == []


def test_labai03_09_dimensioni_e_non_vuotezza_della_scheda(tmp_path: Path):
    uscita = tmp_path / "scheda.png"
    figura_eda(carica_arpa(), uscita)
    larghezza, altezza = _dimensioni_png(uscita)
    assert larghezza >= 1500 and altezza >= 300
    assert uscita.stat().st_size > 20_000


def test_labai03_10_le_funzioni_non_modificano_le_tabelle(tmp_path: Path):
    arpa, studenti = carica_arpa(), carica_studenti()
    copia_arpa, copia_studenti = arpa.copy(), studenti.copy()
    rimuovi_mancanti(arpa, "pm10_ug_m3")
    scheda_audit(studenti, ["school", "studytime"])
    outlier_iqr(studenti["absences"].tolist())
    figura_eda(arpa, tmp_path / "scheda.png")
    pd.testing.assert_frame_equal(arpa, copia_arpa)
    pd.testing.assert_frame_equal(studenti, copia_studenti)
    assert SOGLIA_PM10 == 50.0

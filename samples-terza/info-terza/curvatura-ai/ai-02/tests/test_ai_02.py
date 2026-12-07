"""Test dei sorgenti AI-02: casi sintetici noti, dati reali e casi limite.

I test seguono l'ambiente bloccato da ``uv.lock``. Il test che dipende dal
comportamento di Pandas 3 (Copy-on-Write sempre attivo) viene saltato con
le versioni precedenti.
"""

import json

import numpy as np
import pandas as pd
import pytest

import audit_dataset
from audit_dataset import (
    SCHEMA_ARPA,
    SCHEMA_BANK,
    audit_arpa,
    audit_bank,
    audit_sottogruppi,
    bilanciamento_target,
    completezza_per_colonna,
    completezza_per_sottogruppo,
    confronta_strategie,
    deduplica,
    gruppi_poco_numerosi,
    normalizza_testo,
    pipeline_integrata,
    rappresentativita_sottogruppi,
    rischi_bias_bank,
    valida_dominio,
    valida_schema,
)
from esempi_student_bank import (
    PERCORSO_STUDENTI,
    aggiungi_media_periodi,
    carica_bank,
    carica_record_studenti,
    carica_studenti,
    conta_unknown,
    fascia_eta,
    filtrati_dataframe,
    filtrati_lista,
    frequenze_scuola_lista,
    media_voto_lista,
    ricodifica_pdays,
    ricodifica_unknown,
    tasso_adesione_per,
)
from pipeline_pulizia_arpa import (
    COLONNE_ARPA,
    PERCORSO_ARPA,
    aggiungi_superamento,
    carica_arpa,
    esporta_csv,
    esporta_json,
    imputa_mediana_per_gruppo,
    percentuale_mancanti_per_stazione,
    pipeline_arpa,
    riepilogo_mancanti,
    scarta_mancanti,
    statistiche,
    tabella_statistiche,
)

PANDAS_3 = int(pd.__version__.split(".")[0]) >= 3
BOM_UTF8 = b"\xef\xbb\xbf"
MILANO = "Milano v. Senato"
MERATE = "Merate v. Madonna di Loreto"


@pytest.fixture(scope="module")
def record():
    return carica_record_studenti()


@pytest.fixture(scope="module")
def studenti():
    return carica_studenti()


@pytest.fixture(scope="module")
def bank():
    return carica_bank()


@pytest.fixture(scope="module")
def arpa():
    return carica_arpa()


# --- Dalla lista di dizionari al DataFrame ---


def test_stessa_domanda_a_lista_e_dataframe(record, studenti):
    assert len(record) == 649 and len(record[0]) == 18
    attese = {"GP": 423, "MS": 226}
    assert frequenze_scuola_lista(record) == attese
    assert studenti["school"].value_counts().to_dict() == attese
    assert media_voto_lista(record, "G3") == pytest.approx(studenti["G3"].mean())
    assert len(filtrati_lista(record, 3, 5)) == 108
    assert len(filtrati_dataframe(studenti, 3, 5)) == 108


def test_dataframe_da_record_ha_solo_colonne_testuali(record):
    da_record = pd.DataFrame(record)
    assert da_record.shape == (649, 18)
    assert all(
        pd.api.types.is_string_dtype(da_record[colonna]) for colonna in da_record
    )
    with pytest.raises(TypeError, match="mean"):
        da_record["G3"].mean()
    assert da_record["G3"].astype("int64").dtype == np.dtype("int64")


def test_schema_studenti(studenti):
    assert studenti.shape == (649, 18)
    numeriche = ["Medu", "Fedu", "studytime", "failures", "absences", "G1", "G2", "G3"]
    for colonna in numeriche:
        assert studenti[colonna].dtype == np.dtype("int64"), colonna
    assert int(studenti.isna().to_numpy().sum()) == 0
    assert studenti["address"].value_counts().to_dict() == {"U": 452, "R": 197}
    assert (studenti["absences"].min(), studenti["absences"].max()) == (0, 32)
    for colonna in ("G1", "G2", "G3"):
        assert (studenti[colonna].min(), studenti[colonna].max()) == (0, 19)


def test_separatore_errato_produce_una_sola_colonna():
    sbagliato = pd.read_csv(PERCORSO_STUDENTI, encoding="utf-8")
    assert sbagliato.shape == (649, 1)
    assert ";" in sbagliato.columns[0]
    assert (
        sbagliato.iloc[0, 0] == "GP;F;U;GT3;4;4;course;2;0;yes;no;no;yes;no;4;0;11;11"
    )


def test_schema_bank(bank):
    assert bank.shape == (1500, 21)
    assert int(bank.isna().to_numpy().sum()) == 0
    assert conta_unknown(bank) == 450
    assert bank["y"].value_counts().to_dict() == {"no": 1331, "yes": 169}


# --- Selezione per etichetta, per posizione e filtri ---


def test_loc_e_iloc_con_indice_non_posizionale():
    tabella = pd.DataFrame(
        {"school": ["GP", "GP", "MS", "MS"], "G3": [11, 11, 12, 10]},
        index=[10, 11, 12, 13],
    )
    per_etichetta = tabella.loc[11:13, ["school", "G3"]]
    assert per_etichetta.index.tolist() == [11, 12, 13]
    assert per_etichetta["G3"].tolist() == [11, 12, 10]
    per_posizione = tabella.iloc[1:3, [0, 1]]
    assert per_posizione.index.tolist() == [11, 12]
    assert per_posizione["school"].tolist() == ["GP", "MS"]
    with pytest.raises(KeyError):
        tabella.loc[0, "G3"]
    assert tabella.iloc[0].name == 10


def test_filtri_composti_su_studenti(studenti):
    studio = studenti["studytime"] >= 3
    assenze = studenti["absences"] <= 5
    assert int((studio & assenze).sum()) == 108
    assert int((studio | assenze).sum()) == int(studio.sum()) + int(assenze.sum()) - 108
    assert int((~assenze).sum()) == 649 - int(assenze.sum())
    voti = studenti["G3"] >= 15
    poche = studenti["absences"] <= 4
    assert int((voti & poche).sum()) == 102
    assert len(studenti[voti & poche]) == 102


def test_filtro_con_and_solleva_value_error(studenti):
    with pytest.raises(ValueError, match="truth value of a Series is ambiguous"):
        studenti[studenti["studytime"] >= 3 and studenti["absences"] <= 5]


@pytest.mark.skipif(not PANDAS_3, reason="Copy-on-Write sempre attivo da Pandas 3")
def test_assegnamento_concatenato_non_modifica_l_originale():
    misure = pd.DataFrame({"pm10_ug_m3": [169.0, -3.0, 118.0]})
    with pytest.warns(pd.errors.ChainedAssignmentError):
        misure[misure["pm10_ug_m3"] < 0]["pm10_ug_m3"] = 0.0
    assert misure["pm10_ug_m3"].tolist() == [169.0, -3.0, 118.0]
    assert not hasattr(pd.errors, "SettingWithCopyWarning")


def test_loc_e_copia_esplicita_modificano_solo_la_destinazione():
    misure = pd.DataFrame({"pm10_ug_m3": [169.0, -3.0, 118.0]})
    copia = misure[misure["pm10_ug_m3"] < 0].copy()
    copia.loc[copia["pm10_ug_m3"] < 0, "pm10_ug_m3"] = 0.0
    assert copia["pm10_ug_m3"].tolist() == [0.0]
    assert misure["pm10_ug_m3"].tolist() == [169.0, -3.0, 118.0]
    misure.loc[misure["pm10_ug_m3"] < 0, "pm10_ug_m3"] = 0.0
    assert misure["pm10_ug_m3"].tolist() == [169.0, 0.0, 118.0]


# --- Ricodifica delle sentinelle ---


def test_ricodifica_unknown_non_muta_input(bank):
    istantanea = bank.copy()
    ricodificato = ricodifica_unknown(bank)
    pd.testing.assert_frame_equal(bank, istantanea)
    assert conta_unknown(bank) == 450
    assert conta_unknown(ricodificato) == 0
    attese = {
        "job": 12,
        "marital": 6,
        "education": 68,
        "default": 288,
        "housing": 38,
        "loan": 38,
    }
    mancanti = ricodificato.isna().sum()
    assert {colonna: int(mancanti[colonna]) for colonna in attese} == attese
    assert int(ricodificato.isna().to_numpy().sum()) == 450
    for colonna in attese:
        assert pd.api.types.is_string_dtype(ricodificato[colonna]), colonna


def test_contact_e_poutcome_non_contengono_unknown(bank):
    ricodificato = ricodifica_unknown(bank)
    assert int(ricodificato["contact"].isna().sum()) == 0
    assert int(ricodificato["poutcome"].isna().sum()) == 0
    assert ricodificato["contact"].value_counts().to_dict() == {
        "cellular": 988,
        "telephone": 512,
    }
    assert ricodificato["poutcome"].value_counts().to_dict() == {
        "nonexistent": 1282,
        "failure": 161,
        "success": 57,
    }


def test_ricodifica_pdays(bank):
    istantanea = bank.copy()
    ricodificato = ricodifica_pdays(bank)
    pd.testing.assert_frame_equal(bank, istantanea)
    assert int(ricodificato["pdays_assente"].sum()) == 1437
    assert int(ricodificato["contattato_in_precedenza"].sum()) == 218
    assert int(ricodificato["mai_contattato"].sum()) == 1282
    incoerenti = (
        ricodificato["pdays_assente"] & ricodificato["contattato_in_precedenza"]
    )
    assert int(incoerenti.sum()) == 155
    assert str(ricodificato["pdays"].dtype) == "Int64"
    assert int(ricodificato["pdays"].isna().sum()) == 1437
    assert int((ricodificato["pdays"] == -1).sum()) == 0
    assert ricodificato["mai_contattato"].equals(bank["previous"] == 0)
    assert (bank["previous"] == 0).equals(bank["poutcome"] == "nonexistent")


def test_to_numeric_con_errori():
    serie = pd.Series(["12", "n.d.", "", "7"], dtype="str")
    convertita = pd.to_numeric(serie, errors="coerce")
    assert convertita.iloc[[0, 3]].tolist() == [12.0, 7.0]
    assert convertita.isna().tolist() == [False, True, True, False]
    with pytest.raises(ValueError, match="Unable to parse"):
        pd.to_numeric(serie)


def test_normalizza_testo_rimuove_spazi_residui():
    categorie = pd.Series(["yes", "no", " yes", "no ", "Yes"], dtype="str")
    assert len(categorie.value_counts()) == 5
    assert normalizza_testo(categorie).value_counts().to_dict() == {
        "yes": 2,
        "no": 2,
        "Yes": 1,
    }
    assert normalizza_testo(categorie, minuscole=True).value_counts().to_dict() == {
        "yes": 3,
        "no": 2,
    }


def test_valida_dominio_restituisce_fuori_dominio_e_mancanti():
    serie = pd.Series([5.0, 32.0, -1.0, np.nan, 40.0])
    fuori, mancanti = valida_dominio(serie, 0.0, 32.0)
    assert fuori.tolist() == [2, 4]
    assert mancanti == 1


# --- Pulizia dei dati ARPA ---


def test_lettura_predefinita_spegne_la_categoria_na():
    predefinita = pd.read_csv(PERCORSO_ARPA, encoding="utf-8")
    assert int(predefinita["stato"].isna().sum()) == 15
    fedele = carica_arpa()
    assert fedele.shape == (730, 5)
    assert list(fedele.columns) == list(COLONNE_ARPA)
    assert fedele["stato"].value_counts().to_dict() == {
        "VA": 710,
        "NA": 15,
        "assente": 5,
    }
    assert int(fedele["pm10_ug_m3"].isna().sum()) == 20
    assert int(fedele.isna().to_numpy().sum()) == 20


def test_riepilogo_mancanti_per_stazione_e_stato(arpa):
    riepilogo = riepilogo_mancanti(arpa)
    mancanti = riepilogo.set_index(["stazione", "stato"])["mancanti"].to_dict()
    assert mancanti[(MILANO, "NA")] == 11
    assert mancanti[(MILANO, "assente")] == 3
    assert mancanti[(MILANO, "VA")] == 0
    assert mancanti[(MERATE, "NA")] == 4
    assert mancanti[(MERATE, "assente")] == 2
    assert mancanti[(MERATE, "VA")] == 0
    assert int(riepilogo["righe"].sum()) == 730


def test_percentuale_mancanti_per_stazione(arpa):
    tabella = percentuale_mancanti_per_stazione(arpa).set_index("stazione")
    assert tabella.loc[MILANO, "mancanti_pct"] == pytest.approx(3.84)
    assert tabella.loc[MERATE, "mancanti_pct"] == pytest.approx(1.64)
    assert tabella["righe"].to_dict() == {MERATE: 365, MILANO: 365}


def test_scarto_mancanti(arpa):
    scarto = scarta_mancanti(arpa)
    assert scarto.shape == (710, 5)
    assert scarto.index.tolist() == list(range(710))
    assert int(scarto["pm10_ug_m3"].isna().sum()) == 0
    assert scarto["stazione"].value_counts().to_dict() == {MERATE: 359, MILANO: 351}


def test_imputazione_con_gruppo_interamente_nan():
    sintetico = pd.DataFrame(
        {"stazione": ["A", "A", "B", "B"], "pm10_ug_m3": [10.0, np.nan, np.nan, np.nan]}
    )
    imputata = imputa_mediana_per_gruppo(sintetico, "pm10_ug_m3", "stazione")
    assert imputata["pm10_ug_m3"].iloc[:2].tolist() == [10.0, 10.0]
    assert imputata["pm10_ug_m3"].isna().tolist() == [False, False, True, True]
    assert sintetico["pm10_ug_m3"].isna().tolist() == [False, True, True, True]


def test_imputazione_con_mediana_frazionaria_su_interi():
    sintetico = pd.DataFrame(
        {
            "stazione": ["A", "A", "A", "B"],
            "pm10_ug_m3": pd.Series([1, 2, pd.NA, pd.NA], dtype="Int64"),
        }
    )
    istantanea = sintetico.copy()
    imputata = imputa_mediana_per_gruppo(sintetico, "pm10_ug_m3", "stazione")
    attese = pd.Series([1.0, 2.0, 1.5, pd.NA], name="pm10_ug_m3", dtype="Float64")
    pd.testing.assert_series_equal(imputata["pm10_ug_m3"], attese)
    pd.testing.assert_frame_equal(sintetico, istantanea)


def test_imputazione_non_muta_input(arpa):
    istantanea = arpa.copy()
    imputata = imputa_mediana_per_gruppo(arpa, "pm10_ug_m3", "stazione")
    pd.testing.assert_frame_equal(arpa, istantanea)
    assert int(arpa["pm10_ug_m3"].isna().sum()) == 20
    assert int(imputata["pm10_ug_m3"].isna().sum()) == 0
    imputate = imputata[arpa["pm10_ug_m3"].isna()]
    assert len(imputate) == 20
    milano = imputate[imputate["stazione"] == MILANO]["pm10_ug_m3"]
    merate = imputate[imputate["stazione"] == MERATE]["pm10_ug_m3"]
    assert len(milano) == 14 and milano.eq(24.0).all()
    assert len(merate) == 6 and merate.eq(20.0).all()


def test_statistiche_ignorano_i_mancanti():
    attese = statistiche(pd.Series([1.0, 2.0, np.nan, 3.0]))
    assert attese == {
        "righe": 4.0,
        "valide": 3.0,
        "media": 2.0,
        "deviazione_std": 1.0,
        "mediana": 2.0,
        "minimo": 1.0,
        "massimo": 3.0,
    }
    tabella = tabella_statistiche(
        {"a": pd.Series([1.0, np.nan]), "b": pd.Series([4.0])}
    )
    assert tabella.loc["media"].to_dict() == {"a": 1.0, "b": 4.0}
    assert tabella.loc["valide"].to_dict() == {"a": 1.0, "b": 1.0}


def test_aggiungi_superamento_non_muta_input(arpa):
    istantanea = arpa.copy()
    con_colonna = aggiungi_superamento(arpa)
    pd.testing.assert_frame_equal(arpa, istantanea)
    assert int(con_colonna["superamento"].sum()) == 53
    sopra = con_colonna[con_colonna["superamento"]]
    assert sopra.groupby("stazione").size().to_dict() == {MERATE: 22, MILANO: 31}


def test_pipeline_arpa_non_muta_input_e_conserva_schema(arpa, tmp_path):
    istantanea = arpa.copy()
    percorso = tmp_path / "arpa_pulito.csv"
    risultato = pipeline_arpa(arpa, percorso)
    pd.testing.assert_frame_equal(arpa, istantanea)
    pulito = risultato["pulito"]
    assert list(pulito.columns) == list(COLONNE_ARPA)
    assert pulito.shape == (710, 5)
    pd.testing.assert_frame_equal(pulito, scarta_mancanti(arpa))
    report = risultato["report"]
    assert (report["righe_prima"], report["righe_dopo"], report["righe_rimosse"]) == (
        730,
        710,
        20,
    )
    assert (report["mancanti_prima"], report["mancanti_dopo_scarto"]) == (20, 0)
    assert report["mancanti_dopo_imputazione"] == 0
    assert report["prima_dopo"].index.tolist() == [
        "righe",
        "valide",
        "media",
        "deviazione_std",
        "mediana",
        "minimo",
        "massimo",
    ]
    assert report["prima_dopo"].columns.tolist() == ["prima", "scarto", "imputazione"]
    pd.testing.assert_frame_equal(pd.read_csv(percorso, encoding="utf-8"), pulito)


def test_pipeline_rifiuta_schema_non_atteso(arpa):
    rinominata = arpa.rename(columns={"stato": "state"})
    with pytest.raises(ValueError, match="colonne attese"):
        pipeline_arpa(rinominata)
    testo = arpa.astype({"pm10_ug_m3": str})
    with pytest.raises(ValueError, match="deve essere numerica"):
        pipeline_arpa(testo)


def test_esportazione_csv_utf8_senza_bom(tmp_path):
    tabella = pd.DataFrame(
        {"data": ["2025-01-01"], "stazione": [MILANO], "pm10_ug_m3": [169.0]}
    )
    percorso = tmp_path / "uscita" / "pulito.csv"
    esporta_csv(tabella, percorso)
    grezzi = percorso.read_bytes()
    assert not grezzi.startswith(BOM_UTF8)
    assert grezzi.splitlines()[0] == b"data,stazione,pm10_ug_m3"
    assert grezzi.splitlines()[1] == b"2025-01-01,Milano v. Senato,169.0"
    pd.testing.assert_frame_equal(pd.read_csv(percorso, encoding="utf-8"), tabella)


def test_esportazione_json_utf8_senza_bom(tmp_path):
    tabella = pd.DataFrame({"stazione": [MILANO], "media": [27.95]})
    percorso = tmp_path / "riepilogo.json"
    esporta_json(tabella, percorso)
    grezzi = percorso.read_bytes()
    assert not grezzi.startswith(BOM_UTF8)
    assert json.loads(grezzi.decode("utf-8")) == [{"stazione": MILANO, "media": 27.95}]
    pd.testing.assert_frame_equal(pd.read_json(percorso, orient="records"), tabella)


# --- Audit ---


def test_valida_schema_segna_colonne_tipi_e_sentinelle():
    tabella = pd.DataFrame(
        {
            "data": ["2025-01-01", "2025-01-02"],
            "pm10": ["12", "n.d."],
            "stato": ["VA", "NA"],
            "note": ["unknown", "ok"],
        }
    )
    problemi = valida_schema(
        tabella,
        ("data", "pm10", "sensore"),
        {"pm10": "numerico", "stato": "testo"},
        {"stato": ("NA",)},
    )
    assert problemi == [
        "colonne mancanti: sensore",
        "pm10: valori non convertibili in numero: 1",
        "note: celle con la sentinella 'unknown' non dichiarata: 1",
    ]
    accettata = valida_schema(
        tabella, ("data",), {}, {"stato": (" NA ",), "note": ("unknown",)}
    )
    assert accettata == []


def test_schema_dei_dataset_reali(arpa, bank):
    assert valida_schema(arpa, **SCHEMA_ARPA) == []
    assert valida_schema(bank, **SCHEMA_BANK) == []


def test_deduplica_con_regola_splicita(arpa):
    doppioni = pd.DataFrame(
        {
            "stazione": [MILANO] * 3 + [MERATE],
            "data": ["2025-01-01", "2025-01-01", "2025-01-02", "2025-01-01"],
            "pm10_ug_m3": [169.0, 170.0, 116.0, 86.0],
        }
    )
    pulita, rimosse = deduplica(doppioni, ("stazione", "data"))
    assert rimosse == 1
    assert pulita["pm10_ug_m3"].tolist() == [169.0, 116.0, 86.0]
    assert pulita.index.tolist() == [0, 1, 2]
    ultima, rimosse_ultima = deduplica(doppioni, ("stazione", "data"), keep="last")
    assert rimosse_ultima == 1
    assert ultima["pm10_ug_m3"].tolist() == [170.0, 116.0, 86.0]
    with pytest.raises(ValueError, match="first"):
        deduplica(doppioni, ("stazione", "data"), keep="all")
    with pytest.raises(ValueError, match="colonne della chiave mancanti"):
        deduplica(doppioni, ("stazione", "giorno"))
    reale, rimosse_reale = deduplica(arpa, ("stazione", "data"))
    assert reale.shape == (730, 5) and rimosse_reale == 0


def test_completezza_per_colonna():
    tabella = pd.DataFrame({"a": [1.0, np.nan], "b": ["x", "y"], "c": [np.nan, np.nan]})
    completezza = completezza_per_colonna(tabella).set_index("colonna")
    assert completezza["mancanti"].to_dict() == {"a": 1, "b": 0, "c": 2}
    assert completezza["mancanti_pct"].to_dict() == {"a": 50.0, "b": 0.0, "c": 100.0}


def test_completezza_per_sottogruppo_conserva_le_chiavi_mancanti():
    tabella = pd.DataFrame(
        {
            "stazione": [MILANO] * 3 + [MERATE] + [None],
            "pm10_ug_m3": [10.0, np.nan, 12.0, np.nan, 5.0],
        }
    )
    completezza = completezza_per_sottogruppo(tabella, "pm10_ug_m3", "stazione")
    assert int(completezza["righe"].sum()) == 5
    assert int(completezza["categoria"].isna().sum()) == 1
    righe = completezza.set_index("categoria")
    assert righe.loc[MILANO, "mancanti"] == 1
    assert righe.loc[MILANO, "mancanti_pct"] == pytest.approx(33.33)
    assert righe.loc[MERATE, "mancanti_pct"] == 100.0


def test_bilanciamento_target(bank):
    tabella = bilanciamento_target(bank, "y").set_index("categoria")
    assert tabella["righe"].to_dict() == {"no": 1331, "yes": 169}
    assert tabella.loc["yes", "quota_pct"] == pytest.approx(11.27)
    assert tabella.loc["no", "quota_pct"] == pytest.approx(88.73)


def test_rappresentativita_sottogruppi(studenti):
    tabella = rappresentativita_sottogruppi(studenti, ("sex", "address")).set_index(
        ["colonna", "categoria"]
    )
    assert list(tabella.index) == [
        ("sex", "F"),
        ("sex", "M"),
        ("address", "U"),
        ("address", "R"),
    ]
    assert tabella["righe"].to_dict() == {
        ("sex", "F"): 383,
        ("sex", "M"): 266,
        ("address", "U"): 452,
        ("address", "R"): 197,
    }


def test_audit_sottogruppi_applica_le_soglie():
    tabella = pd.DataFrame(
        {
            "colore": ["rosso"] * 95 + ["blu"] * 3 + [None] * 2,
            "tipo": ["A"] * 75 + [None] * 25,
        }
    )
    segnalazioni = audit_sottogruppi(tabella, ("colore", "tipo"))
    assert segnalazioni.to_dict("records") == [
        {
            "colonna": "colore",
            "categoria": "blu",
            "righe": 3,
            "quota_pct": 3.0,
            "motivo": "quota sotto il 10%",
        },
        {
            "colonna": "tipo",
            "categoria": "<NA>",
            "righe": 25,
            "quota_pct": 25.0,
            "motivo": "mancanti oltre il 20%",
        },
    ]
    vuota = audit_sottogruppi(tabella, ("colore",), soglia_quota=1.0, soglia_nan=50.0)
    assert vuota.empty
    assert list(vuota.columns) == [
        "colonna",
        "categoria",
        "righe",
        "quota_pct",
        "motivo",
    ]
    assert audit_sottogruppi(tabella.iloc[:0], ("colore",)).empty


def test_groupby_esclude_le_chiavi_mancanti_a_meno_di_dropna_false(bank):
    ricodificato = ricodifica_unknown(bank)
    assert ricodificato.groupby("default").size().to_dict() == {"no": 1211, "yes": 1}
    completo = ricodificato.groupby("default", dropna=False).size()
    assert int(completo.sum()) == 1500
    assert int(completo[completo.index.isna()].iloc[0]) == 288
    conteggio = ricodificato["default"].value_counts(dropna=False)
    assert int(conteggio.sum()) == 1500
    assert int(conteggio[conteggio.index.isna()].iloc[0]) == 288


def test_fascia_eta_e_tasso_adesione(bank):
    fasce = fascia_eta(bank["age"])
    assert fasce.value_counts().sort_index().to_dict() == {
        "20-30": 268,
        "31-45": 818,
        "46-60": 387,
        "oltre 60": 27,
    }
    assert int(fasce.isna().sum()) == 0
    per_fascia = tasso_adesione_per(
        bank.assign(fascia_eta=fasce), "fascia_eta"
    ).set_index("fascia_eta")
    assert int(per_fascia.loc["oltre 60", "righe"]) == 27
    assert int(per_fascia.loc["oltre 60", "adesioni"]) == 13
    assert per_fascia.loc["oltre 60", "tasso_yes_pct"] == pytest.approx(48.15)
    per_esito = tasso_adesione_per(bank, "y").set_index("y")
    assert int(per_esito.loc["yes", "adesioni"]) == 169
    assert per_esito.loc["yes", "tasso_yes_pct"] == pytest.approx(100.0)


def test_gruppi_poco_numerosi(bank):
    con_fasce = bank.assign(fascia_eta=fascia_eta(bank["age"]))
    piccoli = gruppi_poco_numerosi(tasso_adesione_per(con_fasce, "fascia_eta"))
    assert piccoli["fascia_eta"].tolist() == ["oltre 60"]
    assert int(piccoli.iloc[0]["righe"]) == 27


def test_rischi_bias_bank_porta_le_evidenze(bank):
    ricodificato = ricodifica_pdays(ricodifica_unknown(bank))
    evidenze = rischi_bias_bank(ricodificato).set_index("rischio")["evidenza"]
    assert (
        evidenze["classi sbilanciate"]
        == "y = 'yes' in 11.27% delle righe (169 su 1500)"
    )
    assert (
        "default = 'yes' in 1 riga su 1500" in evidenze["categoria con pochissimi casi"]
    )
    assert (
        evidenze["tasso calcolato su un gruppo piccolo"]
        == "fascia_eta = 'oltre 60': 48.15% di adesioni su 27 righe"
    )
    assert (
        evidenze["sentinella incoerente con un'altra colonna"]
        == "pdays == -1 con previous > 0 in 155 righe"
    )


def test_confronta_strategie_sintetico():
    sintetico = pd.DataFrame(
        {
            "gruppo": ["A", "A", "A", "B", "B"],
            "valore": [1.0, 3.0, np.nan, np.nan, np.nan],
        }
    )
    tabella = confronta_strategie(sintetico, "valore", "gruppo").set_index("strategia")
    assert tabella.loc["originale", ["righe", "valide", "media"]].to_dict() == {
        "righe": 5.0,
        "valide": 2.0,
        "media": 2.0,
    }
    assert tabella.loc["scarto", "righe"] == 2.0
    assert tabella.loc["scarto", "delta_media_pct"] == 0.0
    assert tabella.loc["imputazione", "valide"] == 3.0
    assert tabella.loc["imputazione", "delta_valide_pct"] == pytest.approx(50.0)
    assert tabella.loc["imputazione", "delta_media_pct"] == pytest.approx(0.0)


def test_confronta_strategie_su_dati_arpa(arpa):
    reale = confronta_strategie(arpa, "pm10_ug_m3", "stazione").set_index("strategia")
    assert reale.index.tolist() == ["originale", "scarto", "imputazione"]
    assert reale.loc["scarto", ["righe", "valide"]].to_dict() == {
        "righe": 710.0,
        "valide": 710.0,
    }
    assert reale.loc["scarto", "delta_media_pct"] == 0.0
    assert reale.loc["imputazione", "valide"] == 730.0
    assert reale.loc["imputazione", "delta_valide_pct"] == pytest.approx(2.82, abs=0.01)
    assert reale.loc["imputazione", "delta_media_pct"] == pytest.approx(-0.39, abs=0.01)


def test_aggiungi_media_periodi(studenti):
    istantanea = studenti.copy()
    derivate = aggiungi_media_periodi(studenti)
    pd.testing.assert_frame_equal(studenti, istantanea)
    assert derivate["media_g1_g2"].dtype == np.dtype("float64")
    assert derivate["media_g1_g2"].head(4).tolist() == [5.5, 10.0, 12.5, 14.0]


def test_audit_arpa_e_audit_bank(arpa, bank):
    tabelle_arpa = audit_arpa(arpa)
    assert set(tabelle_arpa) == {
        "completezza_colonne",
        "completezza_stazioni",
        "completezza_stato",
        "mancanti_per_stazione_e_stato",
    }
    colonne = tabelle_arpa["completezza_colonne"].set_index("colonna")
    assert int(colonne.loc["pm10_ug_m3", "mancanti"]) == 20
    stato = tabelle_arpa["completezza_stato"].set_index("categoria")
    assert stato.loc["NA", "mancanti_pct"] == 100.0
    tabelle_bank = audit_bank(ricodifica_pdays(ricodifica_unknown(bank)))
    assert set(tabelle_bank) == {
        "completezza_colonne",
        "bilanciamento_y",
        "rappresentativita",
        "soglie",
        "rischi_bias",
    }
    assert tabelle_bank["bilanciamento_y"]["righe"].tolist() == [1331, 169]
    colonne_bank = tabelle_bank["completezza_colonne"].set_index("colonna")
    assert int(colonne_bank.loc["pdays", "mancanti"]) == 1437
    assert colonne_bank.loc["default", "mancanti_pct"] == pytest.approx(19.2)


def test_pipeline_integrata(arpa, bank, tmp_path):
    istantanee = (arpa.copy(), bank.copy())
    risultato = pipeline_integrata(arpa, bank, tmp_path)
    pd.testing.assert_frame_equal(arpa, istantanee[0])
    pd.testing.assert_frame_equal(bank, istantanee[1])
    assert risultato["arpa_pulito"].shape == (710, 5)
    assert risultato["bank_pulito"].shape == (1500, 24)
    misure = risultato["misure"].set_index(["dataset", "indicatore"])["dopo"]
    assert misure[("ARPA Lombardia", "righe")] == 710
    assert misure[("ARPA Lombardia", "celle mancanti")] == 0
    assert misure[("Bank Marketing", "righe")] == 1500
    assert misure[("Bank Marketing", "celle con la sentinella 'unknown'")] == 0
    assert misure[("Bank Marketing", "celle con la sentinella pdays == -1")] == 0
    assert misure[("Bank Marketing", "celle mancanti")] == 1887
    assert set(risultato["audit"]) == {"arpa", "bank"}
    for nome in (
        "arpa_pm10_pulito.csv",
        "bank_ricodificato.csv",
        "misure_prima_dopo.json",
    ):
        assert not (tmp_path / nome).read_bytes().startswith(BOM_UTF8), nome
    ricaricato = pd.read_csv(tmp_path / "bank_ricodificato.csv", encoding="utf-8")
    assert int(ricaricato["pdays"].isna().sum()) == 1437
    assert int(ricaricato["job"].isna().sum()) == 12


def test_pipeline_integrata_rifiuta_schema_non_valido(arpa, bank):
    bank_rotto = bank.rename(columns={"y": "esito"})
    with pytest.raises(ValueError, match="schema non valido: colonne mancanti: y"):
        pipeline_integrata(arpa, bank_rotto, None)


def test_pipeline_integrata_rifiuta_numeri_letti_come_testo(arpa, bank, tmp_path):
    bank_testuale = bank.astype({"age": str})
    uscita = tmp_path / "audit"
    with pytest.raises(ValueError, match="age: attesa una colonna numerica"):
        pipeline_integrata(arpa, bank_testuale, uscita)
    assert not uscita.exists()


def test_pipeline_integrata_non_esporta_se_l_audit_fallisce(
    arpa, bank, tmp_path, monkeypatch
):
    def audit_fallito(bank_pulito):
        raise RuntimeError("audit non completato")

    monkeypatch.setattr(audit_dataset, "audit_bank", audit_fallito)
    uscita = tmp_path / "audit"
    with pytest.raises(RuntimeError, match="audit non completato"):
        pipeline_integrata(arpa, bank, uscita)
    assert not uscita.exists()

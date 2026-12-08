"""Casi pubblici di accettazione AI-A01–AI-A12 del Primo progetto AI.

Tutti i casi sono verificabili senza rete, senza chiavi e senza il
dataset reale: i dati di prova sono file temporanei creati dalla suite
nella directory `tmp_path` di pytest. Con lo starter incompleto la
suite riporta `8 failed` (casi AI-A04–AI-A11, per `NotImplementedError`)
e `4 passed` (casi AI-A01, AI-A02, AI-A03 e AI-A12, che verificano
l'infrastruttura fornita): l'esito atteso è documentato nel README e
nella consegna del progetto.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from progetto_ai.adattatore import StubModello
from progetto_ai.dati import carica_tabella
from progetto_ai.dominio import (
    ConfigurazioneAI,
    DatoNonValido,
    ErroreDominio,
    ProtocolloModello,
    RispostaModelloNonValida,
    ServizioModelloNonDisponibile,
)
from progetto_ai.interfaccia import mappa_stato
from progetto_ai.persistenza import carica_json, salva_json
from progetto_ai.servizio import elabora_e_salva, elabora_lotto
from progetto_ai.validazione import estrai_json, valida_risposta

SCHEMA_TABELLA_PROVA: dict[str, type] = {"frase": str, "classe": int, "punteggio": float}
SCHEMA_RISPOSTA_PROVA: dict[str, type] = {"etichetta": str, "confidenza": float}


def _scrivi_csv(percorso: Path, righe: list[str]) -> Path:
    """Scrive un CSV di prova con l'intestazione dello schema di prova."""
    contenuto = "\n".join(["frase,classe,punteggio", *righe]) + "\n"
    percorso.write_text(contenuto, encoding="utf-8")
    return percorso


def _ambiente_subprocess() -> dict[str, str]:
    """Ambiente per i subprocess: `src` sul PYTHONPATH e output UTF-8."""
    src = str(Path(__file__).resolve().parents[1] / "src")
    pythonpath = os.pathsep.join(p for p in (os.environ.get("PYTHONPATH", ""), src) if p)
    return {**os.environ, "PYTHONPATH": pythonpath, "PYTHONIOENCODING": "utf-8"}


def test_ai_a01_vocabolario_condiviso() -> None:
    """AI-A01 — il package si importa e le eccezioni formano la gerarchia prevista."""
    for eccezione in (DatoNonValido, RispostaModelloNonValida, ServizioModelloNonDisponibile):
        assert issubclass(eccezione, ErroreDominio), eccezione.__name__
    assert issubclass(ErroreDominio, Exception)
    assert callable(getattr(ProtocolloModello, "completa", None)), (
        "il protocollo deve dichiarare l'operazione completa"
    )


def test_ai_a02_configurazione_sicura(monkeypatch: pytest.MonkeyPatch) -> None:
    """AI-A02 — variabili di prova, chiave mascherata, valori mancanti e segnaposto rifiutati."""
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setenv("AI_BASE_URL", "https://servizio-prova.local/v1")
    monkeypatch.setenv("AI_MODEL", "modello-prova")
    monkeypatch.setenv("AI_API_KEY", "chiave-prova-123456")
    configurazione = ConfigurazioneAI.from_env()
    assert configurazione.modello == "modello-prova"
    descrizione = configurazione.rappresenta()
    assert "chiave-prova-123456" not in descrizione
    assert "********" in descrizione

    monkeypatch.setenv("AI_BASE_URL", "https://api.example.org/v1")
    with pytest.raises(RuntimeError) as errore:
        ConfigurazioneAI.from_env()
    assert "AI_BASE_URL" in str(errore.value)
    assert "chiave-prova-123456" not in str(errore.value)

    monkeypatch.delenv("AI_MODEL")
    with pytest.raises(RuntimeError) as errore:
        ConfigurazioneAI.from_env()
    assert "AI_MODEL" in str(errore.value)


def test_ai_a03_comando_stato() -> None:
    """AI-A03 — il comando stato stampa il riepilogo fornito e termina con successo."""
    mappa = mappa_stato()
    assert any(condizione == "fornito" for condizione in mappa.values())
    assert any(condizione.startswith("da completare") for condizione in mappa.values())
    processo = subprocess.run(
        [sys.executable, "-m", "progetto_ai", "stato"],
        capture_output=True,
        encoding="utf-8",
        env=_ambiente_subprocess(),
        timeout=120,
        check=False,
    )
    assert processo.returncode == 0
    assert "stato dello scheletro" in processo.stdout


def test_ai_a04_caricamento_valido(tmp_path: Path) -> None:
    """AI-A04 — CSV valido: record tipizzati in ordine; file assente: DatoNonValido."""
    percorso = _scrivi_csv(
        tmp_path / "dati.csv",
        ["chip nn funziona,0,0.2", "ottimo servizio,1,0.9"],
    )
    record = carica_tabella(percorso, SCHEMA_TABELLA_PROVA)
    assert record == [
        {"frase": "chip nn funziona", "classe": 0, "punteggio": 0.2},
        {"frase": "ottimo servizio", "classe": 1, "punteggio": 0.9},
    ]
    with pytest.raises(DatoNonValido):
        carica_tabella(tmp_path / "inesistente.csv", SCHEMA_TABELLA_PROVA)


def test_ai_a05_caricamento_malformato(tmp_path: Path) -> None:
    """AI-A05 — riga incompleta e tipo inconvertibile: DatoNonValido con riga e colonna."""
    percorso = _scrivi_csv(tmp_path / "campi.csv", ["frase senza altri campi"])
    with pytest.raises(DatoNonValido) as errore:
        carica_tabella(percorso, SCHEMA_TABELLA_PROVA)
    assert "2" in str(errore.value), "il messaggio nomina il numero della riga"

    percorso = _scrivi_csv(tmp_path / "tipo.csv", ["altra frase,due,0.5"])
    with pytest.raises(DatoNonValido) as errore:
        carica_tabella(percorso, SCHEMA_TABELLA_PROVA)
    assert "classe" in str(errore.value), "il messaggio nomina la colonna del valore inconvertibile"


def test_ai_a06_stub_risposte_predefinite() -> None:
    """AI-A06 — StubModello: risposte in ordine, ultima ripetuta, lista vuota rifiutata."""
    stub = StubModello(['{"etichetta": "pos"}', '{"etichetta": "neg"}'])
    assert stub.completa("classifica", "primo input") == '{"etichetta": "pos"}'
    assert stub.completa("classifica", "secondo input") == '{"etichetta": "neg"}'
    assert stub.completa("classifica", "terzo input") == '{"etichetta": "neg"}'
    with pytest.raises(ValueError):
        StubModello([])


def test_ai_a07_estrazione_json() -> None:
    """AI-A07 — JSON puro e dentro il delimitatore decodificati; troncato e assente rifiutati."""
    assert estrai_json('{"etichetta": "pos"}') == {"etichetta": "pos"}
    delimitato = 'Ecco la risposta:\n```json\n{"etichetta": "neg"}\n```\n'
    assert estrai_json(delimitato) == {"etichetta": "neg"}
    with pytest.raises(RispostaModelloNonValida):
        estrai_json('{"etichetta": "pos"')
    with pytest.raises(RispostaModelloNonValida):
        estrai_json("Mi dispiace, non riesco a rispondere in formato JSON.")


def test_ai_a08_validazione_risposta() -> None:
    """AI-A08 — schema rispettato con normalizzazione; tutte le violazioni in un'unica eccezione."""
    normalizzato = valida_risposta({"etichetta": "pos", "confidenza": 1}, SCHEMA_RISPOSTA_PROVA)
    assert normalizzato == {"etichetta": "pos", "confidenza": 1.0}
    assert isinstance(normalizzato["confidenza"], float)

    con_difetti = {"etichetta": "", "confidenza": True, "motivo": "testo extra"}
    with pytest.raises(RispostaModelloNonValida) as errore:
        valida_risposta(con_difetti, SCHEMA_RISPOSTA_PROVA)
    messaggio = str(errore.value)
    assert "etichetta" in messaggio
    assert "confidenza" in messaggio
    assert "motivo" in messaggio


def test_ai_a09_lotto_offline_con_stub() -> None:
    """AI-A09 — elabora_lotto con stub: due successi e un fallimento senza interrompere il lotto."""
    stub = StubModello(
        [
            '{"etichetta": "pos", "confidenza": 0.8}',
            "risposta senza JSON",
            '{"etichetta": "neg", "confidenza": 0.6}',
        ]
    )
    riepilogo = elabora_lotto(stub, "classifica", ["a", "b", "c"], SCHEMA_RISPOSTA_PROVA)
    assert riepilogo["successi"] == 2
    assert riepilogo["fallimenti"] == 1
    esiti = riepilogo["esiti"]
    assert esiti[0]["esito"] == "ok"
    assert esiti[0]["valore"] == {"etichetta": "pos", "confidenza": 0.8}
    assert esiti[1]["esito"] == "errore"
    assert isinstance(esiti[1]["errore"], str) and esiti[1]["errore"]
    assert esiti[2]["esito"] == "ok"


def test_ai_a10_persistenza_round_trip(tmp_path: Path) -> None:
    """AI-A10 — round-trip JSON in UTF-8 senza BOM, con accenti; file assente: DatoNonValido."""
    dato = {"dominio": "prova", "etichetta": "città", "punteggio": 0.75}
    percorso = tmp_path / "riepilogo.json"
    salva_json(dato, percorso)
    byte = percorso.read_bytes()
    assert not byte.startswith(b"\xef\xbb\xbf"), "la codifica è UTF-8 senza BOM"
    assert carica_json(percorso) == dato
    with pytest.raises(DatoNonValido):
        carica_json(tmp_path / "assente.json")


def test_ai_a11_nessuna_sovrascrittura_su_fallimento(tmp_path: Path) -> None:
    """AI-A11 — il riepilogo precedente resta con fallimenti, il nuovo è scritto senza."""
    percorso = tmp_path / "riepilogo.json"
    percorso.write_text('{"precedente": true}', encoding="utf-8")

    stub_falente = StubModello(["risposta senza JSON", "ancora senza JSON"])
    riepilogo = elabora_e_salva(
        stub_falente, "classifica", ["a", "b"], SCHEMA_RISPOSTA_PROVA, percorso
    )
    assert riepilogo["fallimenti"] == 2
    assert percorso.read_text(encoding="utf-8") == '{"precedente": true}'

    stub_ok = StubModello(
        [
            '{"etichetta": "pos", "confidenza": 0.9}',
            '{"etichetta": "neg", "confidenza": 0.4}',
        ]
    )
    riepilogo = elabora_e_salva(stub_ok, "classifica", ["a", "b"], SCHEMA_RISPOSTA_PROVA, percorso)
    assert riepilogo["fallimenti"] == 0
    salvato = json.loads(percorso.read_text(encoding="utf-8"))
    assert salvato["fallimenti"] == 0


def test_ai_a12_nessun_segreto_nel_progetto() -> None:
    """AI-A12 — configurazione locale ignorata, nessun .env tracciato, esempio ai segnaposto."""
    radice = Path(__file__).resolve().parents[1]
    regole = (radice / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in regole
    repository = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=radice,
        capture_output=True,
    )
    # Una copia estratta senza metadati Git consente solo il controllo dei file forniti.
    if repository.stdout.strip() == b"true":
        ignorato = subprocess.run(
            ["git", "check-ignore", "--no-index", "--quiet", "--", ".env"],
            cwd=radice,
        )
        assert ignorato.returncode == 0, "il file .env locale deve essere ignorato"
        tracciati = subprocess.check_output(["git", "ls-files", "-z", "--", "."], cwd=radice)
        for percorso in os.fsdecode(tracciati).split("\0"):
            nome = Path(percorso).name
            assert nome == ".env.example" or not (nome == ".env" or nome.startswith(".env.")), (
                "Git traccia un file di configurazione locale"
            )

    esempio = (radice / ".env.example").read_text(encoding="utf-8")
    attesi = {
        "AI_BASE_URL": "https://api.example.org/v1",
        "AI_MODEL": "nome-modello",
        "AI_API_KEY": "INSERIRE_CHIAVE_PERSONALE",
    }
    for riga in esempio.splitlines():
        if not riga.strip() or riga.lstrip().startswith("#"):
            continue
        nome, separatore, valore = riga.partition("=")
        if not separatore or nome not in attesi:
            pytest.fail("in .env.example c'è un campo sconosciuto o ripetuto", pytrace=False)
        if valore.strip() != attesi.pop(nome):
            pytest.fail(f"{nome}: usare il segnaposto fornito", pytrace=False)
    assert not attesi, "in .env.example mancano uno o più segnaposto"

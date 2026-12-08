"""Persistenza JSON dei risultati (strato persistenza — da completare).

Il salvataggio è l'unico punto in cui il programma scrive su disco:
scrittura atomica (file temporaneo e sostituzione) e codifica UTF-8
senza BOM, come richiesto dai requisiti AI-R06 e AI-R09.
"""

from __future__ import annotations

from pathlib import Path


def salva_json(dato: object, percorso: Path) -> None:
    """Scrive `dato` in JSON indentato, UTF-8 senza BOM, in modo atomico.

    Contratto: la scrittura passa per un file temporaneo nella stessa
    directory, sostituito al file di destinazione solo dopo la scrittura
    completa; un guasto durante la scrittura conserva così il contenuto
    precedente. La directory di destinazione deve esistere già: in
    assenza la funzione solleva `DatoNonValido` con il motivo, senza
    creare percorsi a valle.

    Da completare nella tappa AI-M2. Il caso AI-A10 verifica il
    round-trip e la codifica.
    """
    raise NotImplementedError(
        "salva_json è da completare nella tappa AI-M2: scrittura atomica con "
        "file temporaneo, indent 2, ensure_ascii=False, encoding utf-8."
    )


def carica_json(percorso: Path) -> object:
    """Legge un file JSON UTF-8 e restituisce il valore decodificato.

    Contratto: file assente, illeggibile o con sintassi invalida
    sollevano `DatoNonValido` con il motivo; il valore decodificato non
    è modificato. Il controllo del contenuto rispetto a uno schema
    specifico spetta allo strato di validazione, non alla lettura.

    Da completare nella tappa AI-M2. Il caso AI-A10 verifica il
    round-trip con `salva_json`.
    """
    raise NotImplementedError(
        "carica_json è da completare nella tappa AI-M2: lettura UTF-8, "
        "json.loads e rifiuto motivato dei file assenti o malformati."
    )

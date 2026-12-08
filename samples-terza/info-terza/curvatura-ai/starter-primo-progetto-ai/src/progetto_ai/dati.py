"""Caricamento validato del dataset locale (strato dati — da completare).

Il tema scelto determina quale estratto del catalogo didattico il
progetto usa: questa funzione è il punto unico in cui il file entra nel
programma, così il resto della pipeline resta indipendente dal formato
e il caricamento è verificabile con dati di prova temporanei.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path


def carica_tabella(percorso: Path, schema: Mapping[str, type]) -> list[dict[str, object]]:
    """Legge un CSV in UTF-8 (senza BOM) e restituisce i record tipizzati secondo `schema`.

    Contratto:

    - `schema` associa ogni colonna attesa al tipo di conversione (`int`,
      `float` o `str`). Le colonne del file che lo schema non dichiara
      vengono ignorate; una colonna dichiarata e assente nel file è un
      errore.
    - Il file assente, la riga con un numero di campi diverso
      dall'intestazione e il valore non convertibile al tipo dichiarato
      sollevano `DatoNonValido` con il motivo e il numero della riga
      (numerata a partire da 2, dopo l'intestazione).
    - In caso di successo restituisce la lista di record in ordine di
      lettura, con i valori convertiti e senza valori vuoti.

    Da completare nella tappa AI-M2. I casi AI-A04 e AI-A05 verificano il
    contratto su file di prova temporanei, senza toccare il dataset reale.
    """
    raise NotImplementedError(
        "carica_tabella è da completare nella tappa AI-M2: apertura con encoding utf-8, "
        "controllo delle colonne, conversione tipizzata e eccezioni di dominio."
    )

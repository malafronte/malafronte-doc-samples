"""Estrazione e validazione delle risposte del motore (strato validazione — da completare).

Ogni risposta arriva come testo e va trasformata in dato prima dell'uso:
qui avviene la decodifica JSON e il controllo dello schema dichiarato
dallo studente per il proprio dominio. La regola del corso è la stessa
del cap. AI-05: nessun dato prodotto da un modello entra nella pipeline
senza validazione.
"""

from __future__ import annotations

from collections.abc import Mapping

DELIMITATORE_INIZIO = "```json"
DELIMITATORE_FINE = "```"


def estrai_json(testo: str) -> dict[str, object]:
    """Decodifica il contenuto JSON di una risposta del motore.

    Contratto: se il testo contiene il delimitatore di blocco di codice
    Markdown ```` ```json ```` … ```` ``` ````, si decodifica soltanto il
    contenuto del delimitatore; altrimenti si prova il testo intero.
    Testo senza JSON, JSON troncato o il cui valore decodificato non è un
    oggetto: `RispostaModelloNonValida` con il motivo.

    Da completare nella tappa AI-M5. Il caso AI-A07 verifica il
    contratto su quattro risposte di prova.
    """
    raise NotImplementedError(
        "estrai_json è da completare nella tappa AI-M5: ricerca del delimitatore, "
        "json.loads e rifiuto motivato dei testi senza JSON valido."
    )


def valida_risposta(dato: Mapping[str, object], schema: Mapping[str, type]) -> dict[str, object]:
    """Controlla un record decodificato rispetto allo schema e restituisce la copia normalizzata.

    Contratto: il record deve avere esattamente le chiavi dello schema;
    ogni valore deve essere istanza del tipo dichiarato, con i valori
    booleani esclusi dai tipi numerici (`bool` è sottoclasse di `int`);
    le stringhe non devono essere vuote; i numeri interi ammessi come
    reali vengono normalizzati a `float`. Tutte le violazioni vengono
    raccolte in un'unica `RispostaModelloNonValida`, con un messaggio
    per violazione. In caso di successo restituisce una copia
    indipendente del dizionario.

    Da completare nella tappa AI-M5. Il caso AI-A08 verifica il
    contratto con lo schema di una classificazione di esempio.
    """
    raise NotImplementedError(
        "valida_risposta è da completare nella tappa AI-M5: chiavi esatte, tipi "
        "controllati, violazioni raggruppate in una sola eccezione."
    )

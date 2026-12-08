"""Interfaccia a riga di comando (strato interfaccia — in parte fornito).

Il comando `stato` è fornito e mostra le operazioni dello scheletro
fornite e da completare; il comando `analizza` è il punto d'ingresso
della pipeline del dominio scelto e va completato nelle tappe AI-M5
collegando caricamento, motore, elaborazione e persistenza. L'interfaccia
non contiene logica applicativa: legge gli argomenti, chiama gli strati
e stampa gli esiti.
"""

from __future__ import annotations

import sys


def mappa_stato() -> dict[str, str]:
    """Riepilogo dello scheletro: fornitura e tappa prevista per ogni operazione.

    Il comando `stato` stampa questa mappa. Lo studente aggiunge a fine
    lavoro una voce per ogni modulo proprio di dominio, mantenendo
    l'ordine alfabetico delle chiavi.
    """
    return {
        "progetto_ai.dominio (eccezioni, protocollo, configurazione)": "fornito",
        "progetto_ai.dati.carica_tabella": "da completare — tappa AI-M2",
        "progetto_ai.persistenza.salva_json/carica_json": "da completare — tappa AI-M2",
        "progetto_ai.adattatore.StubModello": "da completare — tappa AI-M4",
        "progetto_ai.adattatore.ClientOpenAICompatibile": (
            "da completare — tappa AI-M4 (domini con API)"
        ),
        "progetto_ai.servizio.elabora_lotto": "da completare — tappa AI-M4",
        "progetto_ai.validazione.estrai_json/valida_risposta": "da completare — tappa AI-M5",
        "progetto_ai.servizio.elabora_e_salva": "da completare — tappa AI-M5",
        "progetto_ai.interfaccia.analizza": "da completare — tappa AI-M5",
    }


def stato() -> int:
    """Stampa il riepilogo di `mappa_stato` e restituisce il codice d'uscita 0."""
    print("Primo progetto AI — stato dello scheletro")
    for voce, condizione in mappa_stato().items():
        print(f"  [{condizione}] {voce}")
    print(
        "Scegliere il dominio nella consegna, compilare DATASET_CARD.md e "
        "completare le tappe AI-M1–AI-M7."
    )
    return 0


def analizza(args: list[str]) -> int:
    """Esegue la pipeline del dominio scelto sugli argomenti ricevuti.

    Contratto previsto: `analizza <dati.csv> <output.json>` carica la
    tabella con lo schema del dominio, costruisce il motore, elabora il
    lotto e salva il riepilogo; gli errori di dominio sono tradotti in
    messaggi leggibili e in codice d'uscita 2, senza traccia tecnica
    inspiegata. Da completare nella tappa AI-M5: finché gli strati a
    monte sono incompleti il comando dichiara lo stato incompleto e
    termina con un errore motivato invece di un prodotto parziale.
    """
    incompleti = [
        voce for voce, condizione in mappa_stato().items() if condizione.startswith("da completare")
    ]
    print(
        "Comando analizza non ancora eseguibile: la pipeline richiede le operazioni "
        "da completare delle tappe AI-M2–AI-M5."
    )
    for voce in incompleti:
        print(f"  [da completare] {voce}")
    return 2


def main(argv: list[str] | None = None) -> int:
    """Smistamento dei comandi: `stato` fornito, `analizza` da completare."""
    argomenti = list(sys.argv[1:] if argv is None else argv)
    if not argomenti or argomenti[0] == "stato":
        return stato()
    if argomenti[0] == "analizza":
        return analizza(argomenti[1:])
    print(
        "Comando non riconosciuto: usare "
        "python -m progetto_ai stato oppure python -m progetto_ai analizza <dati> <output> "
        f"(ricevuto: {' '.join(argomenti)})."
    )
    return 1

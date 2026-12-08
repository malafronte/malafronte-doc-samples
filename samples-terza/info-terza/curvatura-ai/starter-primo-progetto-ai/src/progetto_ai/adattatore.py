"""Motori intercambiabili dietro `ProtocolloModello` (strato adattatore — da completare).

Le due classi sono le due facce dello stesso contratto: `StubModello`
sostituisce il servizio nei test offline; `ClientOpenAICompatibile`
parla con un servizio OpenAI-compatibile reale e serve soltanto ai
domini che lo prevedono e quando il docente abilita l'uso delle API.
Un dominio senza API realizza il protocollo con una strategia esplicita
(regole o algoritmo scritto da zero) in un modulo proprio.
"""

from __future__ import annotations

import json

from .dominio import (
    ConfigurazioneAI,
    ServizioModelloNonDisponibile,
)


class StubModello:
    """Test double che restituisce risposte predefinite in ordine.

    Contratto: il costruttore riceve la lista non vuota delle risposte
    (stringhe, anche malformate o di guasto: servono proprio a provare i
    casi d'errore); `completa` restituisce la risposta successiva e, una
    volta esaurita la lista, ripete l'ultima. Con una lista vuota il
    costruttore solleva `ValueError`.

    Da completare nella tappa AI-M4. Il caso AI-A06 verifica il
    contratto; gli stessi stub servono alla suite personale dello
    studente.
    """

    def __init__(self, risposte: list[str]) -> None:
        raise NotImplementedError(
            "StubModello è da completare nella tappa AI-M4: conservare la lista "
            "non vuota e l'indice della risposta successiva."
        )

    def completa(self, istruzione: str, input: str) -> str:
        raise NotImplementedError(
            "StubModello.completa è da completare nella tappa AI-M4: restituire "
            "la risposta successiva e ripetere l'ultima a lista esaurita."
        )


class ClientOpenAICompatibile:
    """Adattatore verso un servizio OpenAI-compatibile reale.

    Contratto delle due operazioni pure (verificabili senza rete):

    - `costruisci_corpo(istruzione, input)` restituisce il dizionario del
      corpo JSON con `model` dalla configurazione, `messages` con i due
      ruoli `system` (istruzione) e `user` (input), `temperature` pari a
      `0.0` e `max_tokens` intero positivo.
    - `estrai_contenuto(risposta)` legge il testo generato nella
      struttura documentata dal servizio (`choices[0].message.content`);
      una struttura inattesa solleva `RispostaModelloNonValida`.

    `completa` esegue la richiesta HTTP con `timeout`, traduce i guasti
    di rete e le risposte HTTP non riuscite in `ServizioModelloNonDisponibile`
    e non va mai chiamata nei test automatici. Da completare nella tappa
    AI-M4, soltanto per i domini che usano le API.
    """

    def __init__(self, configurazione: ConfigurazioneAI) -> None:
        self.configurazione = configurazione

    def costruisci_corpo(self, istruzione: str, input: str) -> dict[str, object]:
        raise NotImplementedError(
            "costruisci_corpo è da completare nella tappa AI-M4: modello, ruoli "
            "system e user, temperature 0.0 e max_tokens."
        )

    @staticmethod
    def estrai_contenuto(risposta: dict[str, object]) -> str:
        raise NotImplementedError(
            "estrai_contenuto è da completare nella tappa AI-M4: leggere "
            "choices[0].message.content e rifiutare la struttura inattesa."
        )

    def completa(self, istruzione: str, input: str) -> str:
        corpo = json.dumps(self.costruisci_corpo(istruzione, input), ensure_ascii=False)
        raise ServizioModelloNonDisponibile(
            "Il client reale richiede il servizio abilitato dal docente; nei test "
            f"offline si usa StubModello. Corpo che verrebbe inviato: {corpo}"
        )

"""Pipeline applicativa del progetto (strato servizio — da completare).

Le due funzioni sono il cuore indipendente dal dominio: ricevono un
qualunque motore conforme a `ProtocolloModello` e non conoscono né la
rete né il file system dei dati di ingresso. Il tema scelto determina
l'istruzione, lo schema di validazione e il significato degli esiti;
questa logica di orchestrazione resta identica.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from .dominio import ProtocolloModello


def elabora_lotto(
    motore: ProtocolloModello,
    istruzione: str,
    input_list: Sequence[str],
    schema: Mapping[str, type],
) -> dict[str, object]:
    """Elabora una sequenza di input e restituisce il riepilogo del lotto.

    Contratto: per ogni elemento si chiama `motore.completa(istruzione,
    input)`, si estrae il JSON e lo si valida con `schema`; un elemento
    che fallisce produce un esito di errore e non interrompe il lotto.
    Il valore restituito è il dizionario con le tre chiavi `successi`
    (conteggio), `fallimenti` (conteggio) ed `esiti` (lista, in ordine,
    dei record `"esito": "ok"` con `"valore"` validato oppure
    `"esito": "errore"` con `"errore"` uguale al messaggio dell'eccezione).

    Da completare nella tappa AI-M4. Il caso AI-A09 verifica il
    contratto con uno stub che mescola risposte valide e malformate.
    """
    raise NotImplementedError(
        "elabora_lotto è da completare nella tappa AI-M4: ciclo sugli input, "
        "validazione per elemento e riepilogo con successi, fallimenti ed esiti."
    )


def elabora_e_salva(
    motore: ProtocolloModello,
    istruzione: str,
    input_list: Sequence[str],
    schema: Mapping[str, type],
    percorso: Path,
) -> dict[str, object]:
    """Elabora il lotto e salva il riepilogo soltanto se non ci sono fallimenti.

    Contratto: con `fallimenti` pari a zero il riepilogo viene scritto in
    `percorso` con `salva_json` e viene restituito; con almeno un
    fallimento la funzione non tocca il file di destinazione e restituisce
    comunque il riepilogo del lotto, così il file preesistente conserva il
    contenuto valido di una elaborazione precedente. Politica conservativa
    dichiarata: nessun riepilogo parziale sovrascrive un riepilogo completo.

    Da completare nella tappa AI-M5, insieme a `elabora_lotto`. Il caso
    AI-A11 verifica la non sovrascrittura; il secondo scenario di AI-A11
    verifica la scrittura sul lotto senza fallimenti.
    """
    raise NotImplementedError(
        "elabora_e_salva è da completare nella tappa AI-M5: delega a elabora_lotto, "
        "controllo dei fallimenti e scrittura condizionata."
    )

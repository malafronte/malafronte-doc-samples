"""Vocabolario condiviso del progetto: eccezioni di dominio, protocollo e configurazione.

Il modulo è fornito completo e non va modificato: le quattro eccezioni, il
protocollo `ProtocolloModello` e la classe `ConfigurazioneAI` sono il
contratto a cui si adeguano tutti gli altri strati. Le classi di dominio
specifiche del tema scelto (raccomandatore, classificatore, chatbot e
altri) vivono in moduli propri dello studente e dipendono soltanto da
questo vocabolario.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol

from dotenv import load_dotenv


class ErroreDominio(Exception):
    """Base comune delle eccezioni previste dal contratto del progetto.

    Ogni guasto che il programma sa interpretare — dato di ingresso
    inatteso, risposta non conforme, servizio indisponibile — diventa
    una sottoclasse di `ErroreDominio`, così la pipeline può distinguere
    i guasti previsti dai bug veri e propri.
    """


class DatoNonValido(ErroreDominio):
    """Un dato di ingresso è assente, malformato, incompleto o fuori dominio."""


class RispostaModelloNonValida(ErroreDominio):
    """La risposta del motore non rispetta lo schema dichiarato."""


class ServizioModelloNonDisponibile(ErroreDominio):
    """Il motore non risponde per un guasto transitorio o permanente."""


class ProtocolloModello(Protocol):
    """Contratto unico di ogni motore: adattatore reale, strategia esplicita o test double.

    `istruzione` dichiara il compito e il formato della risposta attesa;
    `input` porta il dato da elaborare (la frase da classificare, la
    descrizione dell'elemento da suggerire, il testo della domanda).
    La risposta è una stringa JSON da validare prima dell'uso.

    Qualunque classe con questo metodo è accettabile al posto di
    qualunque altra: è il polimorfismo strutturale del cap. PY-29 che
    rende i test offline possibili senza rete né chiavi.
    """

    def completa(self, istruzione: str, input: str) -> str:
        """Restituisce la risposta del motore per la coppia (istruzione, input)."""
        ...


_SEGNAPOSTO_CHIAVE = "INSERIRE_CHIAVE_PERSONALE"


@dataclass(frozen=True)
class ConfigurazioneAI:
    """I tre valori di configurazione del servizio, letti dal file `.env`.

    Il sorgente contiene soltanto i nomi delle variabili; i valori reali
    vivono nel file `.env` locale, escluso da Git dalla regola di
    `.gitignore` del progetto. La classe incapsula la lettura e la
    descrizione sicura: `rappresenta` maschera la chiave per i log.
    """

    base_url: str
    modello: str
    api_key: str

    @classmethod
    def from_env(cls) -> ConfigurazioneAI:
        """Legge le tre variabili d'ambiente e rifiuta i valori mancanti o ai segnaposto.

        Il messaggio di errore nomina soltanto i campi, senza mai
        mostrare il valore della chiave. La guida «Variabili d'ambiente,
        `.env` e uso sicuro di API» descrive la procedura completa.
        """
        load_dotenv()
        valori = {
            "AI_BASE_URL": os.environ.get("AI_BASE_URL", "").strip(),
            "AI_MODEL": os.environ.get("AI_MODEL", "").strip(),
            "AI_API_KEY": os.environ.get("AI_API_KEY", "").strip(),
        }
        mancanti = [campo for campo, valore in valori.items() if not valore]
        if mancanti:
            raise RuntimeError(
                "Configurazione incompleta: variabili assenti o vuote: "
                + ", ".join(mancanti)
                + ". Compilare il file .env locale (mai committato); i nomi sono in .env.example."
            )
        placeholder = [
            campo
            for campo, valore in valori.items()
            if valore == _SEGNAPOSTO_CHIAVE or "api.example.org" in valore
        ]
        if placeholder:
            raise RuntimeError(
                "Configurazione ancora ai segnaposto di .env.example: sostituire i valori "
                "delle variabili: " + ", ".join(placeholder) + "."
            )
        return cls(
            base_url=valori["AI_BASE_URL"],
            modello=valori["AI_MODEL"],
            api_key=valori["AI_API_KEY"],
        )

    def rappresenta(self) -> str:
        """Descrizione per i log in cui la chiave compare mascherata."""
        return (
            f"ConfigurazioneAI(base_url={self.base_url!r}, modello={self.modello!r}, "
            f"api_key={'*' * 8})"
        )

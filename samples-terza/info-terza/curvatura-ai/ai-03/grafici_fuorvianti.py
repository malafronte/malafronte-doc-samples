"""Quattro controesempi di grafici fuorvianti e le rispettive versioni corrette.

Le funzioni il cui nome inizia con `fuorviante_` producono di proposito un
grafico ingannevole: servono a mostrare l'effetto percettivo di un asse troncato,
di scale disomogenee e di intervalli dell'istogramma scelti senza criterio. Le
funzioni `corretto_` mostrano la rappresentazione fedele degli stessi dati.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from eda_matplotlib import (
    COLORE_ACCENTO,
    COLORE_SECONDARIO,
    MERATE,
    carica_arpa,
    serie_stazione,
    titoli_assi,
)

MESE_INIZIO = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
SIGLE_MESI = [
    "gen",
    "feb",
    "mar",
    "apr",
    "mag",
    "giu",
    "lug",
    "ago",
    "set",
    "ott",
    "nov",
    "dic",
]


# --- 1. Asse verticale troncato ---


def fuorviante_asse_troncato(
    categorie: list[str], valori: list[float], ylim: tuple[float, float]
):
    """Barre con asse verticale che parte da `ylim[0]` anziché da zero."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(categorie, valori, color=COLORE_ACCENTO)
    ax.set_ylim(*ylim)
    titoli_assi(
        ax,
        "Clienti per tipo di contatto (asse troncato)",
        "tipo di contatto",
        "clienti",
    )
    ax.set_axisbelow(True)
    return fig


def corretto_asse_da_zero(categorie: list[str], valori: list[float]):
    """Le stesse barre con asse verticale che parte da zero."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    barre = ax.bar(categorie, valori, color=COLORE_ACCENTO)
    ax.bar_label(barre, padding=3)
    ax.set_ylim(0, max(valori) * 1.15)
    titoli_assi(
        ax, "Clienti per tipo di contatto (asse da zero)", "tipo di contatto", "clienti"
    )
    ax.set_axisbelow(True)
    return fig


# --- 2. Scale disomogenee in pannelli affiancati ---


def medie_mensili(stazione: str) -> tuple[np.ndarray, np.ndarray]:
    """Medie mensili del PM10 di una stazione: posizioni centrali dei mesi e valori."""
    serie = serie_stazione(carica_arpa(), stazione)
    mese = serie["data"].dt.month
    medie = serie.groupby(mese)["pm10_ug_m3"].mean().to_numpy()
    centri = np.array(MESE_INIZIO) + 15
    return centri, medie


def fuorviante_scale_disomogenee(
    centri: np.ndarray, milano: np.ndarray, merate: np.ndarray
):
    """Due pannelli con limiti verticali indipendenti: le pendenze non sono confrontabili."""
    fig, assi = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, valori, nome in zip(assi, (milano, merate), ("Milano v. Senato", MERATE)):
        ax.plot(centri, valori, color=COLORE_ACCENTO, marker="o")
        margine = (valori.max() - valori.min()) * 0.1
        ax.set_ylim(valori.min() - margine, valori.max() + margine)
        titoli_assi(ax, nome, "", "PM10 mensile medio (µg/m³)")
        ax.set_xticks(centri, SIGLE_MESI)
        ax.set_axisbelow(True)
    fig.suptitle("Medie mensili con limiti verticali indipendenti", fontsize=14)
    fig.tight_layout()
    return fig


def corretto_scale_condivise(
    centri: np.ndarray, milano: np.ndarray, merate: np.ndarray
):
    """Gli stessi pannelli con `sharey=True`: un solo asse verticale per entrambi."""
    fig, assi = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for ax, valori, nome in zip(assi, (milano, merate), ("Milano v. Senato", MERATE)):
        ax.plot(centri, valori, color=COLORE_ACCENTO, marker="o")
        titoli_assi(ax, nome, "", "PM10 mensile medio (µg/m³)")
        ax.set_xticks(centri, SIGLE_MESI)
        ax.set_axisbelow(True)
    fig.suptitle("Medie mensili con asse verticale condiviso", fontsize=14)
    fig.tight_layout()
    return fig


# --- 3. Intervalli dell'istogramma troppo larghi o troppo stretti ---


def istogramma_con_intervalli(valori, bins, range, titolo: str):
    """Istogramma con numero di intervalli e campo scelti esplicitamente."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.hist(valori, bins=bins, range=range, color=COLORE_ACCENTO, edgecolor="#ffffff")
    titoli_assi(ax, titolo, "assenze (numero di giorni)", "studenti")
    ax.set_axisbelow(True)
    return fig


# --- 4. Correlazione e variabile confondente ---


def confronto_con_fattore(
    medie_totali: dict[str, float],
    medie_per_fattore: pd.DataFrame,
    etichette_serie: dict[str, str],
    etichetta_fattore: str,
    etichetta_y: str,
    titolo_complessivo: str,
    titolo_per_fattore: str,
):
    """A sinistra le medie complessive, a destra le medie separate per categoria del fattore.

    `medie_totali` associa a ogni serie la sua media complessiva; `medie_per_fattore`
    ha una riga per categoria del fattore e una colonna per serie.
    """
    fig, assi = plt.subplots(1, 2, figsize=(13, 4.8))
    chiavi = list(medie_totali)
    categorie_totali = [etichette_serie[k] for k in chiavi]
    assi[0].bar(
        categorie_totali,
        [medie_totali[k] for k in chiavi],
        color=[COLORE_ACCENTO, COLORE_SECONDARIO],
    )
    assi[0].set_ylim(0, 20)
    titoli_assi(assi[0], titolo_complessivo, "", etichetta_y)
    assi[0].set_axisbelow(True)

    larghezza = 0.38
    posizioni = np.arange(len(medie_per_fattore))
    colori = [COLORE_ACCENTO, COLORE_SECONDARIO]
    tratteggi = [None, "//"]
    for i, chiave in enumerate(medie_per_fattore.columns):
        sfalsamento = (i - (len(chiavi) - 1) / 2) * larghezza
        assi[1].bar(
            posizioni + sfalsamento,
            medie_per_fattore[chiave],
            width=larghezza,
            color=colori[i],
            hatch=tratteggi[i],
            edgecolor="#ffffff",
            label=etichette_serie[chiave],
        )
    assi[1].set_xticks(posizioni, medie_per_fattore.index)
    assi[1].set_ylim(0, 20)
    assi[1].legend()
    titoli_assi(assi[1], titolo_per_fattore, etichetta_fattore, etichetta_y)
    assi[1].set_axisbelow(True)
    fig.tight_layout()
    return fig

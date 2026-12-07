"""Genera le immagini dei grafici citate nel capitolo AI-03 del sito.

Uso (dalla cartella `ai-03`, con l'ambiente del capitolo):

    uv run python grafici_capitolo.py <cartella_uscita>

Lo script sceglie il backend non interattivo `Agg` prima di importare `pyplot`,
scrive i file PNG nella cartella indicata e chiude ogni figura dopo il
salvataggio. Senza argomento termina subito senza scrivere nulla.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

from eda_matplotlib import (
    MERATE,
    MILANO,
    SOGLIA_PM10,
    carica_arpa,
    carica_bank,
    carica_har,
    carica_studenti,
    figura_barre,
    figura_boxplot,
    figura_dispersione,
    figura_istogramma,
    figura_linea,
    finestra_har,
    salva_figura,
    scheda_eda,
    serie_stazione,
    stile_figura,
    titoli_assi,
)
from grafici_fuorvianti import (
    confronto_con_fattore,
    corretto_asse_da_zero,
    corretto_scale_condivise,
    fuorviante_asse_troncato,
    fuorviante_scale_disomogenee,
    istogramma_con_intervalli,
    medie_mensili,
)

# Quartetto di Anscombe (1973): quattro serie con le stesse statistiche riassuntive.
ANSCOMBE = {
    "I": (
        [10, 8, 13, 9, 11, 14, 6, 4, 12, 7, 5],
        [8.04, 6.95, 7.58, 8.81, 8.33, 9.96, 7.24, 4.26, 10.84, 4.82, 5.68],
    ),
    "II": (
        [10, 8, 13, 9, 11, 14, 6, 4, 12, 7, 5],
        [9.14, 8.14, 8.74, 8.77, 9.26, 8.10, 6.13, 3.10, 9.13, 7.26, 4.74],
    ),
    "III": (
        [10, 8, 13, 9, 11, 14, 6, 4, 12, 7, 5],
        [7.46, 6.77, 12.74, 7.11, 7.81, 8.84, 6.08, 5.39, 8.15, 6.42, 5.73],
    ),
    "IV": (
        [8, 8, 8, 8, 8, 8, 8, 19, 8, 8, 8],
        [6.58, 5.76, 7.71, 8.84, 8.47, 7.04, 5.25, 12.50, 5.56, 7.91, 6.89],
    ),
}
ASSI_IMU = ("total_acc_x", "total_acc_y", "total_acc_z")
NOMI_ASSI = ("asse x", "asse y", "asse z")
STILI_ASSI = (("-", "o"), ("--", "s"), (":", "^"))


def figura_anscombe():
    """Quattro pannelli con gli stessi limiti: stessa retta, forme diverse."""
    fig, assi = plt.subplots(2, 2, figsize=(9, 7), sharex=True, sharey=True)
    for ax, (nome, (x, y)) in zip(assi.flat, ANSCOMBE.items()):
        ax.scatter(x, y, color="#0e6b85", zorder=3)
        pendenza, intercetta = np.polyfit(x, y, 1)
        retta = np.linspace(3, 20, 2)
        ax.plot(retta, pendenza * retta + intercetta, color="#c2551f", linestyle="--")
        ax.set_title(f"Serie {nome}", fontsize=13)
        ax.set_xlim(2, 21)
        ax.set_ylim(2, 14)
        ax.set_axisbelow(True)
    for ax in assi[1]:
        ax.set_xlabel("x")
    for ax in assi[:, 0]:
        ax.set_ylabel("y")
    fig.tight_layout()
    return fig


def figura_due_pannelli():
    """`subplots(1, 2)`: barre a sinistra, linea a destra."""
    studenti = carica_studenti()
    medie = studenti.groupby("studytime")["G3"].median()
    milano = serie_stazione(carica_arpa(), MILANO).iloc[:14]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    ax[0].bar(["<2 h", "2-5 h", "5-10 h", ">10 h"], medie.to_numpy(), color="#0e6b85")
    ax[0].set_ylim(0, 20)
    titoli_assi(
        ax[0],
        "Mediana del voto G3 per tempo di studio",
        "tempo di studio settimanale",
        "G3 (punti 0-20)",
    )
    ax[1].plot(milano["data"], milano["pm10_ug_m3"], color="#0e6b85", marker="o")
    titoli_assi(
        ax[1], "PM10 dei primi quattordici giorni del 2025", "data", "PM10 (µg/m³)"
    )
    fig.autofmt_xdate(rotation=30)
    for a in ax:
        a.set_axisbelow(True)
    fig.tight_layout()
    return fig


def figura_tracce_imu(segnali, condividi: bool = True):
    """Tre assi dell'accelerazione totale per camminata e posizione seduta."""
    fig, assi = plt.subplots(1, 2, figsize=(12, 4.5), sharey=condividi)
    for ax, attivita, nome in zip(assi, (1, 4), ("camminata", "posizione seduta")):
        finestra = finestra_har(segnali, attivita)
        for colonna, etichetta, (stile, marcatore) in zip(
            ASSI_IMU, NOMI_ASSI, STILI_ASSI
        ):
            ax.plot(
                finestra["tempo_s"],
                finestra[colonna],
                linestyle=stile,
                marker=marcatore,
                markevery=8,
                markersize=4,
                linewidth=1.2,
                label=etichetta,
            )
        titoli_assi(
            ax, f"Accelerazione totale: {nome}", "tempo (s)", "accelerazione (g)"
        )

        ax.set_axisbelow(True)
    handles, labels = assi[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    return fig


def figura_due_stazioni(arpa):
    """Due serie con colore, stile di linea e marcatore distinti e legenda."""
    fig, ax = plt.subplots(figsize=(12, 4.5))
    for stazione, colore, stile, marcatore in (
        (MILANO, "#0e6b85", "-", "o"),
        (MERATE, "#c2551f", "--", "s"),
    ):
        serie = serie_stazione(arpa, stazione).iloc[:59]
        ax.plot(
            serie["data"],
            serie["pm10_ug_m3"],
            color=colore,
            linestyle=stile,
            marker=marcatore,
            markevery=3,
            markersize=5,
            label=stazione,
        )
    ax.axhline(
        SOGLIA_PM10,
        color="#0b1e2e",
        linestyle=":",
        linewidth=1.5,
        label="soglia 50 µg/m³",
    )
    ax.set_ylim(0, 180)
    ax.legend(loc="upper right")
    titoli_assi(
        ax,
        "PM10 giornaliero di gennaio e febbraio 2025 in due stazioni",
        "data",
        "PM10 (µg/m³)",
    )
    fig.autofmt_xdate(rotation=30)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig


def figura_istogrammi_a_confronto(assenze):
    """Stesse assenze con 5, 15 e 33 intervalli."""
    fig, assi = plt.subplots(1, 3, figsize=(15, 4.2), sharey=True)
    for ax, bins, titolo in zip(
        assi,
        (5, 15, 33),
        ("5 intervalli", "15 intervalli", "33 intervalli (uno per valore)"),
    ):
        ax.hist(assenze, bins=bins, range=(0, 33), color="#0e6b85", edgecolor="#ffffff")
        titoli_assi(ax, titolo, "assenze (numero di giorni)", "studenti")
        ax.set_axisbelow(True)
    fig.tight_layout()
    return fig


def figura_confondente(studenti):
    """Media di G3 per accesso a Internet, complessiva e dentro ogni categoria di Medu."""
    totale = studenti.groupby("address")["G3"].mean().round(2)
    per_scuola = studenti.groupby(["school", "address"])["G3"].mean().unstack().round(2)
    return confronto_con_fattore(
        {"R": totale["R"], "U": totale["U"]},
        per_scuola,
        etichette_serie={"R": "residenza rurale", "U": "residenza urbana"},
        etichetta_fattore="scuola",
        etichetta_y="media di G3 (punti 0-20)",
        titolo_complessivo="Voto finale medio per tipo di residenza",
        titolo_per_fattore="Lo stesso confronto dentro ciascuna scuola",
    )


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Uso: uv run python grafici_capitolo.py <cartella_uscita>")
        return 1
    uscita = Path(argv[1])
    stile_figura()
    studenti, arpa, segnali, bank = (
        carica_studenti(),
        carica_arpa(),
        carica_har(),
        carica_bank(),
    )
    assenze = studenti["absences"]
    contatti = bank["contact"].value_counts()

    grafici = {
        "grafico-01-quartetto-di-anscombe.png": figura_anscombe(),
        "grafico-02-due-pannelli-con-subplots.png": figura_due_pannelli(),
        "grafico-03-istogramma-g3.png": figura_istogramma(
            studenti["G3"],
            bins=10,
            range=(0, 20),
            titolo="Distribuzione del voto finale G3",
            etichetta_x="G3 (punti 0-20)",
            etichetta_y="studenti",
        ),
        "grafico-04-barre-mediana-g3-per-studio.png": figura_barre(
            ["<2 h", "2-5 h", "5-10 h", ">10 h"],
            studenti.groupby("studytime")["G3"].median().tolist(),
            titolo="Mediana del voto finale per tempo di studio settimanale",
            etichetta_x="tempo di studio settimanale",
            etichetta_y="mediana di G3 (punti 0-20)",
            etichette=[f"n = {n}" for n in studenti.groupby("studytime").size()],
        ),
        "grafico-05-linea-pm10-milano-con-soglia.png": figura_linea(
            serie_stazione(arpa, MILANO)["data"],
            serie_stazione(arpa, MILANO)["pm10_ug_m3"],
            titolo="PM10 giornaliero a Milano v. Senato nel 2025",
            etichetta_x="data",
            etichetta_y="PM10 (µg/m³)",
            etichetta="Milano v. Senato",
            soglia=SOGLIA_PM10,
        ),
        "grafico-06-tracce-imu-camminata-seduta.png": figura_tracce_imu(segnali),
        "grafico-07-dispersione-g1-g3.png": figura_dispersione(
            studenti["G1"],
            studenti["G3"],
            titolo="Voto finale G3 contro voto del primo periodo G1",
            etichetta_x="G1 (punti 0-20)",
            etichetta_y="G3 (punti 0-20)",
        ),
        "grafico-08-boxplot-g3-per-studio.png": figura_boxplot(
            [studenti.loc[studenti["studytime"] == k, "G3"] for k in (1, 2, 3, 4)],
            ["<2 h", "2-5 h", "5-10 h", ">10 h"],
            titolo="Distribuzione del voto G3 per tempo di studio",
            etichetta_x="tempo di studio settimanale",
            etichetta_y="G3 (punti 0-20)",
        ),
        "grafico-09-boxplot-assenze.png": figura_boxplot(
            [assenze],
            ["assenze"],
            titolo="Distribuzione delle assenze con la regola IQR",
            etichetta_x="",
            etichetta_y="assenze (numero di giorni)",
            larghezza=0.25,
        ),
        "grafico-10-due-stazioni-stili-distinti.png": figura_due_stazioni(arpa),
        "grafico-11-asse-troncato.png": fuorviante_asse_troncato(
            ["cellulare", "telefono"], contatti.tolist(), ylim=(400, 1000)
        ),
        "grafico-11b-asse-da-zero.png": corretto_asse_da_zero(
            ["cellulare", "telefono"], contatti.tolist()
        ),
        "grafico-12-scale-disomogenee.png": fuorviante_scale_disomogenee(
            *medie_mensili(MILANO), medie_mensili(MERATE)[1]
        ),
        "grafico-12b-scale-condivise.png": corretto_scale_condivise(
            *medie_mensili(MILANO), medie_mensili(MERATE)[1]
        ),
        "grafico-13-istogramma-assenze-5-intervalli.png": istogramma_con_intervalli(
            assenze, 5, (0, 32), "Assenze in 5 intervalli"
        ),
        "grafico-13b-istogramma-assenze-33-intervalli.png": istogramma_con_intervalli(
            assenze, 33, (0, 33), "Assenze in 33 intervalli, uno per valore"
        ),
        "grafico-14-correlazione-e-fattore.png": figura_confondente(studenti),
    }
    for nome, fig in grafici.items():
        salva_figura(fig, uscita / nome)
    report = scheda_eda(
        studenti, arpa, uscita / "grafico-15-scheda-eda-tre-pannelli.png"
    )
    print(f"Scritti {len(grafici) + 1} file in {uscita}")
    print(f"Valori anomali nelle assenze: {len(report['anomali_assenze'])}")
    print(f"Superamenti della soglia a Milano: {report['superamenti_milano']}")
    print(f"Figure ancora aperte: {plt.get_fignums()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

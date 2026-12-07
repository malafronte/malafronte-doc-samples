"""Scheda EDA a tre pannelli con report IQR e commento critico.

Uso (dalla cartella `ai-03`, con l'ambiente del capitolo):

    uv run python scheda_eda.py <file_uscita.png>

Lo script genera la figura `1 × 3` (istogramma delle assenze, boxplot di G3 per
tempo di studio, serie del PM10 di Milano con la soglia di 50 µg/m³), la salva
nel percorso indicato, stampa il report calcolato con la regola IQR esplicita e
redige il commento critico a partire dai numeri del report. Senza argomento
termina subito, senza scrivere file.
"""

import sys
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from eda_matplotlib import (
    SOGLIA_PM10,
    carica_arpa,
    carica_studenti,
    scheda_eda,
    stile_figura,
)


def commento_critico(report: dict) -> str:
    """Riporta i numeri del report e i limiti che ciascun grafico impone alla lettura."""
    assenze = report["assenze"]
    anomali = report["anomali_assenze"]
    distribuzione = ", ".join(
        f"{n} con {v}" for v, n in sorted(Counter(anomali).items())
    )
    tabella = report["g3_per_studytime"].set_index("studytime")
    per_studio = ", ".join(
        f"{int(classe)} -> {riga['mediana']:g} (n = {int(riga['righe'])}, "
        f"IQR = {riga['iqr']:g}, anomali = {int(riga['anomali'])})"
        for classe, riga in tabella.iterrows()
    )
    piccola = tabella["righe"].idxmin()
    superamenti = report["superamenti_milano"]
    mancanti = report["mancanti_milano"]
    riga_assenze = (
        f"Assenze: Q1 = {assenze['q1']:g}, mediana = {assenze['mediana']:g}, "
        f"Q3 = {assenze['q3']:g}, IQR = {assenze['iqr']:g}."
    )
    riga_anomali = (
        f"Valori anomali oltre la soglia {assenze['limite_superiore']:g}: "
        f"{len(anomali)} studenti ({distribuzione})."
    )
    riga_piccola = (
        f"La classe {int(piccola)} conta {int(tabella.loc[piccola, 'righe'])} studenti: "
        "le sue statistiche descrivono un gruppo piccolo."
    )
    riga_pm10 = (
        f"PM10 di Milano v. Senato: {superamenti} giorni sopra {SOGLIA_PM10:g} µg/m³ "
        f"su 365, con {mancanti} giorni senza misura "
        "(la linea si interrompe e i giorni mancanti non si sostituiscono)."
    )
    return "\n".join(
        [
            riga_assenze,
            riga_anomali,
            (
                "I valori anomali sono osservazioni da esaminare con la scuola, "
                "non errori da eliminare."
            ),
            f"Mediana di G3 per tempo di studio: {per_studio}.",
            riga_piccola,
            riga_pm10,
        ]
    )


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Uso: uv run python scheda_eda.py <file_uscita.png>")
        return 1
    stile_figura()
    uscita = Path(argv[1])
    report = scheda_eda(carica_studenti(), carica_arpa(), uscita)
    print(f"Figura salvata in {uscita}")
    print(f"Figure ancora aperte: {plt.get_fignums()}")
    print(commento_critico(report))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

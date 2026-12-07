"""Analisi esplorativa e visualizzazione dei dati con Matplotlib.

Le funzioni che producono un grafico restituiscono una `Figure` e non aprono
finestre: il salvataggio su file è separato (`salva_figura`), così i test e gli
script batch possono eseguirle anche senza interfaccia grafica. Le funzioni
statistiche sui quartili usano soltanto liste, cicli e ordinamento, per rendere
visibile il procedimento prima di confrontarlo con NumPy e Pandas.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

CARTELLA_DATASET = Path(__file__).resolve().parent.parent / "dataset"
PERCORSO_STUDENTI = (
    CARTELLA_DATASET / "uci-320-student-performance" / "student_por_estratto.csv"
)
PERCORSO_ARPA = CARTELLA_DATASET / "arpa-lombardia-aria" / "arpa_pm10_estratto.csv"
PERCORSO_HAR = CARTELLA_DATASET / "uci-240-har" / "har_segnali_estratto.csv"
PERCORSO_BANK = CARTELLA_DATASET / "uci-222-bank-marketing" / "bank_estratto.csv"

MILANO = "Milano v. Senato"
MERATE = "Merate v. Madonna di Loreto"
SOGLIA_PM10 = 50.0
FATTORE_IQR = 1.5
ATTIVITA_HAR = {
    1: "camminata",
    2: "salita scale",
    3: "discesa scale",
    4: "posizione seduta",
    5: "in piedi",
    6: "posizione distesa",
}
TEMPI_STUDIO = {
    1: "meno di 2 ore",
    2: "2-5 ore",
    3: "5-10 ore",
    4: "oltre 10 ore",
}

# Palette del sito: due colori distinti anche come stile di linea e marcatore.
COLORE_TESTO = "#0b1e2e"
COLORE_ACCENTO = "#0e6b85"
COLORE_SECONDARIO = "#c2551f"
COLORE_GRIGLIA = "#c9d6de"
STILE_STAZIONI = {
    MILANO: {"colore": COLORE_ACCENTO, "stile": "-", "marcatore": "o"},
    MERATE: {"colore": COLORE_SECONDARIO, "stile": "--", "marcatore": "s"},
}


# --- Caricamento degli estratti ---


def carica_studenti(percorso: Path = PERCORSO_STUDENTI) -> pd.DataFrame:
    """Legge l'estratto Student Performance con separatore `;` e codifica UTF-8."""
    return pd.read_csv(percorso, sep=";", encoding="utf-8")


def carica_arpa(percorso: Path = PERCORSO_ARPA) -> pd.DataFrame:
    """Legge l'estratto ARPA conservando la sigla `NA` della colonna `stato`."""
    return pd.read_csv(
        percorso,
        sep=",",
        encoding="utf-8",
        keep_default_na=False,
        na_values=["NaN"],
    )


def carica_har(percorso: Path = PERCORSO_HAR) -> pd.DataFrame:
    """Legge l'estratto dei segnali HAR: 18 finestre da 128 campioni a 50 Hz."""
    return pd.read_csv(percorso, sep=",", encoding="utf-8")


def carica_bank(percorso: Path = PERCORSO_BANK) -> pd.DataFrame:
    """Legge l'estratto Bank Marketing con separatore `;` e codifica UTF-8."""
    return pd.read_csv(percorso, sep=";", encoding="utf-8")


def finestra_har(
    segnali: pd.DataFrame, attivita: int, gruppo: str = "A"
) -> pd.DataFrame:
    """Restituisce la finestra di `attivita` registrata per `gruppo`, con indice da 0."""
    selezione = segnali[
        (segnali["attivita"] == attivita) & (segnali["gruppo"] == gruppo)
    ]
    return selezione.reset_index(drop=True)


def serie_stazione(arpa: pd.DataFrame, stazione: str = MILANO) -> pd.DataFrame:
    """Restituisce le righe di una stazione con indice da 0 e la data convertita."""
    selezione = arpa[arpa["stazione"] == stazione].reset_index(drop=True).copy()
    selezione["data"] = pd.to_datetime(selezione["data"])
    return selezione


# --- Quartili, regola IQR e binning in Python esplicito ---


def mediana(valori: list[float]) -> float:
    """Mediana di una lista non vuota: valore centrale o media dei due centrali."""
    ordinati = sorted(valori)
    n = len(ordinati)
    if n == 0:
        raise ValueError("la lista è vuota: la mediana non è definita")
    centro = n // 2
    if n % 2 == 1:
        return float(ordinati[centro])
    return (ordinati[centro - 1] + ordinati[centro]) / 2


def quartili(valori: list[float]) -> dict[str, float]:
    """Primo quartile, mediana e terzo quartile come mediane delle due metà.

    Con `n` dispari la mediana entra in entrambe le metà; con `n` pari le metà
    hanno la stessa lunghezza. Con `n` dispari il risultato coincide con quello di
    `numpy.percentile` predefinito; con `n` pari i due metodi differiscono, perché
    NumPy interpola linearmente sulla posizione `(n - 1) * p`.
    """
    ordinati = sorted(valori)
    n = len(ordinati)
    if n == 0:
        raise ValueError("la lista è vuota: i quartili non sono definiti")
    centro = n // 2
    if n % 2 == 1:
        meta_inferiore, meta_superiore = ordinati[: centro + 1], ordinati[centro:]
    else:
        meta_inferiore, meta_superiore = ordinati[:centro], ordinati[centro:]
    return {
        "q1": mediana(meta_inferiore),
        "mediana": mediana(ordinati),
        "q3": mediana(meta_superiore),
    }


def limiti_iqr(valori: list[float], k: float = FATTORE_IQR) -> dict[str, float]:
    """Quartili, intervallo interquartile e le due soglie della regola IQR."""
    q = quartili(valori)
    iqr = q["q3"] - q["q1"]
    return {
        **q,
        "iqr": iqr,
        "limite_inferiore": q["q1"] - k * iqr,
        "limite_superiore": q["q3"] + k * iqr,
    }


def outlier_iqr(valori: list[float], k: float = FATTORE_IQR) -> list[int]:
    """Posizioni dei valori fuori dalle soglie Q1 - k·IQR e Q3 + k·IQR."""
    limiti = limiti_iqr(valori, k)
    return [
        i
        for i, v in enumerate(valori)
        if v < limiti["limite_inferiore"] or v > limiti["limite_superiore"]
    ]


def istogramma(valori: list[float], k: int) -> dict[str, list[float]]:
    """Conteggi e frequenze relative in `k` intervalli uniformi.

    Ogni intervallo è chiuso a sinistra e aperto a destra, tranne l'ultimo che
    include anche il valore massimo. La somma dei conteggi è il numero di valori.
    La ricerca binaria confronta ogni valore con gli stessi estremi restituiti.
    Se minimo e massimo coincidono, tutti i valori vanno nel primo intervallo.
    """
    if k < 1:
        raise ValueError("k deve essere almeno 1")
    if not valori:
        raise ValueError("la lista è vuota: l'istogramma non è definito")
    minimo, massimo = min(valori), max(valori)
    estremi = [minimo]
    for i in range(1, k):
        quota = i / k
        if minimo < 0 < massimo:
            estremo = minimo * (1 - quota) + massimo * quota
        else:
            estremo = minimo + (massimo - minimo) * quota
        estremi.append(estremo)
    estremi.append(massimo)
    conteggi = [0] * k
    if minimo == massimo:
        conteggi[0] = len(valori)
    else:
        for valore in valori:
            sinistra, destra = 0, k - 1
            while sinistra < destra:
                centro = (sinistra + destra) // 2
                if valore < estremi[centro + 1]:
                    destra = centro
                else:
                    sinistra = centro + 1
            conteggi[sinistra] += 1
    n = len(valori)
    return {
        "conteggi": conteggi,
        "estremi": estremi,
        "frequenze_relative": [c / n for c in conteggi],
    }


def riepilogo_iqr_gruppi(
    df: pd.DataFrame, colonna_gruppo: str, colonna: str, k: float = FATTORE_IQR
) -> pd.DataFrame:
    """Per ogni categoria: righe, Q1, mediana, Q3, IQR e numero di valori anomali."""
    righe = []
    for categoria, serie in df.groupby(colonna_gruppo, sort=True)[colonna]:
        valori = serie.dropna().tolist()
        limiti = limiti_iqr(valori, k)
        anomali = [
            v
            for v in valori
            if v < limiti["limite_inferiore"] or v > limiti["limite_superiore"]
        ]
        righe.append(
            {
                colonna_gruppo: categoria,
                "righe": len(valori),
                "q1": limiti["q1"],
                "mediana": limiti["mediana"],
                "q3": limiti["q3"],
                "iqr": limiti["iqr"],
                "anomali": len(anomali),
            }
        )
    return pd.DataFrame(righe)


# --- Grafici: ogni funzione restituisce una Figure ---


def stile_figura() -> None:
    """Imposta colori e caratteri coerenti con il sito (chiamare una volta per script)."""
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
            "font.size": 12,
            "figure.facecolor": "#f7fbfd",
            "axes.facecolor": "#ffffff",
            "axes.edgecolor": COLORE_TESTO,
            "axes.labelcolor": COLORE_TESTO,
            "axes.titlecolor": COLORE_TESTO,
            "axes.grid": True,
            "grid.color": COLORE_GRIGLIA,
            "grid.linewidth": 0.8,
            "xtick.color": COLORE_TESTO,
            "ytick.color": COLORE_TESTO,
            "text.color": COLORE_TESTO,
            "legend.frameon": False,
            "figure.dpi": 100,
            "savefig.dpi": 150,
        }
    )


def titoli_assi(ax, titolo: str, etichetta_x: str, etichetta_y: str) -> None:
    ax.set_title(titolo, fontsize=13, pad=10)
    ax.set_xlabel(etichetta_x)
    ax.set_ylabel(etichetta_y)


def figura_istogramma(
    valori,
    bins: int,
    titolo: str = "Distribuzione",
    etichetta_x: str = "valore",
    etichetta_y: str = "numero di osservazioni",
    range: tuple[float, float] | None = None,
    figsize: tuple[float, float] = (8, 4.5),
):
    """Istogramma di una variabile numerica con `bins` intervalli espliciti."""
    fig, ax = plt.subplots(figsize=figsize)
    ax.hist(valori, bins=bins, range=range, color=COLORE_ACCENTO, edgecolor="#ffffff")
    titoli_assi(ax, titolo, etichetta_x, etichetta_y)
    ax.set_axisbelow(True)
    return fig


def figura_barre(
    categorie: list[str],
    valori: list[float],
    titolo: str = "Confronto per categoria",
    etichetta_x: str = "categoria",
    etichetta_y: str = "valore",
    orizzontale: bool = False,
    figsize: tuple[float, float] = (8, 4.5),
    etichette: list[str] | None = None,
):
    """Grafico a barre verticali o orizzontali; l'asse dei valori parte da 0.

    `etichette` aggiunge una scritta sopra ogni barra, per esempio la numerosità
    del gruppo, perché un valore sintetico si legge insieme alle righe che lo sostengono.
    """
    fig, ax = plt.subplots(figsize=figsize)
    posizioni = np.arange(len(categorie))
    if orizzontale:
        barre = ax.barh(posizioni, valori, color=COLORE_ACCENTO)
        ax.set_yticks(posizioni, categorie)
        ax.set_xlim(0, max(valori) * 1.15)
        titoli_assi(ax, titolo, etichetta_y, etichetta_x)
    else:
        barre = ax.bar(posizioni, valori, color=COLORE_ACCENTO)
        ax.set_xticks(posizioni, categorie)
        ax.set_ylim(0, max(valori) * 1.25)
        titoli_assi(ax, titolo, etichetta_x, etichetta_y)
    if etichette is not None:
        ax.bar_label(barre, labels=etichette, padding=3)
    ax.set_axisbelow(True)
    return fig


def figura_linea(
    x,
    y,
    titolo: str = "Serie nel tempo",
    etichetta_x: str = "tempo",
    etichetta_y: str = "valore",
    etichetta: str | None = None,
    soglia: float | None = None,
    colore: str = COLORE_ACCENTO,
    stile: str = "-",
    marcatore: str | None = None,
    figsize: tuple[float, float] = (8, 4.5),
):
    """Grafico a linee di una serie ordinata, con soglia orizzontale tratteggiata facoltativa."""
    fig, ax = plt.subplots(figsize=figsize)
    ax.plot(x, y, color=colore, linestyle=stile, marker=marcatore, label=etichetta)
    if soglia is not None:
        ax.axhline(
            soglia,
            color=COLORE_SECONDARIO,
            linestyle="--",
            linewidth=1.5,
            label=f"soglia {soglia:g}",
        )
    if etichetta or soglia is not None:
        ax.legend()
    ax.margins(x=0.01)
    titoli_assi(ax, titolo, etichetta_x, etichetta_y)
    ax.set_axisbelow(True)
    return fig


def figura_dispersione(
    x,
    y,
    titolo: str = "Relazione fra due variabili",
    etichetta_x: str = "variabile x",
    etichetta_y: str = "variabile y",
    alpha: float = 0.5,
    figsize: tuple[float, float] = (8, 4.5),
):
    """Diagramma a dispersione con trasparenza per rendere visibili le sovrapposizioni."""
    fig, ax = plt.subplots(figsize=figsize)
    ax.scatter(x, y, s=28, alpha=alpha, color=COLORE_ACCENTO, edgecolor="none")
    titoli_assi(ax, titolo, etichetta_x, etichetta_y)
    ax.set_axisbelow(True)
    return fig


def figura_boxplot(
    gruppi: list[list[float]],
    etichette: list[str],
    titolo: str = "Confronto delle distribuzioni",
    etichetta_x: str = "gruppo",
    etichetta_y: str = "valore",
    larghezza: float = 0.5,
    figsize: tuple[float, float] = (8, 4.5),
):
    """Boxplot affiancati; `gruppi` contiene una lista di valori per ogni categoria."""
    fig, ax = plt.subplots(figsize=figsize)
    ax.boxplot(
        gruppi,
        tick_labels=etichette,
        widths=larghezza,
        patch_artist=True,
        boxprops={"facecolor": "#dceef3", "edgecolor": COLORE_TESTO},
        medianprops={"color": COLORE_SECONDARIO, "linewidth": 2},
        whiskerprops={"color": COLORE_TESTO},
        capprops={"color": COLORE_TESTO},
        flierprops={
            "marker": "o",
            "markerfacecolor": "#ffffff",
            "markeredgecolor": COLORE_TESTO,
        },
    )
    titoli_assi(ax, titolo, etichetta_x, etichetta_y)
    ax.set_axisbelow(True)
    return fig


def salva_figura(fig, percorso: Path | str, dpi: int = 150) -> Path:
    """Scrive la figura su file (PNG o SVG) e la chiude per liberare memoria."""
    percorso = Path(percorso)
    percorso.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(percorso, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return percorso


# --- Problema svolto: scheda EDA a tre pannelli ---


def scheda_eda(
    studenti: pd.DataFrame, arpa: pd.DataFrame, percorso_uscita: Path | None = None
) -> dict:
    """Scheda EDA 1×3 (istogramma, boxplot, serie con soglia) e report IQR.

    La figura viene salvata soltanto se `percorso_uscita` è diverso da `None`;
    in ogni caso la funzione restituisce il report con i quartili delle assenze,
    i valori anomali e il numero di superamenti della soglia PM10.
    """
    assenze = studenti["absences"].tolist()
    limiti = limiti_iqr(assenze)
    anomali = sorted(assenze[i] for i in outlier_iqr(assenze))
    milano = serie_stazione(arpa, MILANO)
    valori = milano["pm10_ug_m3"]

    fig, assi = plt.subplots(1, 3, figsize=(15, 4.5))
    assi[0].hist(
        assenze, bins=15, range=(0, 32), color=COLORE_ACCENTO, edgecolor="#ffffff"
    )
    assi[0].axvline(limiti["limite_superiore"], color=COLORE_SECONDARIO, linestyle="--")
    titoli_assi(
        assi[0], "Assenze degli studenti", "assenze (numero di giorni)", "studenti"
    )

    fascia = studenti["studytime"]
    assi[1].boxplot(
        [studenti.loc[fascia == k, "G3"] for k in (1, 2, 3, 4)],
        tick_labels=["<2 h", "2-5 h", "5-10 h", ">10 h"],
        patch_artist=True,
        boxprops={"facecolor": "#dceef3", "edgecolor": COLORE_TESTO},
        medianprops={"color": COLORE_SECONDARIO, "linewidth": 2},
    )
    titoli_assi(
        assi[1],
        "Voto finale per tempo di studio",
        "tempo di studio settimanale",
        "G3 (punti 0-20)",
    )

    assi[2].plot(milano["data"], valori, color=COLORE_ACCENTO, label="Milano v. Senato")
    assi[2].axhline(
        SOGLIA_PM10, color=COLORE_SECONDARIO, linestyle="--", label="soglia 50 µg/m³"
    )
    assi[2].legend()
    titoli_assi(assi[2], "PM10 giornaliero a Milano nel 2025", "data", "PM10 (µg/m³)")
    for ax in assi:
        ax.set_axisbelow(True)
    fig.suptitle("Scheda EDA: Student Performance e ARPA Lombardia", fontsize=14)
    fig.tight_layout()
    if percorso_uscita is not None:
        salva_figura(fig, percorso_uscita)
    else:
        plt.close(fig)

    return {
        "assenze": limiti,
        "anomali_assenze": anomali,
        "g3_per_studytime": riepilogo_iqr_gruppi(studenti, "studytime", "G3"),
        "superamenti_milano": int((valori > SOGLIA_PM10).sum()),
        "mancanti_milano": int(valori.isna().sum()),
    }

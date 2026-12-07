# LAB-AI-03 — Esplorazione, pulizia, quartili e audit visivo di un dataset

Starter del laboratorio guidato **LAB-AI-03** della Curvatura AI (terza, indirizzo informatico).
Il laboratorio applica il capitolo AI-03 — Analisi esplorativa e visualizzazione dei dati con
Matplotlib a due estratti reali: **ARPA Lombardia** (PM10 giornaliero con valori mancanti) e
**UCI #320 Student Performance**.

## Struttura

```text
lab-ai-03/
├── pyproject.toml        # ambiente del laboratorio (Matplotlib, NumPy, Pandas, pytest, Ruff)
├── uv.lock               # versioni bloccate
├── src/
│   └── audit_lab.py      # STARTER: le funzioni da completare sollevano NotImplementedError
├── soluzioni/
│   └── audit_lab.py      # soluzione di riferimento: le dieci funzioni completate
└── tests/
    └── test_lab_03.py    # casi pubblici LABAI03-01 … LABAI03-10
```

I dataset sono quelli della cartella `../dataset/` (schede `DATASET_CARD.md` incluse).

## Comandi

Dalla cartella `lab-ai-03/`:

```powershell
uv sync --frozen
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

**Esito atteso con lo starter incompleto:** `pytest` riporta `10 failed` (ogni test si ferma su
`NotImplementedError`); `ruff check .` e `ruff format --check .` terminano senza errori.

**Esito atteso a completamento avvenuto:** `10 passed` e i controlli Ruff senza errori.

**Soluzione di riferimento.** `soluzioni/audit_lab.py` è una possibile realizzazione completa delle dieci funzioni.
La suite la verifica senza sostituire lo starter in `src/`:

```powershell
uv run pytest -q -o pythonpath=soluzioni
```

**Esito atteso con la soluzione di riferimento:** `10 passed`.

## Che cosa si completa

Le funzioni di `src/audit_lab.py` seguite da `NotImplementedError`:

1. `carica_arpa`, `carica_studenti` — caricamento con separatore, codifica e regole per i valori mancanti;
2. `ispeziona`, `conta_sentinelle`, `rimuovi_mancanti` — ispezione iniziale e pulizia;
3. `quartili`, `outlier_iqr`, `istogramma` — calcolo esplicito su liste (senza funzioni statistiche di NumPy o Pandas);
4. `scheda_audit` — tabella delle categorie sottorappresentate;
5. `figura_eda` — scheda grafica a tre pannelli salvata su file PNG senza aprire finestre.

Il contratto di ogni funzione è nel docstring; i casi pubblici indicano i valori attesi sui dati reali.
La scheda di lavoro stampabile e la nota di audit etico si compilano nella pagina del laboratorio sul sito.

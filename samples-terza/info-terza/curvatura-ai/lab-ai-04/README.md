# LAB-AI-04 — Dal classificatore esplicito k-NN alla matrice di confusione

Starter del laboratorio guidato della tappa AI-04 della Curvatura AI. Lo
studente completa le funzioni di `src/knn_lab.py` seguendo i contratti nei
docstring e verifica il lavoro con i casi pubblici `LABAI04-01…LABAI04-12`.

## Contenuto della cartella

```text
lab-ai-04/
├── pyproject.toml          # dipendenze e configurazione pytest (pythonpath = src)
├── uv.lock                 # versioni fissate (CPython 3.15, NumPy 2.5, Pandas 3.1, scikit-learn 1.9)
├── src/
│   └── knn_lab.py          # starter: funzioni e classe da completare (NotImplementedError)
├── soluzioni/
│   └── knn_lab.py          # soluzione di riferimento completa, da consultare dopo il tentativo
└── tests/
    └── test_lab_04.py      # 12 casi pubblici LABAI04-01…LABAI04-12
```

## Comandi di verifica

Dalla cartella `lab-ai-04/`:

```powershell
uv sync --frozen
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

Con lo starter incompleto `uv run pytest -q` riporta `12 failed`, perché ogni
test si ferma su `NotImplementedError`: è l'esito atteso prima del lavoro.
A completamento avvenuto l'esito atteso è `12 passed` e i due controlli di
Ruff senza errori.

La soluzione di riferimento si verifica senza toccare lo starter:

```powershell
uv run pytest -q -o pythonpath=soluzioni
```

## Note didattiche

- I due estratti usati sono `dataset/uci-240-har/har_feature_estratto.csv`
  (216 finestre, gruppi A e B in train, C in test secondo la colonna `split`
  della fonte) e `dataset/uci-222-bank-marketing/bank_estratto.csv` (1500
  righe, 169 `yes`, colonna `duration` nota solo a telefonata conclusa).
- La separazione per soggetto evita il *data leakage*: le finestre di un
  soggetto non compaiono mai sia in addestramento sia in prova.
- La normalizzazione *min-max* si calcola soltanto sul train e si applica
  identica al test: ricalcolarla sul test è un secondo caso di *leakage*.
- Il confronto con `KNeighborsClassifier` di scikit-learn usa
  `metric="euclidean"` e `algorithm="brute"`: sulle stesse feature normalizzate
  le predizioni coincidono con quelle della classe `ClassificatoreKNN`.

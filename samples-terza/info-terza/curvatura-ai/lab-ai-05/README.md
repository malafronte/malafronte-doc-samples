# LAB-AI-05 — Applicazione con modello pre-addestrato, test double e verifica

Starter deliberatamente incompleto per il laboratorio guidato della tappa
`AI-05` della Curvatura AI. Lo studente completa le funzioni e i metodi
marcati con `NotImplementedError` in `src/servizio_ai.py`, seguendo i
contratti descritti nei docstring, e li verifica con i dodici test pubblici
`LABAI05-01 … LABAI05-12` in `tests/test_lab_05.py`.

## Comandi

Dalla cartella `lab-ai-05/`:

```powershell
uv sync --frozen
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

**Esito atteso con lo starter incompleto:** `uv run pytest -q` riporta
`11 failed, 1 passed`: il caso `LABAI05-01` verifica la configurazione già
fornita. I due controlli di Ruff terminano senza errori.

Alla fine della fase 3 si esegue `uv run pytest -q -k "not labai05_12"`:
i primi undici test passano, mentre la griglia del caso `LABAI05-12` si completa
nella fase 6. **Esito atteso a completamento avvenuto:** `12 passed` e i
controlli di Ruff senza errori.

La **soluzione di riferimento** si trova in `soluzioni/servizio_ai.py`, è
una possibile realizzazione da consultare dopo il tentativo autonomo e si
verifica senza toccare lo starter:

```powershell
uv run pytest -q -o pythonpath=soluzioni
```

## Configurazione locale (opzionale, per la prova su provider reale)

I test non usano la rete e non richiedono alcun file `.env`. L'estratto SMS
resta nella prova offline: le sostituzioni dei recapiti non eliminano nomi
propri e contenuti privati. Se il docente abilita una prova su un provider
reale, si usa il lotto sintetico della fase 5 del laboratorio. Per configurare
il servizio si crea un file `.env` locale copiando `.env.example` e sostituendo
i segnaposto:

```text
AI_BASE_URL=https://api.example.org/v1
AI_MODEL=nome-modello
AI_API_KEY=INSERIRE_CHIAVE_PERSONALE
```

Il file `.env` è escluso da Git tramite `.gitignore` e non va mai
committato; `.env.example` contiene soltanto segnaposto ed è l'unico dei
due file versionato. Se una chiave compare in un commit o in una
condivisione, va revocata subito presso il fornitore e rigenerata.

## Dataset

I tre estratti usati dal laboratorio si trovano nella cartella
`dataset/` della Curvatura AI nel repository degli esempi:

- `uci-331-sentiment/sentiment_estratto.csv` (180 frasi) e
  `uci-331-sentiment/sentiment_controllo.csv` (60 frasi di controllo
  disgiunte), per il servizio di sentiment e la griglia delle allucinazioni;
- `uci-228-sms-spam/sms_spam_estratto.csv` (400 messaggi, 52 spam), per il
  confronto con il filtro lessicale esplicito.

Le schede `DATASET_CARD.md` delle rispettive cartelle documentano fonte,
licenza, selezione e limiti.

# Starter — Primo progetto AI (AI-06)

Scheletro comune ai cinque domini del progetto: architettura a strati
dietro il protocollo `ProtocolloModello`, caricamento validato dei dati,
test double per le prove offline, persistenza JSON atomica e i dodici
casi pubblici di accettazione `AI-A01`–`AI-A12`. Lo starter è
deliberatamente **incompleto**: non contiene la soluzione di alcun
dominio; le classi di dominio, il collegamento fra gli strati e la
variante personale sono lavoro autonomo secondo la consegna.

## Stato iniziale

Il comando di stato elenca le operazioni fornite e quelle da completare:

```powershell
uv sync --frozen
uv run python -m progetto_ai stato
```

Esito iniziale previsto per la suite di accettazione: `8 failed`
(casi AI-A04–AI-A11, con `NotImplementedError`) e `4 passed`
(casi AI-A01, AI-A02, AI-A03 e AI-A12, che verificano l'infrastruttura
fornita). I controlli di Ruff terminano senza errori.

## Comandi di verifica

Dalla cartella `starter-primo-progetto-ai`:

```powershell
uv lock --check
uv sync --frozen
uv run --frozen pytest -q
uv run ruff check .
uv run ruff format --check .
uv run python -m progetto_ai stato
```

## Struttura e lavoro previsto

| Percorso | Stato | Lavoro dello studente |
|---|---|---|
| `src/progetto_ai/__init__.py` | Fornito | Conservare l'importazione senza effetti collaterali |
| `src/progetto_ai/dominio.py` (eccezioni, protocollo, configurazione) | Fornito | Non modificare: è il contratto condiviso |
| `src/progetto_ai/interfaccia.py` (`stato`, smistamento) | Fornito in parte | Completare `analizza` nella tappa AI-M5 |
| `src/progetto_ai/__main__.py` | Fornito | Conservare il punto d'ingresso |
| `src/progetto_ai/dati.py` (`carica_tabella`) | Da completare | Tappa AI-M2, casi AI-A04 e AI-A05 |
| `src/progetto_ai/persistenza.py` (`salva_json`, `carica_json`) | Da completare | Tappa AI-M2, caso AI-A10 |
| `src/progetto_ai/adattatore.py` (`StubModello`, client) | Da completare | Tappa AI-M4, caso AI-A06 |
| `src/progetto_ai/servizio.py` (`elabora_lotto`, `elabora_e_salva`) | Da completare | Tappe AI-M4 e AI-M5, casi AI-A09 e AI-A11 |
| `src/progetto_ai/validazione.py` (`estrai_json`, `valida_risposta`) | Da completare | Tappa AI-M5, casi AI-A07 e AI-A08 |
| `tests/test_accettazione_pubblici.py` (AI-A01–AI-A12) | Forniti | Farli passare, aggiungere almeno tre casi propri motivati |
| `DATASET_CARD.md` | Template | Compilarlo nella tappa AI-M1 per l'estratto scelto |
| moduli di dominio propri | Da creare | Classi del dominio scelto, strategie e UML (AI-R02–AI-R04) |
| `dati/` | Da creare per gli estratti locali | Copia ignorata da Git e documentata in `DATASET_CARD.md` |

Prima di copiare un estratto, `git check-ignore -v -- dati/nome-estratto.csv`
deve mostrare la regola `/dati/`; `git ls-files -- dati/` deve restituire un
elenco vuoto. Nel repository si registrano la fonte e l'impronta; per le
prove condivise si usano casi sintetici privi di dati personali.

AI-A04 e AI-A05 verificano `carica_tabella` con CSV sintetici in tutti i
domini. Il comando `analizza` usa il caricatore del dominio: CSV per gli
estratti tabellari e i casi sintetici del tutor, NPZ tramite un caricatore
dedicato per Fashion-MNIST.

In AI-M4 si verifica lo stub con AI-A06; AI-A09 e AI-A11 sono prove
d'integrazione da eseguire in AI-M5, quando è disponibile anche la validazione.
AI-A12 controlla le regole di esclusione, i file tracciati (in una copia Git)
e i segnaposto del modello `.env.example`. Un `.env` locale ignorato è ammesso;
la verifica dei valori nei sorgenti e nella cronologia fa parte di AI-R12.

Il contributo dello starter (contratti, casi pubblici, comando di stato)
è dichiarato nella rubrica della consegna e non sostituisce
progettazione, integrazione e spiegazione personale.

## Ambiente

CPython `>=3.13` con `numpy`, `pandas` e `python-dotenv`; `pytest` e
`ruff` nel gruppo di sviluppo. I domini che richiedono grafici,
immagini o `scikit-learn` aggiungono le dipendenze con `uv add`,
motivandole nel README. La suite non usa la rete: i casi pubblici
creano i propri file di prova temporanei.

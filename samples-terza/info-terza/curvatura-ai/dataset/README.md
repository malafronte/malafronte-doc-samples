# Dataset della Curvatura Intelligenza Artificiale

Gli estratti di AI-00 si usano offline nei progetti Python del corso. Le schede documentano fonti, licenze, trasformazioni, schema, distribuzioni e limiti. I file tabellari sono CSV in UTF-8 senza BOM. Il file Fashion-MNIST è un archivio binario NumPy.

| Estratto | Uso didattico | Scheda |
| --- | --- | --- |
| HAR, segnali e feature | Finestre IMU, calcolo vettoriale e valutazione con gruppi distinti | [UCI #240](uci-240-har/DATASET_CARD.md) |
| Bank Marketing | Pulizia di sentinelle, analisi di classi sbilanciate e audit per sottogruppi | [UCI #222](uci-222-bank-marketing/DATASET_CARD.md) |
| Student Performance | Distribuzioni dei voti originali, valori anomali nelle assenze e confronto fra residenze urbane e rurali | [UCI #320](uci-320-student-performance/DATASET_CARD.md) |
| PM10 | Serie giornaliere con lacune e picchi osservati | [ARPA Lombardia](arpa-lombardia-aria/DATASET_CARD.md) |
| Sentiment | Classificazione di frasi inglesi originali su tre domini con controllo distinto | [UCI #331](uci-331-sentiment/DATASET_CARD.md) |
| SMS Spam | Baseline a parole chiave e metriche per classi sbilanciate | [UCI #228](uci-228-sms-spam/DATASET_CARD.md) |
| MovieLens e Fashion-MNIST | Raccomandazione per contenuto e classificazione di immagini su CPU | [Domini AI-06](domini-ai-06/DATASET_CARD.md) |

## Verifica degli estratti

Dalla cartella di questo README, eseguire il comando seguente. uv usa un ambiente isolato e può scaricare la dipendenza dichiarata alla prima esecuzione. Con la dipendenza in cache si può aggiungere `--offline` dopo `run`.

```powershell
uv run --script verifica_dataset.py
```

Lo script legge gli estratti locali, controlla schema, dimensione, conteggi, relazioni fra file e firme SHA-256 dichiarate nelle schede. L'ultima riga attesa inizia con `OK: 10 file`. Gli schemi attesi escludono colonne con identificativi personali diretti. Le schede documentano la selezione delle colonne e delle righe, la codifica delle sentinelle e il mascheramento dei recapiti riconosciuti negli SMS. Lo script verifica anche la varietà dei voti e delle assenze e l'assenza del segnaposto testuale `[omesso]` nei CSV.

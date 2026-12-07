# Dati sensori aria dal 2018

## 1. Identificazione e fonte

[Open Data Regione Lombardia, Dati sensori aria dal 2018](https://www.dati.lombardia.it/d/g2hp-ar79), misure fornite da ARPA Lombardia. I [metadati del dataset](https://www.dati.lombardia.it/api/views/g2hp-ar79.json) dichiarano [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Le denominazioni delle stazioni derivano dall'[anagrafica ufficiale](https://www.dati.lombardia.it/d/ib47-atvt).

Estrazione del 7 dicembre 2026.

## 2. Criterio di estrazione

La fonte regionale contiene più inquinanti e cinque colonne. La query SODA isola 725 righe originali dei sensori PM10 10320 e 6929 nell'anno solare 2025 e seleziona quattro colonne (`idsensore`, `data`, `valore`, `stato`). L'estratto aggiunge il nome della stazione e materializza i cinque giorni senza riga sorgente per ottenere un calendario giornaliero per stazione. L'estratto rappresenta con `NaN` i giorni assenti e le 15 misure non disponibili indicate dalla sentinella originale `-9999`. Lo stato permette di distinguere una riga di fonte priva di misura da un giorno senza riga. CSV in UTF-8 senza BOM, con separatore `,`.

| File | Righe × colonne o forma | Celle mancanti | `unknown` | `pdays=-1` | Distribuzioni e controlli |
| --- | --- | --- | --- | --- | --- |
| arpa_pm10_estratto.csv | 730 × 5 | 20 | 0 | 0 | PM10 > 50: 53; giorni assenti: 5 |

Le righe dei CSV sono contate al netto dell'intestazione. Il conteggio delle celle mancanti comprende le celle vuote e il valore testuale `NaN`. Le percentuali usano come denominatore le righe del file o, per Fashion-MNIST, le 400 etichette.

Valori SHA-256 dei file distribuiti:

```text
cc784da235e08970d46b620e3a797eecfb87f1caa5e3c01231fd4c3a6b7c22fb  arpa_pm10_estratto.csv
```

## 3. Dizionario delle colonne

| Campo | Tipo e dominio |
| --- | --- |
| `data` | Data locale di riferimento nel formato ISO AAAA-MM-GG. |
| `sensore`, `stazione` | Codice strumentale e nome della stazione di Milano v. Senato o Merate v. Madonna di Loreto. |
| `pm10_ug_m3` | Media giornaliera reale in µg/m³, con `NaN` per dato mancante. |
| `stato` | `VA` o `NA` dalla fonte, oppure `assente` per un giorno senza record. |

## 4. Limiti, rischi e note etiche

Due stazioni documentano due contesti locali. Un picco sopra 50 µg/m³ resta un valore osservato da esaminare insieme allo stato e al contesto temporale. L'estratto mantiene le lacune e omette l'identificativo dell'operatore. In una previsione, le osservazioni future vanno separate da quelle usate per l'addestramento.

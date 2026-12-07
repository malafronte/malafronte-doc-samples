# Human Activity Recognition Using Smartphones

## 1. Identificazione e fonte

[UCI #240, Human Activity Recognition Using Smartphones](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones), versione 1.0, distribuzione UCI [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Il README nell'archivio richiede l'uso non commerciale e l'attribuzione. A questo estratto didattico si applica anche tale vincolo. Citazione: D. Anguita, A. Ghio, L. Oneto, X. Parra e J. L. Reyes-Ortiz, *A Public Domain Dataset for Human Activity Recognition Using Smartphones*, ESANN 2013.

Estrazione del 7 dicembre 2026.

## 2. Criterio di estrazione

UCI distribuisce 10.299 finestre, 561 feature e 30 soggetti, con partizione per soggetto. L'estratto conserva tre gruppi ricodificati, due del train originale e uno del test originale. Per ciascun gruppo e attività si conserva la prima finestra nei segnali e si prendono fino a 12 finestre nella tabella delle feature, con passo di tre nella sequenza. Le feature sono 18 indicatori selezionati dalle 561 feature originali. I segnali sono letture a 50 Hz con 128 valori per finestra e asse. L'archivio UCI #240 fornisce finestre già filtrate e segmentate, perciò l'estratto conserva le letture di quelle finestre, a monte dell'aggregazione in feature. CSV in UTF-8 senza BOM, con separatore `,`.

| File | Righe × colonne o forma | Celle mancanti | `unknown` | `pdays=-1` | Distribuzioni e controlli |
| --- | --- | --- | --- | --- | --- |
| har_segnali_estratto.csv | 2304 × 12 | 0 | 0 | 0 | 1: 384/2304 (16.67%), 2: 384/2304 (16.67%), 3: 384/2304 (16.67%), 4: 384/2304 (16.67%), 5: 384/2304 (16.67%), 6: 384/2304 (16.67%); test: 768/2304 (33.33%), train: 1536/2304 (66.67%) |
| har_feature_estratto.csv | 216 × 22 | 0 | 0 | 0 | 1: 36/216 (16.67%), 2: 36/216 (16.67%), 3: 36/216 (16.67%), 4: 36/216 (16.67%), 5: 36/216 (16.67%), 6: 36/216 (16.67%); test: 72/216 (33.33%), train: 144/216 (66.67%) |

Le righe dei CSV sono contate al netto dell'intestazione. Il conteggio delle celle mancanti comprende le celle vuote e il valore testuale `NaN`. Le percentuali usano come denominatore le righe del file o, per Fashion-MNIST, le 400 etichette.

Valori SHA-256 dei file distribuiti:

```text
5a79a1a8291d7ddc463e0c1c890acc6de088fadb3deb658a05c16e54b02181ab  har_segnali_estratto.csv
d4ea89721590994304300f702f4cdb41912929ffdd08400422bc55a7e5367373  har_feature_estratto.csv
```

## 3. Dizionario delle colonne

| Campo | Tipo e dominio |
| --- | --- |
| `finestra` | Intero, identificativo locale, condiviso dai due file. |
| `gruppo` | Categoria A, B o C, senza codice originale del partecipante. |
| `split` | Categoria `train` o `test`. |
| `attivita` | Intero da 1 a 6. Nell'ordine, camminata, salita e discesa delle scale, posizione seduta, in piedi e distesa. |
| `campione`, `tempo_s` | Indice intero da 0 a 127 e tempo relativo in secondi, a passo 0,02 s. |
| `total_acc_x`, `total_acc_y`, `total_acc_z` | Accelerazione totale sui tre assi, valori reali in multipli di g. |
| `body_gyro_x`, `body_gyro_y`, `body_gyro_z` | Velocità angolare sui tre assi, valori reali in rad/s. |
| `tBodyAcc-mean()-X/Y/Z`, `tBodyAcc-std()-X/Y/Z` | Medie e deviazioni standard per asse, normalizzate da UCI in [-1, 1], per l'accelerazione del corpo. La notazione X/Y/Z indica tre colonne distinte. |
| `tGravityAcc-mean()-X/Y/Z`, `tGravityAcc-std()-X/Y/Z` | Sei indicatori normalizzati per l'accelerazione gravitazionale. |
| `tBodyGyro-mean()-X/Y/Z`, `tBodyGyro-std()-X/Y/Z` | Sei indicatori normalizzati per la velocità angolare. |

## 4. Limiti, rischi e note etiche

Le finestre UCI possono condividere campioni per la sovrapposizione originaria del 50%. Un nuovo split casuale per riga può trasferire caratteristiche dello stesso segnale o soggetto dal train al test. Si conserva lo split fornito e si escludono identificativi di gruppo e finestra dalle feature del modello. Tre soggetti e un solo dispositivo limitano la generalizzazione. L'estratto omette i codici originali, i metadati demografici e i riferimenti alle registrazioni video. Le sequenze restano collegabili al corpus pubblico e servono alla sola attività didattica.

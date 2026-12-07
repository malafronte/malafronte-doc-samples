# Bank Marketing

## Fonte e licenza

[UCI #222, Bank Marketing](https://archive.ics.uci.edu/dataset/222/bank+marketing), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Citazione: S. Moro, P. Cortez e P. Rita, *A Data-Driven Approach to Predict the Success of Bank Telemarketing*, Decision Support Systems 62, 2014, pp. 22–31.

## Provenienza e selezione

Il file deriva dalle 41.188 osservazioni di `bank-additional.csv`. Il campionamento casuale senza reinserimento, stratificato per `y`, usa il seme `20261207` e conserva 1.500 osservazioni e tutte le 21 colonne. Le risposte positive sono 169 (11,27%) e quelle negative 1.331 (88,73%). Il CSV usa il separatore `;` e la codifica UTF-8 senza BOM.

## Dizionario delle colonne

| Colonna | Significato |
| --- | --- |
| `age` | Età in anni, da 20 a 88 nell'estratto. |
| `job`, `marital`, `education` | Professione, stato civile e livello di istruzione. |
| `default`, `housing`, `loan` | Insolvenza, mutuo abitativo e prestito personale. |
| `contact` | Canale dell'ultimo contatto, `cellular` o `telephone`. |
| `month`, `day_of_week` | Mese e giorno della settimana dell'ultimo contatto. |
| `duration` | Durata dell'ultimo contatto in secondi. |
| `campaign` | Numero di contatti per il cliente nella campagna corrente, incluso l'ultimo. |
| `pdays` | Giorni dall'ultimo contatto nelle campagne precedenti. Il valore `999` della fonte diventa `-1` e indica che il cliente non era stato contattato. |
| `previous` | Numero di contatti per il cliente prima della campagna corrente. |
| `poutcome` | Esito della campagna precedente, `failure`, `success` o `nonexistent`. |
| `emp.var.rate`, `nr.employed` | Tasso di variazione dell'occupazione e numero di occupati. |
| `cons.price.idx`, `cons.conf.idx` | Indici dei prezzi e della fiducia dei consumatori. |
| `euribor3m` | Tasso Euribor a tre mesi. |
| `y` | Esito della campagna corrente, `yes` se il cliente ha sottoscritto il deposito a termine, `no` altrimenti. |

Il valore originale `unknown` compare in `job` (12), `marital` (6), `education` (68), `default` (288), `housing` (38) e `loan` (38). In `bank-additional.csv`, `contact` e `poutcome` hanno i domini indicati nella tabella e contengono zero `unknown`. La categoria `nonexistent` di `poutcome` compare 1.282 volte e indica l'assenza di un esito precedente. La sentinella `-1` di `pdays` compare 1.437 volte.

La durata della telefonata diventa disponibile alla fine del contatto. Il momento in cui si vuole ottenere la previsione determina quindi se `duration` è una variabile utilizzabile. I confronti per età, professione o istruzione devono riportare la numerosità di ciascun gruppo.

## Conteggi verificati

| File | Righe × colonne | Celle assenti | Celle `unknown` | `pdays` = `-1` | Distribuzione |
| --- | --- | --- | --- | --- | --- |
| bank_estratto.csv | 1500 × 21 | 0 | 450 | 1437 | no: 1331/1500 (88.73%), yes: 169/1500 (11.27%) |

## SHA-256

```text
5905fed61480f7869872cdd41f54cbf3a612304d10ec201b0415e90770bae000  bank_estratto.csv
```

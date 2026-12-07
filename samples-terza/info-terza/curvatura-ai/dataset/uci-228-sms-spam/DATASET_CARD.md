# SMS Spam Collection

## Fonte e licenza

[UCI #228, SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Citazione: T. A. Almeida, J. M. Gómez Hidalgo e A. Yamakami, *Contributions to the Study of SMS Spam Filtering: New Collection and Results*, ACM DocEng 2011.

## Selezione e schema

Il campionamento per classe produce 400 SMS distinti all'interno di ciascuna classe dopo il mascheramento. Le 348 righe `ham` contengono messaggi legittimi e le 52 righe `spam` messaggi indesiderati (13,00%). Il testo originale è in inglese.

| Colonna | Significato |
| --- | --- |
| `classe` | Etichetta UCI, `ham` o `spam`. |
| `testo` | Messaggio in inglese con mascheramento mirato dei recapiti riconosciuti. |

Le espressioni regolari sostituiscono i numeri telefonici e i codici di contatto riconosciuti con `<TEL>`, gli indirizzi web con `<URL>` e gli indirizzi di posta elettronica con `<EMAIL>`. Nell'estratto compaiono 36 sostituzioni `<TEL>`, 9 `<URL>` e 0 `<EMAIL>`. Le parole, le abbreviazioni e la punteggiatura al di fuori dei pattern riconosciuti restano come nella fonte.

Le regex riconoscono forme testuali di recapito. L'estratto è destinato allo studio della classificazione e le frequenze delle classi dipendono dal campionamento.

## Conteggi verificati

| File | Righe × colonne | Celle assenti | Celle `unknown` | `pdays` = `-1` | Distribuzione |
| --- | --- | --- | --- | --- | --- |
| sms_spam_estratto.csv | 400 × 2 | 0 | 0 | 0 | ham: 348/400 (87.00%), spam: 52/400 (13.00%) |

## SHA-256

```text
69f1509873a644c38307dfa19c8f45f8265506c8e628ca8a1cfb006b811ee5bf  sms_spam_estratto.csv
```

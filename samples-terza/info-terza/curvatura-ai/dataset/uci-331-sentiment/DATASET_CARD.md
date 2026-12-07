# Sentiment Labelled Sentences

## Fonte e licenza

[UCI #331, Sentiment Labelled Sentences](https://archive.ics.uci.edu/dataset/331/sentiment+labelled+sentences), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Citazione richiesta dalla fonte: D. Kotzias, M. Denil, N. de Freitas e P. Smyth, *From Group to Individual Labels Using Deep Features*, KDD 2015.

## Selezione e schema

Il CSV principale contiene 180 frasi e il CSV di controllo ne contiene 60. Il campionamento bilancia le etichette dentro ciascuno dei tre domini, Amazon, IMDb e Yelp. Il CSV principale contiene 30 frasi per coppia dominio–etichetta e il controllo ne contiene 10. I due file sono disgiunti anche confrontando le frasi senza distinguere maiuscole e minuscole e ignorando gli spazi ai bordi. Quella normalizzazione serve soltanto a confrontare le frasi. Il testo inglese scritto nei CSV conserva caratteri, punteggiatura e spazi della fonte.

| Colonna | Significato |
| --- | --- |
| `fonte` | Dominio della recensione, `Amazon`, `IMDb` o `Yelp`. |
| `testo` | Frase originale in inglese. |
| `sentiment` | Etichetta UCI, `0` negativa o `1` positiva. |

I due estratti consentono di sviluppare e verificare una classificazione su testi distinti. Le etichette originali sono binarie. Un'analisi di sarcasmo, ambiguità o allucinazioni richiede un controllo motivato degli esempi perché il corpus non annota questi fenomeni.

## Conteggi verificati

| File | Righe × colonne | Celle assenti | Celle `unknown` | `pdays` = `-1` | Distribuzione |
| --- | --- | --- | --- | --- | --- |
| sentiment_estratto.csv | 180 × 3 | 0 | 0 | 0 | 0: 90/180 (50.00%), 1: 90/180 (50.00%); Amazon/0: 30/180 (16.67%), Amazon/1: 30/180 (16.67%), IMDb/0: 30/180 (16.67%), IMDb/1: 30/180 (16.67%), Yelp/0: 30/180 (16.67%), Yelp/1: 30/180 (16.67%) |
| sentiment_controllo.csv | 60 × 3 | 0 | 0 | 0 | 0: 30/60 (50.00%), 1: 30/60 (50.00%); Amazon/0: 10/60 (16.67%), Amazon/1: 10/60 (16.67%), IMDb/0: 10/60 (16.67%), IMDb/1: 10/60 (16.67%), Yelp/0: 10/60 (16.67%), Yelp/1: 10/60 (16.67%) |

## SHA-256

```text
ca3d0420dc3d03e284aa532db504f0e76ae4f9626a456dd6abe6d0e830a14105  sentiment_estratto.csv
5a4077021bfbeb290c2e4717a707f4a3cbf79ee7f992a2e5881d7428e1c9f967  sentiment_controllo.csv
```

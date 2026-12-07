# Student Performance

## Fonte e licenza

[UCI #320, Student Performance](https://archive.ics.uci.edu/dataset/320/student+performance), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Citazione: P. Cortez e A. Silva, *Using Data Mining to Predict Secondary School Student Performance*, FUBUTEC 2008, pp. 5–12.

## Provenienza e selezione

Il file deriva da `student-por.csv`, relativo alla materia Portoghese. Conserva tutte le 649 osservazioni nell'ordine della fonte e seleziona 18 colonne. Il CSV usa il separatore `;` e la codifica UTF-8 senza BOM. I valori delle colonne selezionate sono quelli originali.

## Dizionario delle colonne

| Colonna | Significato e valori |
| --- | --- |
| `school` | Scuola, `GP` (Gabriel Pereira) o `MS` (Mousinho da Silveira). |
| `sex` | Sesso registrato dalla fonte, `F` o `M`. |
| `address` | Tipo di residenza, `U` (urbana, 452 righe) o `R` (rurale, 197 righe). |
| `famsize` | Dimensione del nucleo familiare, `LE3` (fino a tre persone) o `GT3` (oltre tre). |
| `Medu`, `Fedu` | Istruzione della madre e del padre. Codici da 0 (nessuna) a 4 (superiore), con 1 per il primo ciclo di base, 2 per i cicli successivi di base e 3 per la secondaria. |
| `reason` | Motivo della scelta della scuola, `home` (vicinanza), `reputation` (reputazione), `course` (offerta formativa) o `other` (altro). |
| `studytime` | Tempo di studio settimanale in quattro classi originali. I codici da 1 a 4 indicano meno di 2 ore, 2–5 ore, 5–10 ore e oltre 10 ore. |
| `failures` | Codice UCI per gli insuccessi scolastici precedenti, tra 0 e 3 nel file. |
| `schoolsup`, `famsup` | Sostegno scolastico aggiuntivo e sostegno familiare, `yes` o `no`. |
| `activities`, `higher`, `internet` | Attività extracurricolari, intenzione di proseguire gli studi e accesso a Internet a casa, `yes` o `no`. |
| `absences` | Numero di assenze scolastiche, da 0 a 32 nel file, con 24 valori distinti. |
| `G1`, `G2`, `G3` | Voti del primo periodo, del secondo periodo e voto finale, su scala 0–20. Nel file ciascuna colonna va da 0 a 19 e ha rispettivamente 17, 16 e 17 valori distinti. |

Gli esercizi possono confrontare le distribuzioni dei voti, individuare valori anomali nelle assenze con l'intervallo interquartile e confrontare sottogruppi. Le osservazioni riguardano due scuole portoghesi. Per un modello che formula una previsione prima dei periodi valutativi, i voti di quei periodi non sono ancora disponibili.

## Conteggi verificati

| File | Righe × colonne | Celle assenti | Celle `unknown` | `pdays` = `-1` | Distribuzione |
| --- | --- | --- | --- | --- | --- |
| student_por_estratto.csv | 649 × 18 | 0 | 0 | 0 | — |

## SHA-256

```text
9b31c6e7883e55ddb65579fec43d84701c86100d917ff38342652977f364a6fd  student_por_estratto.csv
```

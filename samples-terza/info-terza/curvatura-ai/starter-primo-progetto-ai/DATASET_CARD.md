# DATASET_CARD — Primo progetto AI (template da compilare)

Questa scheda accompagna il dataset **effettivamente usato dal proprio
progetto** e va completata nella tappa AI-M1, prima di scrivere il codice
di caricamento. Per gli estratti del catalogo didattico si documentano
la **copia locale** ignorata da Git e l'uso previsto. Per il tutor si
documenta il file sintetico con domande e risposte attese, usato solo per
la valutazione. Le schede complete delle fonti sono in `dataset/`.

## 1. Identificazione e uso nel progetto

| Campo | Compilazione |
| --- | --- |
| Nome del dominio scelto | `(raccomandatore / classificatore testuale / chatbot / monitor ambientale / classificatore di immagini)` |
| Estratto usato | `(nome del file, per esempio sentiment_estratto.csv)` |
| Scheda della fonte nel catalogo | `(link al file DATASET_CARD.md del catalogo)` |
| Fonte ufficiale e licenza | `(nome del dataset, URL e licenza esatta, citata dalla scheda della fonte)` |
| Data della copia locale e SHA-256 | `(data del download dell'estratto e impronta calcolata con Get-FileHash)` |
| Percorso locale nel progetto | `(per esempio dati/sentiment_estratto.csv)` |

## 2. Criterio d'uso del progetto

| Campo | Compilazione |
| --- | --- |
| Esempi usati (totale e dopo eventuali filtri) | `(numero di righe CSV o immagini NPZ e filtro motivato, se applicato)` |
| Campi usati e significato per il dominio | `(colonne CSV o chiavi NPZ, con il ruolo di ciascuna: input, etichetta, metadato)` |
| Partizione tra sviluppo e verifica | `(quali esempi restano fuori dallo sviluppo e perché)` |
| Valori speciali incontrati | `(NaN, "unknown", -1, testo mascherato: come il progetto li tratta)` |

## 3. Dizionario dei dati

| Colonna o chiave NPZ | Tipo atteso e forma degli array | Dominio dei valori | Uso nel progetto |
| --- | --- | --- | --- |
| `(nome)` | `(tipo del campo CSV oppure dtype e shape dell'array)` | `(unità o valori ammessi)` | `(input / etichetta / scartato)` |

## 4. Limiti, rischi e note etiche osservati

| Campo | Compilazione |
| --- | --- |
| Squilibri osservati | `(proporzioni delle classi o sottogruppi, con conteggi reali)` |
| Rischi di leakage per questo dominio | `(colonne da escludere dallo sviluppo e perché)` |
| Dati personali | `(esito del controllo, limiti del mascheramento e modalità d'uso)` |
| Limiti dichiarati del sistema | `(a quali domande il modello non risponde in modo affidabile)` |

> **Regola della consegna:** il requisito AI-R13 verifica questa scheda
> compilata, coerente con i conteggi reali del file usato. Un estratto
> diverso da quelli del catalogo richiede l'accordo preventivo con il
> docente e una scheda completa della fonte.

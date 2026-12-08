# DATASET_CARD — Primo progetto AI (template da compilare)

Questa scheda accompagna il dataset **effettivamente usato dal proprio
progetto** e va completata nella tappa AI-M1, prima di scrivere il codice
di caricamento. Il progetto usa un estratto già documentato del catalogo
didattico: la scheda registra la **copia locale** del progetto e le
osservazioni fatte durante lo sviluppo. I modelli completi delle fonti
sono nelle cartelle `dataset/` del catalogo; questa scheda non li
sostituisce: li riassume e documenta l'uso specifico del progetto.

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
| Righe usate del file (totale e dopo eventuali filtri) | `(numero e filtro motivato, se applicato)` |
| Colonne usate e significato per il dominio | `(elenco con il ruolo di ciascuna: input, etichetta, metadato)` |
| Partizione tra sviluppo e verifica | `(quali righe restano fuori dallo sviluppo e perché)` |
| Valori speciali incontrati | `(NaN, "unknown", -1, testo mascherato: come il progetto li tratta)` |

## 3. Dizionario delle colonne

| Colonna | Tipo atteso | Dominio dei valori | Uso nel progetto |
| --- | --- | --- | --- |
| `(nome)` | `(int/float/str)` | `(unità o valori ammessi)` | `(input / etichetta / scartata)` |

## 4. Limiti, rischi e note etiche osservati

| Campo | Compilazione |
| --- | --- |
| Squilibri osservati | `(proporzioni delle classi o sottogruppi, con conteggi reali)` |
| Rischi di leakage per questo dominio | `(colonne da escludere dallo sviluppo e perché)` |
| Personale identificativo | `(conferma che l'estratto non contiene dati personali e come è mascherato)` |
| Limiti dichiarati del sistema | `(a quali domande il modello non risponde in modo affidabile)` |

> **Regola della consegna:** il requisito AI-R13 verifica questa scheda
> compilata, coerente con i conteggi reali del file usato. Un estratto
> diverso da quelli del catalogo richiede l'accordo preventivo con il
> docente e una scheda completa della fonte.

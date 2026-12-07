# MovieLens Small e Fashion-MNIST

## 1. Identificazione e fonte

[MovieLens Latest Small](https://grouplens.org/datasets/movielens/latest/), GroupLens, University of Minnesota. L'estratto è distribuito alle stesse condizioni della [licenza GroupLens](./LICENZA-MOVIELENS.txt), che richiede attribuzione, vieta di implicare approvazione istituzionale e limita l'uso commerciale senza permesso. Citazione: F. M. Harper e J. A. Konstan, *The MovieLens Datasets: History and Context*, ACM TiiS 5(4), 2015, [DOI 10.1145/2827872](https://doi.org/10.1145/2827872).

[Fashion-MNIST](https://github.com/zalandoresearch/fashion-mnist), Zalando Research, [licenza MIT](./LICENZA-FASHION-MNIST.txt), copyright © 2017 Zalando SE. Citazione: H. Xiao, K. Rasul e R. Vollgraf, *Fashion-MNIST: a Novel Image Dataset for Benchmarking Machine Learning Algorithms*, 2017, [arXiv 1708.07747](https://arxiv.org/abs/1708.07747).

Estrazione del 7 dicembre 2026.

## 2. Criterio di estrazione

MovieLens parte da 9.742 film e 100.836 valutazioni. L'estratto campiona 350 film con almeno dieci valutazioni, unisce titolo e generi al conteggio e alla media arrotondata a due decimali per film, ed elimina utenti, tag e date. CSV in UTF-8 senza BOM, con separatore `,`.

Fashion-MNIST contiene 60.000 immagini di train e 10.000 di test. L'estratto prende i primi 40 esempi di ogni classe del test ufficiale e conserva l'ordine originale relativo. Il contenitore NPZ è un archivio binario NumPy compresso, con due array numerici leggibili con `numpy.load(..., allow_pickle=False)`. UTF-8 e BOM riguardano il CSV.

| File | Righe × colonne o forma | Celle mancanti | `unknown` | `pdays=-1` | Distribuzioni e controlli |
| --- | --- | --- | --- | --- | --- |
| movielens_small_estratto.csv | 350 × 5 | 0 | 0 | 0 | — |
| fashion_mnist_estratto.npz | 400 × 28 × 28 / 400 | 0 | 0 | 0 | 0: 40/400 (10.00%), 1: 40/400 (10.00%), 2: 40/400 (10.00%), 3: 40/400 (10.00%), 4: 40/400 (10.00%), 5: 40/400 (10.00%), 6: 40/400 (10.00%), 7: 40/400 (10.00%), 8: 40/400 (10.00%), 9: 40/400 (10.00%) |

Le righe dei CSV sono contate al netto dell'intestazione. Il conteggio delle celle mancanti comprende le celle vuote e il valore testuale `NaN`. Le percentuali usano come denominatore le righe del file o, per Fashion-MNIST, le 400 etichette.

Valori SHA-256 dei file distribuiti:

```text
3aa8d2e98fb1a5701423294180285bfce9a86d749d9b31f3a6836f00879df153  movielens_small_estratto.csv
3529d414ab2c18732563d47f2dba65e3f39b0a851c8b8021dba35dbc51dfaad0  fashion_mnist_estratto.npz
```

## 3. Dizionario delle colonne

| Campo | Tipo e dominio |
| --- | --- |
| `movieId` | Intero, codice dell'opera nel catalogo originale. |
| `titolo` | Testo, titolo dell'opera e anno quando disponibile. |
| `generi` | Testo, generi separati dalla barra verticale. |
| `n_valutazioni` | Intero, conteggio per film, almeno 10. |
| `media` | Reale, media delle valutazioni da 0,5 a 5 stelle. |
| `immagini` | Array `uint8` di forma (400, 28, 28). Intensità da 0 a 255 in scala di grigi. |
| `etichette` | Vettore `uint8` lungo 400. Codici da 0 a 9, nell'ordine maglietta, pantalone, pullover, abito, cappotto, sandalo, camicia, sneaker, borsa e stivaletto. |

## 4. Limiti, rischi e note etiche

MovieLens consente raccomandazioni per contenuto con vettori di genere e similarità del coseno. La soglia di dieci valutazioni favorisce i film più popolari e la media aggregata non rappresenta una preferenza individuale. Fashion-MNIST rappresenta articoli commerciali in condizioni controllate. Per confrontare due classificatori sul piccolo estratto occorre riservare una parte dei dati alla valutazione e mantenere costante lo split. La scelta dei primi esempi per classe può introdurre un effetto d'ordine.

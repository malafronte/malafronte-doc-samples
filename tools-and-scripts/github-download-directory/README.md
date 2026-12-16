# GitHub Download Directory

Apri la cartella su GitHub e copia l’indirizzo dalla barra del browser. Dopo l’installazione puoi usarlo da qualsiasi directory.

```sh
github-download-directory "https://github.com/malafronte/malafronte-doc-samples/tree/main/samples-quarta/api_client_server_demos/mock-server-tutorial" ./esercizi
```

Troverai i file in `./esercizi/mock-server-tutorial/`. Se ometti `./esercizi`, il comando crea la cartella nella directory corrente. Se esiste già, si ferma senza sovrascriverla.

## Installazione

[Scarica github-download-directory.zip](https://github.com/malafronte/malafronte-doc-samples/releases/download/github-download-directory-latest/github-download-directory.zip) ed estrai l’archivio. Se hai già il repository, apri `tools-and-scripts/github-download-directory`.

### Windows

1. Fai doppio clic su **`install.cmd`** nella cartella estratta.
2. Al termine apri una nuova finestra di PowerShell e digita `github-download-directory`. Dovresti vedere la guida in italiano.

L’installer usa PowerShell 7 se disponibile, altrimenti Windows PowerShell. Sceglie `python-git` se trova Git e `python-zip` negli altri casi. Per scaricare da repository privati serve Git.

Se manca [uv](https://docs.astral.sh/uv/), l’installer scarica la versione 0.13.13 dalla release ufficiale di Astral, verifica il checksum SHA-256 e salva `uv.exe` nella cartella del tool. Il primo avvio può richiedere Internet anche per installare Python. Il programma crea un ambiente dedicato senza modificare il `PATH` di sistema.

### Scelta manuale della variante

Apri il terminale nella cartella estratta. In PowerShell esegui il comando seguente.

```powershell
.\install.ps1
```

In Bash, Git Bash o Zsh installa [uv](https://docs.astral.sh/uv/) se manca, poi esegui il comando seguente.

```bash
bash install.sh
```

Lo script sceglie Zsh se è la shell predefinita, altrimenti Bash. Puoi indicare il profilo desiderato con `bash install.sh --shell zsh` o `bash install.sh --shell bash`.

Premi Invio per usare **Python con Git**, oppure scegli una voce del menu. Riapri la shell e verifica con `github-download-directory --help`.

Se usavi `download-github-folder`, ripeti l’installazione sullo stesso profilo e riapri la shell. L’installer sostituisce il vecchio comando con `github-download-directory`.

| Scelta | Variante | Requisiti per il download | Script |
| --- | --- | --- | --- |
| 1 | `python-git` | Python e Git recente | [github-download-directory-optimized.py](github-download-directory-optimized.py) |
| 2 | `python-zip` | Python | [github-download-directory.py](github-download-directory.py) |
| 3 | `bash-git` | Bash e Git recente | [github-download-directory-optimized.sh](github-download-directory-optimized.sh) |
| 4 | `bash-zip` | Bash, curl e unzip oppure tar.exe di Windows | [github-download-directory.sh](github-download-directory.sh) |

Le varianti **Git** clonano l’ultima revisione del branch con `--filter=blob:none` e usano `sparse-checkout`. Git può trasferire anche file delle directory superiori. Le varianti **ZIP** scaricano l’intero archivio del branch ed estraggono la cartella scelta. Usale per repository pubblici se non hai Git.

L’installer copia gli script in `~/.local/share/github-download-directory` e configura il comando in `$PROFILE` per PowerShell, `~/.bashrc` per Bash o `~/.zshrc` per Zsh. Puoi scegliere un altro file con `--profile`. A installazione conclusa puoi eliminare lo ZIP e la cartella estratta.

- Per aggiornare il tool, scarica il nuovo ZIP e ripeti l’installazione. Aggiungi `--variant bash-git` per scegliere direttamente la versione Bash con Git.
- Per rimuovere il comando dal profilo, usa `& "$HOME/.local/share/github-download-directory/install.ps1" --uninstall` in PowerShell o `bash ~/.local/share/github-download-directory/install.sh --uninstall` in Bash o Zsh. Indica lo stesso profilo usato in fase di installazione e riapri la shell. Se nessun altro profilo usa il tool, puoi eliminare anche la directory di installazione.

## Uso

Esegui `github-download-directory` senza argomenti per leggere la guida in italiano. Le opzioni `-h` e `--help` mostrano la stessa guida.

```text
Uso: github-download-directory [-h] [--branch NOME] URL [DIRECTORY]
```

Le parentesi quadre indicano gli argomenti facoltativi e vanno omesse quando scrivi il comando.

| Argomento | Significato | Obbligatorio |
| --- | --- | --- |
| `-h`, `--help` | Mostra la guida ed esce senza scaricare file. | No |
| `--branch NOME` | Nome completo del branch se contiene `/`. | No |
| `URL` | Indirizzo della cartella su GitHub. | Sì, per scaricare |
| `DIRECTORY` | Directory in cui creare la cartella. Se la ometti, viene usata la directory corrente. | No |

Usa l’indirizzo della cartella (`/tree/`). Se il nome del branch contiene una barra, specificalo per distinguere il branch dal percorso. Ad esempio, per scaricare `docs` dal branch `lab/api` usa il seguente formato.

```sh
github-download-directory --branch lab/api "https://github.com/autore/progetto/tree/lab/api/docs"
```

Per un repository privato scegli una variante Git. Il comando usa le credenziali configurate in Git oppure la variabile d’ambiente `GITHUB_TOKEN`, se presente. Evita di digitare il token nella riga di comando perché può restare nella cronologia.

## Uso senza installazione

Puoi eseguire direttamente uno degli script della tabella con gli stessi argomenti. Tieni accanto allo script `guida.txt` e il file condiviso `github_folder.py` o `github-folder.sh`.

```bash
bash github-download-directory-optimized.sh "https://github.com/malafronte/malafronte-doc-samples/tree/main/tools-and-scripts/github-download-directory" ./prova
```

## Test e distribuzione dal repository

Da `tools-and-scripts/github-download-directory` esegui `uv run --isolated --no-project --python 3.12 python -m unittest -v` per provare gli script con un repository locale e profili temporanei. Per creare `dist/github-download-directory.zip` esegui `uv run --isolated --no-project --python 3.12 python build_zip.py`.

Il workflow [GitHub Download Directory](https://github.com/malafronte/malafronte-doc-samples/actions/workflows/github-download-directory.yml) parte quando una push su `main` modifica la cartella del tool. Puoi anche avviarlo dalla scheda Actions. Solo da `main`, dopo i test su Linux e Windows, aggiorna lo ZIP e il tag `github-download-directory-latest` della stessa release.

[Licenza MIT](../../LICENSE)

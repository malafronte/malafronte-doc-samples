# Scaricare una cartella da GitHub

Apri la cartella su GitHub e copia l’indirizzo dalla barra del browser. Dopo l’installazione puoi usarlo da qualsiasi directory.

```sh
download-github-folder "https://github.com/malafronte/malafronte-doc-samples/tree/main/samples-quarta/api_client_server_demos/mock-server-tutorial" ./esercizi
```

Troverai i file in `./esercizi/mock-server-tutorial/`. Se ometti `./esercizi`, il comando crea la cartella nella directory corrente. Se esiste già, si ferma senza sovrascriverla.

## Installazione

Apri il terminale in `tools-and-scripts/github-download-directory`. L’installer richiede Python 3.10 o successivo e usa solo la libreria standard. Gli esempi creano un ambiente locale con [uv](https://docs.astral.sh/uv/). Se hai già creato `.venv`, salta la prima riga.

**PowerShell**

```powershell
uv venv .venv
.\.venv\Scripts\python.exe install.py --shell powershell --profile "$PROFILE"
```

**Bash o Zsh su Linux e macOS**

```bash
uv venv .venv
.venv/bin/python install.py --shell bash
```

Per Zsh usa `--shell zsh`. In Git Bash su Windows usa `.venv/Scripts/python.exe install.py --shell bash`.

Premi Invio per usare **Python con Git**, oppure scegli una voce del menu. Riapri la shell e verifica con `download-github-folder --help`.

| Scelta | Variante | Requisiti per il download | Script |
| --- | --- | --- | --- |
| 1 | `python-git` | Python e Git recente | [download-github-folder-optimized.py](download-github-folder-optimized.py) |
| 2 | `python-zip` | Python | [download-github-folder.py](download-github-folder.py) |
| 3 | `bash-git` | Bash e Git recente | [download-github-folder-optimized.sh](download-github-folder-optimized.sh) |
| 4 | `bash-zip` | Bash, curl e unzip | [download-github-folder.sh](download-github-folder.sh) |

Le varianti **Git** clonano l’ultima revisione del branch con `--filter=blob:none` e usano `sparse-checkout`. Git può trasferire anche file delle directory superiori. Le varianti **ZIP** scaricano l’intero archivio del branch ed estraggono la cartella scelta. Usale per repository pubblici se non hai Git.

L’installer aggiunge una funzione al profilo indicato in PowerShell, a `~/.bashrc` in Bash o a `~/.zshrc` in Zsh. Puoi scegliere un altro file con `--profile`. La funzione richiama lo script nel repository e, per Python, l’interprete usato durante l’installazione. Se sposti la cartella o cambi ambiente, ripeti l’installazione.

- Per cambiare versione, ripeti il comando di installazione. Aggiungi ad esempio `--variant bash-git` per saltare il menu.
- Per rimuovere la funzione, ripeti lo stesso comando con `--uninstall` al posto di `--variant …` e riapri la shell.

## Uso

Esegui `download-github-folder` senza argomenti per leggere la guida in italiano. Le opzioni `-h` e `--help` mostrano la stessa guida.

```text
Uso: download-github-folder [-h] [--branch NOME] URL [DIRECTORY]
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
download-github-folder --branch lab/api "https://github.com/autore/progetto/tree/lab/api/docs"
```

Per un repository privato scegli una variante Git. Il comando usa le credenziali configurate in Git oppure la variabile d’ambiente `GITHUB_TOKEN`, se presente. Evita di digitare il token nella riga di comando perché può restare nella cronologia.

## Uso senza installazione

Puoi eseguire direttamente uno degli script della tabella con gli stessi argomenti. Tieni accanto allo script `guida.txt` e il file condiviso `github_folder.py` o `github-folder.sh`.

```bash
bash download-github-folder-optimized.sh "https://github.com/malafronte/malafronte-doc-samples/tree/main/tools-and-scripts/github-download-directory" ./prova
```

## Test

Esegui `.venv/bin/python -m unittest -v` oppure `.\.venv\Scripts\python.exe -m unittest -v` su Windows. I test usano un repository Git locale, un archivio ZIP e profili temporanei. Le prove delle shell assenti vengono saltate.

[Licenza MIT](../../LICENSE)

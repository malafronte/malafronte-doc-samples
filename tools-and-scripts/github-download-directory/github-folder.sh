# Funzioni condivise dai due comandi Bash.
set -euo pipefail

fail() {
    printf 'Errore: %s\n' "$*" >&2
    exit 1
}

decode() {
    local value=$1
    [[ $value != *\\* && $value != *%00* && $value != *%0[aA]* ]] ||
        fail "Codifica URL non valida"
    local rest=${value//%[[:xdigit:]][[:xdigit:]]/}
    [[ $rest != *%* ]] || fail "Codifica URL non valida"
    printf '%b' "${value//%/\\x}"
}

validate_path() {
    local path=$1
    [[ /$path/ != *//* && /$path/ != */./* && /$path/ != */../* &&
       $path != *\\* && $path != *:* && $path != *[[:cntrl:]]* &&
       ! /$path/ =~ /\.[gG][iI][tT][.\ ]*/ ]] || fail "Percorso non valido: $path"
}

main() {
    local branch='' url tail output target token='' repo folder source
    if [[ $# == 0 || ${1:-} == --help || ${1:-} == -h ]]; then
        if [[ $mode == git ]]; then
            printf 'Scarica la cartella con Git. Per i repository privati puoi usare GITHUB_TOKEN.\n\n'
        else
            printf 'Scarica lo ZIP del branch pubblico ed estrae la cartella richiesta.\n\n'
        fi
        cat "$(dirname "${BASH_SOURCE[0]}")/guida.txt"
        return
    fi
    if [[ ${1:-} == --branch ]]; then
        branch=${2:?Indica il nome del branch}
        shift 2
        (( $# > 0 )) || fail "Manca l'URL della cartella"
    fi
    url=${1%%[?#]*}
    output=${2:-.}
    if [[ $mode == git ]]; then
        (( $# <= 3 )) || fail "Troppi argomenti"
        token=${3:-${GITHUB_TOKEN:-}}
        if (( $# == 2 )) && [[ $output =~ ^(gh[pous]_|github_pat_) ]]; then
            token=$output
            output=.
        fi
    else
        (( $# <= 2 )) || fail "Troppi argomenti"
    fi

    [[ $url =~ ^https://github\.com/([a-zA-Z0-9._-]+/[a-zA-Z0-9._-]+)/tree/(.+)$ ]] ||
        fail "Usa https://github.com/autore/repo/tree/branch/cartella"
    repo=${BASH_REMATCH[1]}
    tail=${BASH_REMATCH[2]%/}
    validate_path "$repo"
    if [[ -z $branch ]]; then
        [[ $tail == */* ]] || fail "Manca la cartella nell'URL"
        branch=$(decode "${tail%%/*}")
        folder=$(decode "${tail#*/}")
    else
        tail=$(decode "$tail")
        [[ $tail == "$branch/"* ]] || fail "Il branch indicato non corrisponde all'URL"
        folder=${tail#"$branch/"}
    fi
    validate_path "$branch"
    validate_path "$folder"

    mkdir -p -- "$output"
    output=$(CDPATH='' cd -- "$output" && pwd -P)
    target="$output/${folder##*/}"
    [[ ! -e $target && ! -L $target ]] || fail "$target esiste già. Scegli un'altra destinazione."
    tmp=$(mktemp -d "$output/.github-XXXXXXXX")
    trap 'rm -rf -- "$tmp"' EXIT
    download "$repo" "$branch" "$folder" "$token"
    [[ -d $source && ! -L $source ]] || fail "Cartella assente nel branch $branch: $folder"
    mv -- "$source" "$target"
    printf '%s\n' "$target"
}

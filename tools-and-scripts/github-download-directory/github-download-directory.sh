#!/usr/bin/env bash
source "$(dirname "$0")/github-folder.sh" || exit 1
mode=zip

download() {
    local repo=$1 branch=$2 folder=$3 root pattern
    local archive="$tmp/repo.zip"
    curl -fsSL --globoff -o "$archive" "https://github.com/$repo/archive/refs/heads/$branch.zip"
    local tar_exe="${SYSTEMROOT:-}/System32/tar.exe"
    if [[ -n ${SYSTEMROOT:-} && -x $tar_exe ]]; then
        "$tar_exe" -tf "$archive" > "$tmp/list"
    else
        tar_exe=''
        unzip -Z1 "$archive" > "$tmp/list"
    fi
    IFS=/ read -r root _ < "$tmp/list"
    validate_path "$root"
    # Entrambi gli estrattori interpretano i caratteri jolly anche tra virgolette.
    pattern="${folder//\[/\\[}"
    pattern="${pattern//\*/\\*}"
    pattern="${pattern//\?/\\?}"
    if [[ -n $tar_exe ]]; then
        mkdir "$tmp/files"
        "$tar_exe" -xf "$archive" -C "$tmp/files" "$root/$pattern/*"
    else
        unzip -qn "$archive" "$root/$pattern/*" -d "$tmp/files" ||
            fail "Controlla l'archivio e il percorso $folder nel branch $branch"
    fi
    source="$tmp/files/$root/$folder"
}

main "$@"

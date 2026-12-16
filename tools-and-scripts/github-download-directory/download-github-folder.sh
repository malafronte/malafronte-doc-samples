#!/usr/bin/env bash
source "$(dirname "$0")/github-folder.sh" || exit 1
mode=zip

download() {
    local repo=$1 branch=$2 folder=$3 root pattern
    local archive="$tmp/repo.zip"
    curl -fsSL --globoff -o "$archive" "https://github.com/$repo/archive/refs/heads/$branch.zip"
    unzip -Z1 "$archive" > "$tmp/list"
    IFS=/ read -r root _ < "$tmp/list"
    validate_path "$root"
    # unzip interpreta i caratteri jolly anche tra virgolette.
    pattern="${folder//\[/\\[}"
    pattern="${pattern//\*/\\*}"
    pattern="${pattern//\?/\\?}"
    unzip -qn "$archive" "$root/$pattern/*" -d "$tmp/files" ||
        fail "Controlla l'archivio e il percorso $folder nel branch $branch"
    source="$tmp/files/$root/$folder"
}

main "$@"

#!/usr/bin/env bash
source "$(dirname "$0")/github-folder.sh" || exit 1
mode=git

download() {
    local repo=$1 branch=$2 folder=$3
    local -a git_cmd=(git -c core.symlinks=false)
    if [[ -n $4 ]]; then
        export GITHUB_TOKEN=$4
        git_cmd+=(-c credential.helper= -c 'credential.helper=!f() { if test "$1" = get; then printf "username=x-access-token\npassword=%s\n" "$GITHUB_TOKEN"; fi; }; f')
    fi
    "${git_cmd[@]}" clone --quiet --depth=1 --filter=blob:none --no-checkout \
        --branch "$branch" -- "https://github.com/$repo.git" "$tmp/repo"
    "${git_cmd[@]}" -C "$tmp/repo" sparse-checkout set --cone --skip-checks -- "$folder"
    "${git_cmd[@]}" -C "$tmp/repo" checkout --quiet
    source="$tmp/repo/$folder"
}

main "$@"

#!/bin/sh
set -eu
fail() { printf '%s\n' "$*" >&2; exit 2; }
[ "$(uname -s)" = Linux ] && [ "$(uname -m)" = x86_64 ] || fail 'Este pacote requer Linux x86-64.'
install=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
[ "$#" -ge 1 ] && [ -d "$1" ] || fail 'Selecione a pasta local preparada do jogo no RecompLauncher.'
game=$(CDPATH='' cd -- "$1" && pwd)
shift
[ -d "$game/RomFS" ] || fail 'A pasta selecionada precisa conter RomFS/.'
data=${RECOMPLAUNCHER_DATA:-${XDG_DATA_HOME:-"$HOME/.local/share"}/alex-kidd-recomp}
case "$data" in /*) ;; *) fail 'O diretório de dados deve ser um caminho absoluto.' ;; esac
umask 077
mkdir -p -- "$data/saves" "$data/cache"
export DM_ROOT="$data" DM_SAVE="$data/saves" DM_TEMP="$data/cache" DM_ROMFS="$game/RomFS"
cd -- "$data"
exec "$install/alexkidd" --game-dir "$game" "$@"

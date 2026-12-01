#!/usr/bin/env bash
set -euo pipefail

raiz=$(git rev-parse --show-toplevel)
cd "$raiz"

diff_arquivo=$(mktemp)
trap 'rm -f -- "$diff_arquivo"' EXIT

if [[ ${GITHUB_EVENT_NAME:-} == "pull_request" && -n ${GITHUB_BASE_REF:-} ]]; then
    base="origin/${GITHUB_BASE_REF}"
    git rev-parse --verify "${base}^{commit}" >/dev/null
    git diff --no-ext-diff --unified=0 "${base}...HEAD" >"$diff_arquivo"
    arquivos=$(git diff --name-only --diff-filter=ACMRT "${base}...HEAD")
    mensagens=$(git log --format=%B "${base}..HEAD")
else
    git show --first-parent --format= --no-ext-diff --unified=0 HEAD >"$diff_arquivo"
    arquivos=$(git diff-tree --root --first-parent --no-commit-id --name-only -r HEAD)
    mensagens=$(git log -1 --format=%B HEAD)
fi

while IFS= read -r arquivo; do
    nome=${arquivo##*/}
    if [[ ($nome == ".env" || $nome == .env.* || $nome == *.env) && $nome != ".env.example" ]]; then
        printf 'Arquivo de ambiente não permitido no diff: %s\n' "$arquivo" >&2
        exit 1
    fi
done <<<"$arquivos"

kv_padrao="KV_REST_API_TOKEN"'=.'
painel_padrao="PAINEL_TOKEN"'=.'
# Sem pipe com grep -q: com pipefail, o SIGPIPE do primeiro grep num diff grande esconderia o achado.
if grep -E '^\+[^+]' "$diff_arquivo" | grep -E "gsk_[A-Za-z0-9]{20}|AIza[0-9A-Za-z_-]{30}|${kv_padrao}|${painel_padrao}" >/dev/null; then
    echo "Padrão de segredo detectado no diff." >&2
    exit 1
fi

if grep -Eq 'Co-Authored-By: Claude|Claude-Session:|Generated with Claude Code' <<<"$mensagens"; then
    echo "Atribuição Claude não permitida na mensagem de commit." >&2
    exit 1
fi

echo "Nenhum padrão de segredo, arquivo .env ou atribuição Claude detectado."

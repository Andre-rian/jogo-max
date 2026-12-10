# Publicar a beta final

A publicação está autorizada pelo usuário, condicionada às licenças. Resolver
as artes de PeLezin, os registros de áudio e a autorização de AlkaKrab antes de
publicar código/assets ou ZIP.

1. Registrar autorizações e atualizar créditos e relatórios. Se o conteúdo do
   pacote mudar, criar outro build em destino novo e repetir as verificações.
2. Validar a árvore final da `main`, os testes e `git diff --check`.
3. Executar `git push origin main`; comparar `git rev-parse HEAD` com
   `git ls-remote origin refs/heads/main`. Não forçar push.
4. Na [criação de Release](https://github.com/Andre-rian/jogo-max/releases/new),
   criar `v1.0.0` no commit validado, se a tag ainda não existir. Título:
   **Profane Echo — Beta Final v1.0**.
5. Anexar ZIP e `.sha256`. Informar que o novo EXE foi bloqueado pelo Controle
   de Aplicativo na máquina de preparação e requer teste em Windows autorizado.
6. Confirmar anexos disponíveis; registrar SHA remoto e URL real no README,
   relatórios e `docs/beta/one_more_try/PUBLICACAO.json`.

O CLI `gh` não foi encontrado. Se instalado/autenticado posteriormente, usar
`gh release create`, `--target` com o SHA validado e `--notes-file` com a
descrição revisada. ZIPs, backups, packs-fonte e dados pessoais ficam fora do Git.
Não desativar proteções do Windows para executar o jogo.

# Distribuição da beta final v1.0.1

As autorizações desta entrega estão resolvidas: PeLezin foi autorizado
expressamente pelo responsável em 11/12/2026; o áudio sem licença comprovada foi
substituído ou omitido. O pacote desta entrega é
`ProfaneEcho_Beta_Final_v1.0.1_Windows.zip`, acompanhado do arquivo `.sha256`.

O [relatório final](../RELATORIO_ENTREGA_FINAL.md) reúne resultados, hash e
limitações do EXE. O [registro de publicação](../beta/one_more_try/PUBLICACAO.json)
contém o SHA confirmado no remoto e a URL da Release.

Procedimento de publicação:

1. Validar testes, campanhas, curadoria, ZIP e árvore selecionada para Git.
2. Criar commit na `main` e usar `git push origin main`, sem force.
3. Comparar `git rev-parse HEAD` com `git ls-remote origin refs/heads/main`.
4. Criar a Release `v1.0.1` no SHA validado e anexar somente o ZIP auditado e
   seu SHA-256. Usar um rascunho enquanto os anexos são enviados.
5. Publicar a Release; conferir URL pública, tamanhos e hashes dos anexos.
6. Atualizar README e registro de publicação com os resultados reais.

O conector GitHub disponível não oferece criação de Release e o CLI `gh` não
está instalado. A alternativa é a API oficial do GitHub, autenticada com a
credencial local existente, mantida somente em memória durante a operação.

A descrição da Release informa que o Windows bloqueou a execução do novo EXE
com WinError 4551 nesta máquina. Não houve alteração das proteções. O professor
também dispõe das instruções de execução pelo código-fonte no README.

Os pacotes anteriores, RC1 e backups permanecem locais; o v1.0 anterior à
curadoria não integra esta publicação. Builds futuros precisam de destino novo,
nova auditoria e versão própria; não substituir anexos de uma versão já validada.

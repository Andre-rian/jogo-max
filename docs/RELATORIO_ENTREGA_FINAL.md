# Profane Echo — entrega final v1.0.1

Preparação: **11/12/2026**. Avaliação escolar: **12/12/2026**.

As correções do mouse e a revalidação do Ecofoco estão concluídas. As três
Relíquias do Recomeço foram mantidas com a autorização dos autores confirmada
pelo responsável. O áudio distribuído foi revisado. **504 testes passaram**;
campanha principal, expansão e relíquias chegaram ao chefe e à tela Fim da Beta.

O pacote Windows foi reconstruído e auditado. Sua abertura nesta máquina
continua bloqueada pelo **Controle de Aplicativo do Windows (WinError 4551)**.
O funcionamento deste EXE em outra máquina autorizada permanece sem confirmação.

## Mouse: causa e correção

A pausa desenhava botões num painel central com altura e espaçamento dependentes
da fonte, mas calculava cliques em retângulos antigos de texto, em `y=320+i*50`.
Isso fazia o ponteiro atingir uma opção diferente da opção desenhada. No Ecofoco,
o desenho usava largura 320, início `y+124` e intervalo `altura+12`; a interação
usava largura 300, início `y+120`, outra altura e intervalo `altura+10`.
O erro variava conforme a escala; não era um deslocamento constante do cursor.

`layout_pausa` e `_rects_menu_principal` agora fornecem os mesmos retângulos ao
desenho, ao destaque e ao clique. O estilo e as posições desenhadas foram
preservados. Menus, slots, inventário e Ecofoco usam `event.pos` para cada clique,
evitando que a posição global posterior do mouse altere um evento já enfileirado.
O SDL já converte coordenadas com `pygame.SCALED`; não foi aplicada uma segunda
conversão. Opções também passou a atualizar o destaque por movimento.

Os 21 casos de regressão em `tests/test_mouse_menus.py` cobrem 100%, 125% e 150%:
centros e bordas de botões desenhados, pausa, Ecofoco, menu principal, slots,
opções/áudio/visuais, inventário/ações, tela final e clique seguido de movimento.

## Ecofoco e balanceamento

Os helpers geométricos de evolução já existentes resolveram o crash anterior;
nenhum novo crash foi reproduzido. A entrada em Evoluir agora passa pelo mouse
nos testes. **27 casos** verificam os quatro atributos nas três escalas,
desconto de Ecos, nível, HP/stamina, cancelamento, múltiplos pontos,
insuficiência de Ecos, persistência e morte/respawn. Nenhuma exceção genérica
foi adicionada para ocultar falhas. Custos, atributos e saves não mudaram.

A espada causou 25 de dano normal com os atributos básicos; o combo produziu
dois impactos previstos de 40 contra o chefe. O ataque normal produziu um único
impacto por alvo, sem duplicação de bônus. Os danos-base atuais dos inimigos são:

| Inimigo | Ataques |
|---|---|
| Esqueleto | 15 |
| Goblin | normal 10; investida 15; bomba 20 |
| Cogumelo | normal 12; forte 20; esporo 8 |
| Olho voador | mordida 15; investida 12; projétil 15 |
| Carrasco | normal 25; varrido 30; projétil 20 |

Não foi identificado erro que justificasse alterar a dificuldade. A percepção
de facilidade fica registrada para uma atualização futura, após mais partidas.

## Artes e áudio distribuídos

Os IDs **11, 12 e 13** permanecem colecionáveis únicos na aba Chaves, sem bônus,
consumo ou equipamento. A autorização para adaptação e publicação dos ícones foi
confirmada expressamente pelo responsável em 11/12/2026. Origem e limites estão
em [AUTORIZACAO_ONE_MORE_TRY.md](AUTORIZACAO_ONE_MORE_TRY.md) e
[CREDITOS.md](CREDITOS.md). As imagens-fonte permanecem locais.

Os 158 áudios pendentes (42 sem registro e 116 com rótulo genérico) foram
arquivados fora de `assets` em `Documents/ProfaneEcho/backups/Audios_NaoDistribuidos_20261211`.
O conjunto final possui **134 arquivos**: 90 mantidos, 40 substituições de efeitos
com recursos licenciados e quatro músicas CC0 de Abstraction / Tallbeard Studios.
Os contextos menu, exploração, descanso e chefe continuam com música.
Os 37 efeitos canônicos existem; variantes opcionais ausentes usam os fallbacks
existentes ou permanecem silenciosas, sem derrubar o jogo.

Os 134 arquivos foram decodificados pelo mixer e conferidos por SHA-256.
Os testes de ausência de áudio continuam passando. Isso verifica integridade e
reprodução técnica, sem substituir uma avaliação auditiva humana da seleção.
O empacotador recusa áudio sem registro, licença aprovada ou hash correspondente.

O [registro da curadoria](audio/DISTRIBUICAO_FINAL_20261211.json) distingue
originais omitidos de substitutos, inclusive quando conservam o mesmo caminho.
As [licenças finais](../assets/sons/_config/LICENCAS.csv) e o
[manifesto de hashes](../assets/sons/_config/distribuicao.json) descrevem o conteúdo
distribuído. `AUDITORIA_LICENCAS.csv` é um registro histórico anterior à curadoria.
Nenhuma faixa de AlkaKrab integra o pacote final.

## Validação

| Verificação | Resultado |
|---|---|
| `python -m pytest -q --tb=short` | 504 aprovados no ambiente local |
| Árvore selecionada para Git, em pasta isolada | 503 aprovados, 1 pulado; campanha das relíquias concluída |
| Mouse / Ecofoco | 21 / 27 casos nas três escalas |
| `validar_beta_final.py` | quatro fases, inventário, poções, save/load, chefe e final |
| `validar_expansao.py` | depósito, galeria/alcova, baús, encontros e retorno à rota |
| `validar_one_more_try.py` | três relíquias coletadas; campanha concluída |
| `validar_mouse_win32.py` | seis combinações: janela/tela cheia × três escalas |
| Integridade dos áudios | 134 decodificados; 37 efeitos canônicos; quatro contextos musicais |
| `git diff --check` | aprovado |

O teste Win32 criou uma **janela SDL real oculta**, usando mensagens nativas de
mouse, sem mover o cursor global. Desenhou a pausa e o Ecofoco, evoluiu os quatro
atributos, confirmou insuficiência de Ecos e save/load em SQLite temporário.
Usou `SCALED` em janela e com `FULLSCREEN`, resolução lógica 1280×720. A janela
oculta reportou 1280×720 nos dois modos; não simula todas as combinações de DPI,
resolução física e monitores. **Não houve partida manual nem inspeção visual
humana do EXE.** Os percursos usam teclado simulado e física, IA e combate reais.

Na árvore pública, a moldura lygame é opcional e usa fallback; seu teste de
composição foi o único pulado, pois o pack restrito está ausente. Os 504 testes
continuaram coletados. Após essa validação foram excluídas do índice quatro
imagens de metadados de packs de áudio, preservadas localmente, e atualizados
somente `.gitignore` e documentos. O código e os recursos de execução testados
permaneceram iguais.

## Pacote Windows

| Campo | Resultado |
|---|---|
| Arquivo | `ProfaneEcho_Beta_Final_v1.0.1_Windows.zip` |
| Pasta local | `%USERPROFILE%\Documents\ProfaneEcho\releases` |
| Tamanho | 55.790.275 bytes |
| SHA-256 | `317974a7eea0ea0d4f519f3fd18522ace30064197e5b16d5d5c9dd7839f135c7` |
| Integridade | CRC aprovado; 621 arquivos; sem nomes duplicados |
| Auditoria | 465 recursos, 21 referências TMX/TSX, 75 módulos comparados ao fonte |
| Conteúdo | EXE, dependências, mapas, sprites, fontes, áudio, instruções e licenças |
| Dados pessoais | nenhum save, preferência ou log pessoal no ZIP |
| Execução | `ProfaneEcho_Beta_Final_v1.0.1_Windows/ProfaneEcho/ProfaneEcho.exe` |
| Teste do EXE | bloqueado antes da abertura por WinError 4551 |

O bloqueio é da política do Windows no início do processo; não foi modificado
nem contornado. A campanha com recursos extraídos passou separadamente
usando Python e o fonte, com `_MEIPASS` simulado, em 12.010 frames, com as três
relíquias e sem avisos de recursos faltantes. Não equivale a executar o EXE.
O README fornece também instruções para execução pelo código-fonte.

A beta estável, as duas RC1 e os pacotes anteriores foram preservados. O backup
`ProfaneEcho_PreCorrecoesFinais_20261211.zip` guarda o estado anterior às correções.
O pacote v1.0 anterior à curadoria de áudio não é o pacote desta publicação.

## Publicação

Repositório: [Andre-rian/jogo-max](https://github.com/Andre-rian/jogo-max), branch
`main`. Push concluído em `origin/main` sem force.
SHA publicado: `e78e7034b22001379009e36eccdc44e71a9a21e6`. Release pública: https://github.com/Andre-rian/jogo-max/releases/tag/v1.0.1. Detalhes também em
[PUBLICACAO.json](beta/one_more_try/PUBLICACAO.json).

Pendências técnicas remanescentes: teste do novo EXE em Windows que permita sua
execução, avaliação visual/auditiva humana e cobertura de outras configurações
de DPI/monitor. As autorizações e a seleção de áudio desta entrega estão resolvidas.

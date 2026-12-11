# Relíquias do Recomeço — One More Try

Implementação local de **10/12/2026**, sobre a RC1 completa.

Easter egg: Relíquias do Recomeço — homenagem ao jogo One More Try e ao
personagem PeLezin, desenvolvido por outro grupo do IFRN Campus Caicó.

## Itens e localizações

A inspeção do registro confirmou IDs de 1 a 10. Os próximos IDs livres foram
fixados em **11, 12 e 13**.

| ID | Relíquia | Sprite em `assets/sprites/itens/reliquias/` | Baú opcional |
|---|---|---|---|
| 11 | Estatueta de PeLezin | `estatueta_pelezin.png` | Celas, galeria superior; coluna 83 / linha 17; objeto 23; pixel 2656,544 |
| 12 | Ampulheta da Última Tentativa | `ampulheta_ultima_tentativa.png` | Arsenal, depósito; coluna 55 / linha 31; objeto 22; pixel 1760,992 |
| 13 | Ídolo do Recomeço | `idolo_recomeco.png` | Corredores, alcova inferior; coluna 86 / linha 39; objeto 29; pixel 2752,1248 |

Tiles de 32 pixels, coordenadas a partir de zero. Os baús apoiam-se em pisos
existentes e foram alcançados por movimento, escadas e plataformas reais.
As recompensas anteriores foram mantidas. Camadas e objetos anteriores estão
protegidos por `tests/fixtures/one_more_try_mapas_base.json`.

## Arte e inventário

Fontes recebidas: `_entrada/pelezin.png`, `_entrada/ampulheta.png` e
`_entrada/pelezin_heroi.png`. Foram inspecionadas, sem criação ou substituição
do personagem. Cópias idênticas foram organizadas localmente em
`_entrada/easter_egg_one_more_try/` com os nomes finais esperados.

`scripts/preparar_reliquias_recomeco.py` recorta margens com alfa mínimo 16 e
borda de 6 pixels, conserva proporções/transparência e reduz por vizinho mais
próximo para até 46 pixels em canvas de **48×48**, tamanho do inventário.
A prévia local `docs/beta/easter_egg_20261210/previa_icones.png` compara fonte,
ícone real e ampliação 3×. Os originais não foram modificados nem empacotados.

Os itens usam `Reliquia` e a aba **Chaves** existentes. Não têm dano, efeito,
requisito ou bônus; não podem ser usados, equipados ou descartados no inventário.
Os textos solicitados foram preservados. O limite de duas linhas do título foi
removido para exibir “Ampulheta da Última Tentativa” integralmente a 150%.

## Unicidade e saves

Cada baú tem a chave persistente `(sala, coluna, linha)`. A lista de itens únicos
recusa duplicatas. Baús abertos não reaparecem após revisita, save/load ou
morte/respawn. O formato de saves não mudou; saves antigos sem essas relíquias
continuam carregando e podem coletá-las normalmente.

## Testes

**18 testes novos** cobrem IDs, registro, ícones, textos em 100% e 150%, coleta,
ausência de bônus, unicidade, saves antigos, save/load, morte/respawn,
preservação dos mapas e campanha completa pelas três posições.

Os testes antigos que contavam baús foram atualizados; nenhuma proteção de
geometria ou progressão foi retirada. **444 anteriores + 18 novos = 462**, todos
aprovados. Campanha principal e expansão passaram. A rota das relíquias terminou
em **11.909 frames**, com uma unidade de cada, dez inimigos derrotados, chefe e
tela Fim da Beta. Os mapas atuais e `git diff --check` passaram.

A cópia isolada da árvore selecionada para Git também passou: 461 aprovados e
1 pulado por ausência do pack restrito opcional lygame; os 462 testes foram
coletados. O percurso das três relíquias terminou normalmente nessa cópia.

## Atualização final em 11/12/2026

A autorização dos autores foi confirmada expressamente pelo responsável. Os três ícones foram mantidos e creditados; os originais permanecem locais. Consulte [AUTORIZACAO_ONE_MORE_TRY.md](AUTORIZACAO_ONE_MORE_TRY.md).

A validação acima registra a implementação original de 10/12. A v1.0.1 inclui as correções do mouse, os testes de evolução nas três escalas e a curadoria de áudio. O pacote anterior não deve ser usado para esta distribuição. Resultados atuais, hash do novo ZIP e estado da execução Windows estão em [RELATORIO_ENTREGA_FINAL.md](RELATORIO_ENTREGA_FINAL.md); os dados da publicação estão em [PUBLICACAO.json](beta/one_more_try/PUBLICACAO.json).

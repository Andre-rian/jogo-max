# Profane Echo — entrega final v1.0

Preparação: **10/12/2026**. Avaliação escolar: **11/12/2026**.

A RC1 local foi concluída com as três Relíquias do Recomeço. **462 testes
passaram**, mantendo os 444 anteriores. Campanha principal, expansão e rota
das relíquias terminaram com o chefe derrotado e a tela **Fim da Beta**.
O ZIP Windows foi construído e auditado.

**A publicação permanece pendente das autorizações de assets.** O Windows
também bloqueou a abertura deste novo EXE; seu teste GUI não foi concluído.

## Pacote local

| Campo | Resultado |
|---|---|
| Arquivo | `ProfaneEcho_Beta_Final_v1.0_Windows.zip` |
| Pasta | `%USERPROFILE%\Documents\ProfaneEcho\releases` |
| Tamanho | 69.400.800 bytes |
| SHA-256 | `bb7ea968c756094db4044a0f0f751d985fe90a93ae71ed648fe8b49c7cfa3003` |
| Integridade | CRC aprovado; 731 arquivos; sem nomes duplicados |
| Execução | `ProfaneEcho_Beta_Final_v1.0_Windows/ProfaneEcho/ProfaneEcho.exe` |
| Auditoria | 577 assets, 21 referências TMX/TSX e 75 módulos Python conferidos |
| Dados pessoais | Saves, preferências e logs ausentes |

O `.zip.sha256` acompanha o ZIP. Os testes usam extrações separadas.
A auditoria compara `itens.json`, os recursos e o bytecode ao fonte e confere
créditos, fontes de fallback e glifos portugueses.

Foram excluídos do ZIP 271 arquivos da entrada de áudio, 5.082 da entrada de
arte e um arquivo compactado de desenvolvimento. Permanecem os recursos de
execução, incluindo os três ícones, o teclado CC0 e as três imagens de interface
lygame usadas no jogo. O pack original lygame não é redistribuído.
Essa seleção técnica **não resolve as autorizações pendentes**.

## RC1 consolidada

- Quatro fases, depósito do Arsenal, galeria inferior e alcova dos Corredores.
- Evolução no Ecofoco por mouse/teclado, consumo de Ecos e atributos persistentes.
- Atmosfera configurável, cache de tiles e correção da ordem da HUD e dos menus.
- Recursos compatíveis com PyInstaller; dados pessoais ao lado do EXE.
- Três relíquias únicas, sem bônus e sem mudança no formato de saves.
- Nomes e descrições completos no inventário, inclusive a 150%.

A `main` local inclui a RC1 completa: `core/runtime.py`, `ui/atmosfera.py`,
evolução, mapas expandidos, scripts e testes. Não se limita aos três itens novos.
Detalhes: [relatório do easter egg](RELATORIO_EASTER_EGG_ONE_MORE_TRY.md).

## Validação

Ambiente: Windows, Python 3.14.7, pygame-ce 2.5.7, NumPy 2.5.4,
pytest 9.2.0 e PyInstaller 6.22.3.

| Verificação | Resultado |
|---|---|
| `python -m pytest -q --tb=short` | 462 aprovados: 444 anteriores + 18 novos; nenhuma perda |
| Cópia isolada da árvore selecionada para Git | 461 aprovados e 1 pulado (pack opcional lygame ausente); 462 coletados; percurso das três relíquias aprovado |
| `python scripts/validar_beta_final.py` | Campanha e chefe concluídos; 7.649 frames |
| `python scripts/validar_expansao.py` | Desvios e chefe concluídos; 10.048 frames |
| `python scripts/validar_one_more_try.py --capturas` | Três relíquias e chefe; 11.909 frames |
| Mapas atuais | Celas, Arsenal, Corredores e Arena sem problemas |
| Mapas legados | Quatro avisos de camadas opcionais ausentes; nenhum erro novo |
| `git diff --check` | Aprovado |
| Build Windows | Concluído em 24,99 s |
| Recursos extraídos do ZIP | Campanha concluída, três ícones carregados e três relíquias coletadas |
| EXE real | WinError 4551; abertura bloqueada pelo Controle de Aplicativo |

Os percursos usam teclado simulado e física, IA e combate reais. Testes cobrem
coleta, save/load, revisita e morte/respawn sem duplicação, além de textos em
100% e 150%. [Evidência compacta](beta/one_more_try/validacao.json).
JUnit, logs e capturas completos permanecem localmente em
`docs/beta/easter_egg_20261210/`.

## Limitação do executável

Na extração descartável `_rc1_auditada_one_more_try_20261210`, iniciar o EXE
retornou **WinError 4551: uma política de Controle de Aplicativo bloqueou este
arquivo**. Nenhuma política foi alterada ou contornada.

O bytecode e os recursos foram conferidos, mas **save/load, ícones e renderização
dentro deste EXE não foram comprovados**. Testes da entrega anterior não são
usados como prova do novo binário. Falta iniciar esta versão em um Windows
autorizado e realizar avaliação manual, incluindo áudio e fluidez.

## Preservação

O backup `backups/ProfaneEcho_PreOneMoreTry_20261210.zip` contém 7.043 arquivos,
com CRC e hashes verificados. SHA-256:
`bfbebf13448a61ce3cf922b61d8acc1230ae746e7668cdfed6c98be547a6267e`.
O relatório anterior, os originais das artes e os dados pessoais ficam locais.
As cópias organizadas em `_entrada/easter_egg_one_more_try/` são idênticas aos
originais. Nenhum backup ou release anterior foi sobrescrito.

| Release preservada | SHA-256 |
|---|---|
| `ProfaneEcho_Beta_Final_Windows.zip` | `319693b3e6411d96b6b0dcf824d21469b93d0851b79a7a0db11aa8951b3d2f50` |
| `ProfaneEcho_Expansao_RC1_Auditada_Windows.zip` | `4ad5b55c3b124216e752e3699886bfa703cbb240e83a4b0cdd04a353b4f17c08` |
| `ProfaneEcho_Expansao_RC1_Windows.zip` | `5f52da9af9ff5f428fc9b07edd80dd6efd7739f72359c53462c397c93af5c980` |
| `ProfaneEcho_Beta_Windows.zip` | `dfefdcb7de5f43667d6f606ea9ec7f74df9c56b808a58cd591111b14adc7ade9` |

## GitHub e pendências

Repositório confirmado: `Andre-rian/jogo-max`. A `origin/main` consultada segue
em `cc7f40c67faf40393bcba0fd1ee1ffc422849acc`, anterior à entrega completa.
O usuário autorizou add/commit/push. O impedimento é a condição explícita de
não publicar assets sem licença de redistribuição:

1. Falta confirmar autorização das três artes e da representação de PeLezin para GitHub e ZIP.
2. Há 42 áudios `SEM_REGISTRO` e 116 `LICENCA_GENERICA` na [auditoria](audio/AUDITORIA_LICENCAS.csv).
3. Falta a autorização exigida por AlkaKrab para jogo de código aberto, conforme o registro local do pacote musical.

Não foram presumidas permissões ou inventados créditos. Substituir ou omitir
áudios pendentes muda a distribuição e precisa ser definido antes de publicar.
Commits, integração local e SHA remoto: [PUBLICACAO.json](beta/one_more_try/PUBLICACAO.json).
**Não há push ou GitHub Release concluídos desta versão.** O CLI `gh` não foi
encontrado; [passos de publicação](distribuicao/PUBLICAR_BETA_FINAL.md).

## Avaliação escolar

Extraia o ZIP inteiro, abra `ProfaneEcho/ProfaneEcho.exe` e selecione um slot
vazio. Confira espada, poções, inventário, Ecofoco, save/load em área segura,
desvios e Fim da Beta. As relíquias são opcionais e ficam na aba Chaves.
O [README](../README.md) reúne controles e execução pelo código-fonte.

Commit de implementa??o na `main` local: `a97f098a122ab6dae4eb2102bdab8d50add9a55d`.
O registro documental posterior ? identificado em `PUBLICACAO.json`; nenhum
SHA desta entrega foi publicado no remoto.

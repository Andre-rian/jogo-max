# Profane Echo — The Last Dance

**Beta final v1.0.1**, preparada em **11/12/2026** para avaliação escolar em **12/12/2026**. Jogo 2D de ação e exploração em fantasia sombria, com quatro fases principais, duas áreas opcionais, evolução de atributos, três relíquias colecionáveis e encerramento após a batalha final.

## Sinopse

Partindo do Bloco das Celas Esquecidas, explore o calabouço de um castelo, recupere a Espada Longa, reúna recursos e enfrente os inimigos que guardam a passagem. Os Ecofocos permitem descansar e investir Ecos em atributos. A beta termina após a derrota do chefe, no início do caminho para o topo do castelo.

## Instalar e jogar no Windows

Pacote: **`ProfaneEcho_Beta_Final_v1.0.1_Windows.zip`**.

O ZIP foi construído e auditado: **55.790.275 bytes**, SHA-256 `317974a7eea0ea0d4f519f3fd18522ace30064197e5b16d5d5c9dd7839f135c7`. Distribuição na [página de Releases](https://github.com/Andre-rian/jogo-max/releases). O ZIP local fica em `%USERPROFILE%\Documents\ProfaneEcho\releases`.

1. Extraia o ZIP inteiro em uma pasta gravável, como Documentos.
2. Abra `ProfaneEcho_Beta_Final_v1.0.1_Windows\ProfaneEcho\ProfaneEcho.exe`.
3. Selecione **Jogar** e um slot vazio, identificado como **Novo Jogo**.

Não é necessário instalar Python. Mantenha `ProfaneEcho.exe` junto da pasta `_internal`. O pacote inclui dependências, sprites, mapas, áudio, fonte de fallback, `LEIA-ME.txt`, créditos e licenças. Se o Windows bloquear o arquivo, registre a mensagem e encaminhe ao responsável pelo computador, sem desativar as proteções.

Nesta máquina, o novo EXE foi bloqueado por **Controle de Aplicativo (WinError 4551)**. A campanha com os recursos extraídos passou, mas a abertura deste binário em uma máquina Windows autorizada ainda precisa ser conferida. Também é possível executar pelo código-fonte, conforme as instruções abaixo.

## Controles

| Tecla | Ação |
|---|---|
| `A` / `D` | Mover |
| `W` / `S` | Subir / descer escadas |
| `Espaço` | Pular |
| `S` + `Espaço` | Atravessar plataformas para baixo |
| `K` | Atacar; segurar prepara o golpe carregado |
| `E` | Interagir com portas, baús, itens e Ecofocos |
| `F` | Usar poção, após obter frascos |
| `I` | Abrir / fechar inventário |
| `Tab` | Trocar aba do inventário |
| `Esc` | Pausar ou voltar nos menus |
| Setas / `Enter` / mouse | Navegar e confirmar nos menus |
| `F11` | Alternar tela cheia |

Em **Opções > Acessibilidade**, ajuste a escala do texto. Em **Opções > Visuais**, ligue ou desligue os efeitos visuais. Essas preferências ficam salvas entre sessões.

## Estrutura da campanha

| Fase | Objetivos e desvios |
|---|---|
| Bloco das Celas Esquecidas | Aprender movimento, escadas, plataformas e interações; obter a insígnia |
| Antigo Arsenal dos Guardas | Obter a Espada Longa e o primeiro frasco; explorar o depósito opcional |
| Corredores Profundos | Reunir recursos e frascos; usar o Ecofoco; explorar a galeria inferior e sua alcova |
| Arena do Chefe | Derrotar o chefe e alcançar **Fim da Beta** |

Os dois desvios são acessíveis por escadas no piso do Arsenal e dos Corredores. Permitem retornar à rota principal e acrescentam três encontros e três baús: Atadura Gasta, Cinzas de um Eco e Lasca de Umbrita. Não são necessários para terminar a campanha. A Espada Longa exige Destreza 9 e causa 25 de dano normal com os atributos básicos, sem penalidade de equipamento.

## Relíquias do Recomeço

Estatueta de PeLezin, Ampulheta da Última Tentativa e Ídolo do Recomeço estão escondidos em baús opcionais nas Celas, no Arsenal e nos Corredores. Aparecem na aba **Chaves** do inventário e são únicos por save, inclusive após morte ou recarregamento. Não podem ser equipados ou consumidos e não concedem bônus de combate. Nenhum é necessário para terminar a campanha.

Easter egg: Relíquias do Recomeço — homenagem ao jogo One More Try e ao personagem PeLezin, desenvolvido por outro grupo do IFRN Campus Caicó.

## Instruções para o professor

Comece por um slot vazio e percorra as quatro fases. No Arsenal, use `E` no baú da espada e confira o equipamento com `I`. Colete os frascos para habilitar e ampliar as poções; use `F` quando houver vida a recuperar. Explore os desvios e volte pelas escadas.

Nos Corredores, interaja com o Ecofoco. Em **Subir de nível**, distribua pontos em Vigor, Resistência, Força ou Destreza e confirme quando houver Ecos suficientes. Teste **Pausa > Salvar**, volte ao menu e carregue o mesmo slot. A morte retorna ao checkpoint e mantém os atributos evoluídos. Finalize a batalha da arena e confira a tela **Fim da Beta** e seu botão de retorno ao menu.

O salvamento é bloqueado perto de inimigos vivos. Para avaliar save/load, use uma área segura. Os testes automatizados e seus limites estão no [relatório de entrega final](docs/RELATORIO_ENTREGA_FINAL.md).

## Saves e preferências

- Desenvolvimento: `saves.db`, `configuracoes_usuario.json` e `jogo.log` na raiz do projeto.
- Windows portátil: os mesmos arquivos são criados ao lado de `ProfaneEcho.exe`.
- O ZIP final não contém saves pessoais, preferências ou logs locais.

Para transportar uma partida, feche o jogo, guarde uma cópia e transfira `saves.db` e, se desejado, `configuracoes_usuario.json` para junto do novo EXE. A beta estável e a RC1 auditada permanecem em `releases/` como alternativas.

## Tecnologias e execução pelo código-fonte

Python, pygame-ce/SDL, NumPy, SQLite, mapas TMX/TSX editados no Tiled, pytest para validação e PyInstaller para distribuição Windows. Ambiente local validado: Python 3.14.7, pygame-ce 2.5.7 e NumPy 2.5.4.

Com Python 3.14 instalado, no PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

Para os testes, instale também `requirements-dev.txt`. O requisito de pygame-ce foi alinhado à versão usada na RC1 e nesta entrega; não houve atualização das bibliotecas durante a finalização.

## Validação e distribuição

```powershell
python -m pytest -q --tb=short
python scripts/validar_beta_final.py --capturas --saida docs/beta/nova_validacao/principal
python scripts/validar_expansao.py --capturas --saida docs/beta/nova_validacao/expansao
python scripts/validar_one_more_try.py --capturas --saida docs/beta/nova_validacao/reliquias
git diff --check
```

Use diretórios novos para preservar as evidências anteriores. Os percursos empregam teclado simulado, física, IA e combate reais e bancos SQLite temporários. A campanha automatizada não equivale a uma partida manual completa no EXE.

A suíte passou com **504 testes**, incluindo mouse e evolução nas escalas 100%, 125% e 150%. Os quatro mapas da campanha passaram na validação. Detalhes e localizações das relíquias: [relatório do easter egg](docs/RELATORIO_EASTER_EGG_ONE_MORE_TRY.md).

Na cópia isolada selecionada para Git, **503 testes passaram e 1 foi pulado**: o teste de composição da moldura opcional lygame, cujo pack restrito não está instalado. A interface dispõe de fallback. A campanha com as três relíquias também passou nessa cópia. Detalhes no [relatório final](docs/RELATORIO_ENTREGA_FINAL.md).

Com PyInstaller instalado:

```powershell
python scripts/empacotar_windows.py
```

O script cria `releases/ProfaneEcho_Beta_Final_v1.0.1_Windows` e o ZIP correspondente. Recusa destinos existentes; para outro build, use `--destino CAMINHO_NOVO`. `scripts/artefatos.py` centraliza as saídas em `Documents/ProfaneEcho`: `releases/`, `backups/`, `revisoes/` e `temporarios/`. A opção `--artefatos` tem precedência sobre `PROFANE_ECHO_ARTEFATOS` e sobre o caminho padrão. O repositório continua em `Documents/GitHub/jogo-max`.

Os packs originais de arte e áudio não entram no ZIP. Apenas os recursos de execução e os créditos são copiados; a seleção fica em `scripts/recursos_distribuicao.py`. A interface pelo código-fonte usa a moldura de fallback quando o pack opcional lygame não está instalado. As três imagens originais de PeLezin permanecem guardadas localmente; os ícones derivados têm autorização dos autores, confirmada pelo responsável em 11/12/2026.

`auditar_pacote_rc1.py` aceita `--zip`, `--extrair` e `--saida` para auditar a release final em uma extração nova. `validar_recursos_distribuicao.py` percorre a campanha com os recursos extraídos; `validar_persistencia_rc1.py` testa o EXE com saves artificiais em extração descartável identificada. Consulte os comandos e resultados no relatório de entrega antes de repetir esses testes.

Os TMX atuais são a fonte dos mapas. Não execute `gerar_mapas_beta.py` sobre a expansão: ele reconstrói a base histórica. O relatório final reúne o estado atual; os registros das entregas anteriores permanecem preservados localmente.

## Créditos

Arte, áudio e fontes estão atribuídos em [CREDITOS.md](docs/CREDITOS.md), no [inventário de arte](assets/sprites/_entrada/CREDITOS_E_LICENCAS.md) e nas [licenças dos áudios distribuídos](assets/sons/_config/LICENCAS.csv). A licença do código não substitui as licenças dos assets. Os 158 áudios sem licença comprovada foram arquivados fora da distribuição. O conjunto final contém 90 arquivos mantidos, 40 substituições de efeitos e quatro faixas CC0; a música continua nos quatro contextos do jogo. Consulte o [registro das substituições](docs/audio/DISTRIBUICAO_FINAL_20261211.json) e a [autorização de One More Try](docs/AUTORIZACAO_ONE_MORE_TRY.md).

A distribuição inclui a licença do projeto e os textos de licença do Python, pygame-ce e dependências. A tipografia usa fontes disponíveis no sistema e `pygame/freesansbold.ttf` como fallback empacotado.

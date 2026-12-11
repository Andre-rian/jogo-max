# Telas sobrepostas da cena de jogo (morte e pausa).
# Desenho puro: a lógica (estado, navegação, tempo) permanece na cena.

import pygame

from settings import Screen_widht, Screen_height
from ui.estilo import (
    Fonte_titulo, Fonte_texto,
    Roxo_espectral, Roxo_profundo, Vermelho_ritual,
    Branco_texto,
    desenhar_overlay, desenhar_titulo, desenhar_linha_ornamental,
    desenhar_eco_profano, desenhar_botao, adicionar_brilho, escurecer
)


def desenhar_tela_morte(tela, progresso):
    # fade escuro com o texto "você morreu" centralizado

    alpha = int(progresso * 200)  # máximo 200 de 255, pra tela não ficar toda preta

    desenhar_overlay(tela, alpha)

    # o texto só aparece depois do fade estar na metade
    if progresso > 0.4:
        desenhar_titulo(tela, "VOCÊ MORREU",
                        Fonte_titulo(64, negrito=True), Vermelho_ritual,
                        Screen_widht // 2, Screen_height // 2 - 40,
                        espacamento=3)
        desenhar_linha_ornamental(tela, Screen_widht // 2,
                                  Screen_height // 2 + 30, 220,
                                  escurecer(Vermelho_ritual, 0.3))


def layout_pausa(opcoes, fonte_opcao=None):
    """Geometria única para desenho, hover e clique, incluindo escala de texto."""
    fonte_opcao = fonte_opcao or Fonte_texto(28)
    largura = min(Screen_widht - 120, 560)
    altura = max(44, fonte_opcao.get_height() + 18)
    passo = max(altura + 8, int(altura * 1.16))
    ph = min(Screen_height - 120, 170 + len(opcoes) * passo)
    painel = pygame.Rect(Screen_widht // 2 - largura // 2, Screen_height // 2 - ph // 2, largura, ph)
    y_base = painel.top + 18 + Fonte_titulo(54, negrito=True).get_height() + 10 + 34
    bw = min(painel.width - 80, 360)
    return painel, [(i, pygame.Rect(painel.centerx - bw // 2, y_base + i * passo, bw, altura))
                    for i in range(len(opcoes))]


def desenhar_tela_pausa(tela, frame, opcoes, opcao_selecionada, fonte_opcao=None):
    # fundo escurecido com vinheta + leve brilho central
    desenhar_overlay(tela, 185)

    if fonte_opcao is None:
        fonte_opcao = Fonte_texto(28)
    fonte_titulo = Fonte_titulo(54, negrito=True)

    # Painel central sutil para leitura
    painel, botoes = layout_pausa(opcoes, fonte_opcao)

    # sem halo grande; apenas realce de borda/painel no desenho abaixo

    # painel
    from ui.estilo import desenhar_painel, Cinza_texto_escuro
    desenhar_painel(tela, painel, frame, cor_borda=Roxo_espectral)

    y_titulo = painel.top + 18
    desenhar_titulo(tela, "PAUSA", fonte_titulo, Roxo_espectral,
                    painel.centerx, y_titulo, espacamento=4)
    y_linha = y_titulo + fonte_titulo.get_height() + 10
    desenhar_linha_ornamental(tela, painel.centerx, y_linha, min(180, painel.width // 3),
                              Roxo_espectral)
    desenhar_eco_profano(tela, painel.centerx, y_linha, 6, frame,
                         alpha_real=True, intensidade_halo=0.0, raio_halo=0)

    for i, rect_opcao in botoes:
        opcao = opcoes[i]
        selecionado = i == opcao_selecionada
        desenhar_botao(tela, rect_opcao, opcao, selecionado,
                       frame, fonte_btn=fonte_opcao, brilho=False)

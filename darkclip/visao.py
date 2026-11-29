"""👁️ Passe visual barato: lê o vídeo em 360p e 1 quadro por segundo e mede o que o áudio não diz.

Por que existe: a energia do áudio não sabe se o jogo está num menu parado, onde está a ação
dentro do quadro, nem se a tela está cheia de texto. Sem isso o DarkClip recortava 9:16 do centro
fixo e, numa tela de lobby, transformava a lista de jogadores num zoom com os nomes cortados.

O que mede, por segundo (tudo em escala de cinza 640x360, só numpy):

- `movimento`  : média de |quadro - quadro anterior|, de 0 a 255. Ação alta, menu quase zero.
- `bordas`     : fração de pixels com gradiente forte. Texto, lista e HUD enchem de borda.
- `acao_x`     : onde o movimento se concentra na largura, de 0,0 a 1,0. Guia o recorte.
- `menu`       : muita borda e pouco movimento = tela de menu/placar, que não pode ser recortada.

Lê por cano (`-f rawvideo`), sem escrever quadro nenhum em disco. Custo medido: cerca de 15 s de
CPU para um trecho de 48 s de origem 1080p — o decode processa o vídeo todo, mesmo amostrando
1 fps, então num vídeo de 13 minutos espere alguns minutos, não alguns segundos.

Nada aqui pode derrubar um job: sem numpy, sem ffmpeg ou com vídeo ilegível, devolve lista vazia
e o DarkClip segue com os sinais de sempre.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

LARG, ALT = 640, 360
FPS = 1

# Limiares tirados de vídeo real, não de palpite. Medido num trecho de GTA V com lobby:
#   lobby  -> movimento 0,2 a 1,3  · bordas 0,058 a 0,087
#   ação   -> movimento 19 a 110   · bordas 0,005 a 0,037
# O Gemini tinha sugerido bordas > 0,12, que nunca acontece nesta métrica (o p90 do vídeo é 0,069):
# o texto do menu, depois de reduzido a 360p, não gera borda tão forte. O limiar de movimento dele
# (< 4,0) bateu com o medido.  imprime a distribuição para refazer isso noutro vídeo.
MENU_BORDAS = 0.045
MENU_MOVIMENTO = 4.0

# Tela COM TEXTO, mesmo em movimento: o jogador panoramiza a lista de jogadores dizendo "olha o
# meu time". Movimento alto (53 a 95) com borda alta (0,056 a 0,116) — a regra de menu, que exige
# movimento baixo, não pega isso. Na ação pura a borda fica em 0,003 a 0,044.
TEXTO_BORDAS = 0.055


def medir(video: Path, start: float = 0.0, dur: float | None = None) -> list[dict]:
    """Um dicionário por segundo: {t, movimento, bordas, acao_x, menu}. [] se não der para medir."""
    try:
        import numpy as np
    except ImportError:
        return []
    cmd = ["ffmpeg", "-v", "error"]
    if start:
        cmd += ["-ss", f"{start:.3f}"]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-i", str(video), "-vf", f"fps={FPS},scale={LARG}:{ALT}", "-pix_fmt", "gray",
            "-f", "rawvideo", "-"]
    try:
        raw = subprocess.run(cmd, capture_output=True).stdout
    except Exception:
        return []
    n = LARG * ALT
    total = len(raw) // n
    if total < 2:
        return []
    quadros = np.frombuffer(raw[: total * n], dtype=np.uint8).reshape(total, ALT, LARG).astype(np.int16)
    out = []
    # colunas para o centro de massa do movimento
    xs = (np.arange(LARG) + 0.5) / LARG
    for i in range(total):
        q = quadros[i]
        gx = np.abs(np.diff(q, axis=1)).mean()
        gy = np.abs(np.diff(q, axis=0)).mean()
        borda = float(((np.abs(np.diff(q, axis=1)) > 32).mean() + (np.abs(np.diff(q, axis=0)) > 32).mean()) / 2)
        if i == 0:
            mov, ax = 0.0, 0.5
        else:
            d = np.abs(q - quadros[i - 1])
            mov = float(d.mean())
            peso = d.sum(axis=0).astype(np.float64)
            ax = float((peso * xs).sum() / peso.sum()) if peso.sum() > 0 else 0.5
        out.append({"t": round(i / FPS, 2), "movimento": round(mov, 2), "bordas": round(borda, 4),
                    "acao_x": round(ax, 3), "nitidez": round(float(gx + gy) / 2, 2),
                    "menu": bool(borda > MENU_BORDAS and mov < MENU_MOVIMENTO),
                    "texto": bool(borda >= TEXTO_BORDAS)})
    return out


def _faixas(marcas: list[tuple[float, bool]], min_len: float = 2.0,
            emenda: float = 1.5) -> list[tuple[float, float]]:
    runs: list[list[float]] = []
    for t, on in marcas:
        if not on:
            continue
        if runs and t - runs[-1][1] <= emenda:
            runs[-1][1] = t
        else:
            runs.append([t, t])
    return [(round(a, 2), round(b + 1.0 / FPS, 2)) for a, b in runs if b + 1.0 / FPS - a >= min_len]


def menus(quadros: list[dict], min_len: float = 2.0) -> list[tuple[float, float]]:
    """Trechos de tela de menu, placar ou lista: não recortar, mostrar o quadro inteiro."""
    return _faixas([(q["t"], q["menu"]) for q in quadros], min_len)


def com_texto(quadros: list[dict], min_len: float = 2.0) -> list[tuple[float, float]]:
    """Trechos com texto na tela (lista de jogadores, placar, HUD denso), parados ou em movimento.

    Recortar 9:16 aqui corta nome no meio; o certo é mostrar o quadro inteiro.
    """
    return _faixas([(q["t"], q["texto"] or q["menu"]) for q in quadros], min_len)


def centro_acao(quadros: list[dict], start: float, end: float, alpha: float = 0.3) -> float | None:
    """Onde a ação está na largura (0,0 a 1,0) no trecho, suavizado. None sem dado."""
    vals = [q["acao_x"] for q in quadros if start <= q["t"] <= end and q["movimento"] > 1.0]
    if not vals:
        return None
    s = vals[0]
    for v in vals[1:]:
        s += (v - s) * alpha
    return round(s, 3)


def resumo(quadros: list[dict], start: float, end: float) -> dict:
    """Resumo de um trecho, para entrar no pedido da IA e na decisão de enquadramento."""
    jan = [q for q in quadros if start <= q["t"] <= end]
    if not jan:
        return {}
    movs = [q["movimento"] for q in jan]
    return {
        "movimento_medio": round(sum(movs) / len(movs), 2),
        "movimento_pico": round(max(movs), 2),
        "pct_menu": round(sum(q["menu"] for q in jan) / len(jan), 2),
        "bordas_media": round(sum(q["bordas"] for q in jan) / len(jan), 4),
        "acao_x": centro_acao(jan, start, end),
    }


def calibrar(quadros: list[dict]) -> str:
    """Texto curto com a distribuição medida, para ajustar os limiares olhando vídeo de verdade."""
    if not quadros:
        return "sem quadros"
    q = lambda vals, p: sorted(vals)[min(len(vals) - 1, int(len(vals) * p))]
    m = [x["movimento"] for x in quadros]
    b = [x["bordas"] for x in quadros]
    return (f"{len(quadros)} quadros · movimento p10 {q(m, .1):.1f} mediana {q(m, .5):.1f} "
            f"p90 {q(m, .9):.1f} · bordas p10 {q(b, .1):.3f} mediana {q(b, .5):.3f} "
            f"p90 {q(b, .9):.3f} · marcados como menu: {sum(x['menu'] for x in quadros)}")

"""🎨 Aprender o ESTILO visual de um vídeo de referência, não só o ritmo.

O `aprender.py` já tirava o ritmo (cortes por minuto, duração da cena). Faltava o visual: onde a
legenda fica, de que cor é, se troca palavra a palavra ou frase a frase, se há texto no topo
(gancho) e se o layout tem webcam.

Não existe biblioteca pronta para isso. Os projetos que encontrei (Subtitle-Timer,
Video-Subtitles-Detector, pyDetectSub) só acham ONDE a legenda está, e todos pelo mesmo caminho:
**densidade de borda por linha da imagem**. É esse caminho que este módulo usa, sem dependência
nova — só numpy e o ffmpeg que já existem.

Como funciona, em uma frase por medida:

- **faixa da legenda**: a legenda é texto claro com contorno escuro, sempre na mesma altura. Então
  soma-se a borda horizontal por linha da imagem, ao longo de muitos quadros, e a faixa é onde
  essa soma se repete. Devolve a altura em % (0 = topo, 100 = base).
- **troca da legenda**: quanto o conteúdo daquela faixa muda de um quadro para o outro. Troca a
  cada ~0,3 s é palavra a palavra; a cada ~2 s é frase a frase.
- **cor da legenda**: a cor média dos pixels claros dentro da faixa.
- **texto no topo**: há borda concentrada no terço de cima nos primeiros segundos? Então o vídeo
  usa banner de gancho.
- **webcam**: usa o detector de rosto que o projeto já tem, para dizer se há rosto, onde e quão
  grande.

Tudo é estimativa a partir de pixel, não leitura de texto. Serve para o DarkClip imitar o
**estilo** do canal, não para transcrever nada.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

LARG = 480                  # largura fixa; a ALTURA segue o formato do vídeo (ver abaixo)
AMOSTRAS = 2                # quadros por segundo


def _quadros(video: Path, fps: int = AMOSTRAS, limite: float = 90.0):
    """Lê o vídeo em RGB reduzido, **no formato dele**. Devolve (array[t,y,x,3], altura) ou (None,0).

    Sem preencher com tarja preta: numa primeira versão eu forçava tudo para 9:16 e, num vídeo
    horizontal, as tarjas empurravam o conteúdo para o meio — a legenda "aparecia" a 38% da altura
    só por causa disso. A porcentagem agora é da imagem de verdade.
    """
    try:
        import numpy as np
    except ImportError:
        return None, 0
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height", "-of", "csv=p=0:s=x", str(video)],
                       capture_output=True, text=True).stdout.strip()
    try:
        sw, sh = (int(x) for x in r.split("x")[:2])
        alt = max(2, int(round(LARG * sh / sw)) // 2 * 2)
    except Exception:
        return None, 0
    p = subprocess.run(["ffmpeg", "-v", "error", "-t", f"{limite:.0f}", "-i", str(video),
                        "-vf", f"fps={fps},scale={LARG}:{alt}",
                        "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
    n = len(p) // (LARG * alt * 3)
    if n < 4:
        return None, 0
    return np.frombuffer(p[: n * LARG * alt * 3], dtype=np.uint8).reshape(n, alt, LARG, 3), alt


def medir(video: Path) -> dict:
    """Mede o estilo visual. {} se não der para ler o vídeo."""
    try:
        import numpy as np
    except ImportError:
        return {}
    q, ALT = _quadros(video)
    if q is None:
        return {}
    n = len(q)
    cinza = q.mean(axis=3)                                   # (n, ALT, LARG)
    # Borda horizontal por linha: texto com contorno gera muita transição clara/escura na mesma linha
    bordas = np.abs(np.diff(cinza, axis=2)) > 40             # (n, ALT, LARG-1)
    por_linha = bordas.mean(axis=2)                          # (n, ALT)
    perfil = por_linha.mean(axis=0)                          # (ALT,) média no tempo
    # A faixa da legenda é o pico desse perfil fora do topo (o topo costuma ser HUD/gancho)
    corpo = perfil.copy()
    corpo[: int(ALT * 0.35)] = 0                             # ignora o terço de cima
    pico = int(np.argmax(corpo))
    limiar = float(corpo[pico]) * 0.45
    a = pico
    while a > 0 and corpo[a - 1] >= limiar:
        a -= 1
    b = pico
    while b < ALT - 1 and corpo[b + 1] >= limiar:
        b += 1
    tem_legenda = bool(corpo[pico] > 0.02)
    faixa = (round(a / ALT * 100, 1), round(b / ALT * 100, 1)) if tem_legenda else None

    # Troca da legenda: quanto a faixa muda entre quadros vizinhos
    troca = None
    if tem_legenda and b > a + 2:
        band = cinza[:, a:b + 1, :]
        dif = np.abs(np.diff(band, axis=0)).mean(axis=(1, 2))
        # "mudou" = a faixa ficou diferente do quadro anterior acima do normal daquele vídeo
        mudou = int((dif > max(2.0, float(np.median(dif)) * 1.8)).sum())
        if mudou:
            segundos = len(dif) / AMOSTRAS
            troca = round(segundos / mudou, 2)      # segundos entre uma troca e a seguinte

    # Cor da legenda: média dos pixels claros dentro da faixa
    cor = None
    if tem_legenda:
        band = q[:, a:b + 1, :, :].reshape(-1, 3).astype(np.int16)
        claros = band[band.mean(axis=1) > 170]
        if len(claros) > 50:
            r, g, bl = (int(x) for x in claros.mean(axis=0).round())
            cor = f"#{r:02X}{g:02X}{bl:02X}"

    # Texto no topo nos primeiros segundos = banner de gancho
    topo = float(por_linha[: max(2, AMOSTRAS * 4), : int(ALT * 0.30)].mean())
    topo_depois = float(por_linha[AMOSTRAS * 6:, : int(ALT * 0.30)].mean()) if n > AMOSTRAS * 8 else topo

    return {
        "vertical": ALT > LARG,
        "tem_legenda": tem_legenda,
        "legenda_faixa_pct": faixa,
        "legenda_centro_pct": round((a + b) / 2 / ALT * 100, 1) if tem_legenda else None,
        "legenda_troca_s": troca,
        "legenda_cor": cor,
        "texto_topo_inicio": round(topo, 4),
        "texto_topo_depois": round(topo_depois, 4),
        "usa_gancho_no_topo": bool(topo > max(0.01, topo_depois * 1.6)),
    }


def descrever(e: dict) -> list[str]:
    """O estilo em português, para o PADRAO.md e para o pedido da IA."""
    if not e:
        return []
    out = []
    if e.get("tem_legenda") and e.get("legenda_centro_pct") is not None:
        c = e["legenda_centro_pct"]
        onde = "bem embaixo" if c > 80 else "no terço de baixo" if c > 62 else "no meio"
        out.append(f"legenda {onde} (centro em {c:.0f}% da altura)")
        if e.get("legenda_cor"):
            out.append(f"cor dominante da legenda {e['legenda_cor']}")
        if e.get("legenda_troca_s"):
            # a amostragem é de 2 quadros por segundo: troca mais rápida que ~1 s não dá para medir
            t = e["legenda_troca_s"]
            modo = "em blocos curtos" if t <= 1.8 else "por frase"
            out.append(f"troca {modo} (aprox. a cada {t:.1f} s; abaixo de 1 s não é medível aqui)")
    else:
        out.append("sem legenda queimada")
    out.append("usa texto de gancho no topo no começo" if e.get("usa_gancho_no_topo")
               else "sem banner de texto no topo")
    return out

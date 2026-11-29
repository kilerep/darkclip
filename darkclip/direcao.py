"""🎬 Direção visual: planeja a CADÊNCIA do corte, entre escolher o trecho e chamar o ffmpeg.

O buraco que isto fecha: o DarkClip decidia onde o corte começa e termina e mandava renderizar.
Ninguém planejava o que a imagem faz ao longo dos 45 segundos.

Por que importa, medido: os vídeos que o dono escolheu como referência têm **33,9 cortes por
minuto** e cena média de **1,77 s**. Os cortes do DarkClip têm cerca de 10. Mas os 33,9 não são
corte de áudio — se fossem, a fala ficaria picada. São corte **visual**: o áudio corre contínuo e
a imagem troca de plano (webcam grande, jogo inteiro, layout dividido, aproximação) a cada ~2 s.

É isso que este módulo planeja. Ele não corta áudio: só decide **o que a imagem mostra em cada
pedaço**, reaproveitando os layouts que o `reframe.py` já sabe montar e que o `render.py` já sabe
desenhar.

Regras que ele respeita:
- nunca troca de plano em cima de tela de menu ou lista de nomes (ali o quadro vai inteiro);
- prefere trocar num limite real — fim de frase, corte de cena ou começo de um pico de som —
  em vez de num segundo redondo qualquer;
- no grito (pico na faixa de 2-4 kHz), mostra o rosto;
- respeita um tempo mínimo de plano, para não picotar.

Desligável com `DARKCLIP_DIRECAO=0`.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Planos que a direção sabe pedir. O render traduz cada um para o que já existe.
GAMER = "gamer"            # webcam em cima, jogo embaixo (o padrão do layout)
JOGO = "jogo"              # o quadro inteiro, com fundo desfocado — seguro para texto na tela
ROSTO = "rosto"            # webcam em tela cheia

ALVO_PADRAO = 2.0          # segundos por plano, quando não há padrão medido
MIN_PLANO = 1.2            # nunca menos que isto: abaixo disso vira pisca-pisca
MAX_PLANO = 4.0
PERTO = 0.6                # quanto se pode puxar a troca para cair num limite de verdade


@dataclass
class Evento:
    inicio: float
    fim: float
    plano: str
    motivo: str = ""


@dataclass
class Plano:
    eventos: list[Evento] = field(default_factory=list)
    alvo: float = ALVO_PADRAO
    punches: list[tuple[float, float]] = field(default_factory=list)

    @property
    def por_minuto(self) -> float:
        if not self.eventos:
            return 0.0
        dur = self.eventos[-1].fim - self.eventos[0].inicio
        return round(len(self.eventos) / max(dur, 1e-6) * 60, 1)


def alvo_do_canal(padrao: float = ALVO_PADRAO) -> float:
    """Duração de plano que o canal usa, medida nos vídeos de referência do dono."""
    try:
        from . import aprender
        import json
        p = aprender.PASTA / "padrao.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            v = d.get("cena_media_s")
            if isinstance(v, (int, float)) and v > 0:
                return max(MIN_PLANO, min(MAX_PLANO, float(v)))
    except Exception:
        pass
    return padrao


def _limites(words, cortes, picos, dur: float) -> list[float]:
    """Momentos em que trocar de plano não parece arbitrário, em ordem."""
    out: list[float] = []
    for w in (words or []):          # fim de frase
        t = w.get("end")
        if t and w.get("word", "").rstrip().endswith((".", "!", "?", ",")):
            out.append(float(t))
    out += [float(t) for t in (cortes or [])]            # corte de cena do próprio jogo
    out += [float(a) for a, _ in (picos or [])]          # começo de um pico de som
    return sorted(t for t in set(out) if 0.2 < t < dur - 0.4)


def _mais_perto(alvo: float, limites: list[float], janela: float = PERTO) -> float:
    cand = [t for t in limites if abs(t - alvo) <= janela]
    return min(cand, key=lambda t: abs(t - alvo)) if cand else alvo


def _dentro(t: float, faixas) -> bool:
    return any(a <= t < b for a, b in (faixas or []))


def planejar(dur: float, words=None, cortes=None, picos=None, gritos=None, texto=None,
             janelas_rosto=None, alvo: float | None = None) -> Plano:
    """Monta a sequência de planos do corte.

    dur           : duração do corte (s)      · words : palavras com tempo (fim de frase)
    cortes        : cortes de cena do vídeo   · picos : trechos de áudio alto [(a, b)]
    gritos        : picos na faixa da voz     · texto : telas de menu/nomes [(a, b)]
    janelas_rosto : os ÚNICOS trechos em que mostrar o rosto em tela cheia é seguro — os que o
                    `reframe` confirmou que a webcam realmente ocupa a tela. Fora deles, "rosto"
                    recortaria uma faixa do jogo e cortaria nome ao meio, que foi exatamente a
                    reclamação do dono. Vazio = nunca usa o plano de rosto.
    """
    alvo = alvo or alvo_do_canal()
    lim = _limites(words, cortes, picos, dur)
    eventos: list[Evento] = []
    t = 0.0
    rodizio = [GAMER, JOGO, GAMER, ROSTO] if janelas_rosto else [GAMER, JOGO]
    i = 0
    while t < dur - MIN_PLANO:
        fim = _mais_perto(min(t + alvo, dur), lim)
        if fim - t < MIN_PLANO:
            fim = min(t + MIN_PLANO, dur)
        meio = (t + fim) / 2
        if _dentro(meio, texto):
            plano, motivo = JOGO, "texto na tela: quadro inteiro"
        elif _dentro(meio, gritos) and _dentro(meio, janelas_rosto):
            plano, motivo = ROSTO, "grito com a webcam em tela cheia"
        else:
            plano, motivo = rodizio[i % len(rodizio)], "rodízio de planos"
            i += 1
            if plano == ROSTO and not _dentro(meio, janelas_rosto):
                plano, motivo = GAMER, "rodízio (rosto não cabe aqui)"
        if eventos and eventos[-1].plano == plano:      # dois planos iguais seguidos: estica o anterior
            eventos[-1].fim = fim
        else:
            eventos.append(Evento(round(t, 2), round(fim, 2), plano, motivo))
        t = fim
    if eventos:
        eventos[-1].fim = round(dur, 2)
    return Plano(eventos, alvo, _punches(eventos, picos))


def _punches(eventos: list[Evento], picos=None, minimo: float = 0.8) -> list[tuple[float, float]]:
    """Aproximação em plano sim, plano não — a técnica do openshorts (escala alternada a cada
    corte, para o pulo parecer troca de câmera).

    Não troca de plano: só avança um pouco a imagem do jogo durante aquele plano. Fica de fora o
    plano de rosto (ampliar rosto em tela cheia não acrescenta) e os planos curtos demais.
    """
    out: list[tuple[float, float]] = []
    k = 0
    for e in eventos:
        if e.plano == ROSTO or e.fim - e.inicio < minimo:
            continue
        k += 1
        if k % 2 == 0:
            out.append((e.inicio, e.fim))
    return out


def para_render(p: Plano) -> dict:
    """Traduz o plano para as listas que o `render.py` já entende."""
    return {
        "full": [(e.inicio, e.fim) for e in p.eventos if e.plano == ROSTO],
        "noface": [(e.inicio, e.fim) for e in p.eventos if e.plano == JOGO],
        "punch": list(p.punches),
    }


def resumo(p: Plano) -> str:
    conta: dict[str, int] = {}
    for e in p.eventos:
        conta[e.plano] = conta.get(e.plano, 0) + 1
    partes = ", ".join(f"{v}x {k}" for k, v in sorted(conta.items()))
    eventos = len(p.eventos) + len(p.punches)
    dur = (p.eventos[-1].fim - p.eventos[0].inicio) if p.eventos else 1.0
    return (f"{len(p.eventos)} planos ({partes}) + {len(p.punches)} aproximações · "
            f"{round(eventos / max(dur, 1e-6) * 60, 1)} eventos visuais por minuto · alvo {p.alvo:.2f}s")

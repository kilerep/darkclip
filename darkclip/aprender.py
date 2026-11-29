"""🎓 Aprender com vídeos de referência, e devolver isso para a IA.

O que faltava: o `darkclip.estudo` já media um vídeo de referência e escrevia um RELATORIO.md,
mas aquilo parava ali — um humano lia. Aqui o aprendizado volta para dentro do pedido que a IA
recebe na hora de escolher e montar o corte.

Como usar, em duas linhas:

    1. jogue vídeos (ou um arquivo `links.txt` com um link por linha) em `data/referencias/`
    2. rode `python -m darkclip.aprender`

Ele estuda o que ainda não estudou, junta os números de todos os estudos num padrão só e grava:

  - `data/referencias/padrao.json`  — os números (mediana entre os vídeos)
  - `data/referencias/PADRAO.md`    — o mesmo em português, para você ler e corrigir à mão

Depois disso, `bloco_prompt()` entra no pedido da IA, em `ai._select_claude`, dizendo o ritmo
medido nos SEUS vídeos de referência — não um palpite.

Mediana, e não média, de propósito: um vídeo de 32 cortes por minuto no meio de outros calmos
puxaria a média e estragaria o padrão.

Nada aqui derruba um job: sem pasta, sem vídeo ou com arquivo torto, devolve vazio e o DarkClip
segue como sempre.
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

from . import config

PASTA = config.ROOT / "data" / "referencias"
ESTUDOS = config.ROOT / "data" / "estudos"
VIDEO = {".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi"}

# Os números que valem a pena virar padrão, com o nome em português e quantas casas mostrar.
CAMPOS = {
    "cortes_por_min": ("cortes por minuto", 1),
    "cena_media_s": ("duração média da cena (s)", 2),
    "primeiro_corte_s": ("primeiro corte em (s)", 2),
    "cortes_nos_3_primeiros_s": ("cortes nos 3 primeiros segundos", 0),
    "silencio_pct": ("silêncio (%)", 1),
    "palavras_por_min": ("palavras por minuto", 0),
}


def _fontes() -> list[str]:
    """Vídeos soltos na pasta e links do links.txt."""
    if not PASTA.is_dir():
        return []
    fontes = [str(p) for p in sorted(PASTA.iterdir()) if p.suffix.lower() in VIDEO]
    txt = PASTA / "links.txt"
    if txt.exists():
        fontes += [ln.strip() for ln in txt.read_text(encoding="utf-8").splitlines()
                   if ln.strip() and not ln.strip().startswith("#")]
    return fontes


def estudar_novos(quadros: int = 24, lang: str = "pt", aviso=print) -> int:
    """Estuda o que ainda não foi estudado. Devolve quantos vídeos novos entraram."""
    from . import estudo
    novos = 0
    for fonte in _fontes():
        try:
            pasta = ESTUDOS / estudo._slug(Path(fonte).stem if Path(fonte).exists() else fonte)
            if (pasta / "dados.json").exists():
                continue
            aviso(f"Estudando {fonte}…")
            estudo.study(fonte, quadros, lang)
            novos += 1
        except Exception as e:
            aviso(f"Não deu para estudar {fonte}: {str(e)[:140]}")
    return novos


def _estudos() -> list[dict]:
    out = []
    for p in sorted(ESTUDOS.glob("*/dados.json")):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            pass
    return out


def _estilos() -> list[dict]:
    """Estilo visual dos vídeos de referência que são VERTICAIS.

    Vídeo 16:9 na pasta é fonte bruta, não Short editado: medir "onde fica a legenda" nele é medir
    o HUD do jogo. Só entra no padrão de estilo o que já está no formato de saída.
    """
    from . import estilo
    out = []
    for v in sorted(ESTUDOS.glob("*/source.mp4")):
        try:
            e = estilo.medir(v)
            if e.get("vertical"):
                out.append(e)
        except Exception:
            pass
    return out


def resumir() -> dict:
    """Junta todos os estudos num padrão só, pela mediana de cada número."""
    dados = _estudos()
    if not dados:
        return {}
    padrao: dict = {"videos": len(dados),
                    "titulos": [d.get("titulo", "")[:70] for d in dados]}
    for campo in CAMPOS:
        vals = [d[campo] for d in dados if isinstance(d.get(campo), (int, float))]
        if vals:
            padrao[campo] = round(statistics.median(vals), 2)
            padrao[f"{campo}_faixa"] = [round(min(vals), 2), round(max(vals), 2)]
    est = _estilos()
    if est:
        centros = [e["legenda_centro_pct"] for e in est if e.get("legenda_centro_pct")]
        padrao["estilo"] = {
            "videos_verticais": len(est),
            "legenda_centro_pct": round(statistics.median(centros), 1) if centros else None,
            "com_legenda": sum(bool(e.get("tem_legenda")) for e in est),
            "com_gancho_no_topo": sum(bool(e.get("usa_gancho_no_topo")) for e in est),
        }
    return padrao


def gravar(padrao: dict) -> Path | None:
    """Grava padrao.json e PADRAO.md. Devolve o caminho do .md."""
    if not padrao:
        return None
    PASTA.mkdir(parents=True, exist_ok=True)
    (PASTA / "padrao.json").write_text(json.dumps(padrao, ensure_ascii=False, indent=1), encoding="utf-8")
    linhas = ["# Padrão de edição medido nos vídeos de referência", "",
              f"Média de {padrao['videos']} vídeo(s) estudado(s). Os valores são a **mediana**; "
              "entre parênteses, o menor e o maior encontrados.", ""]
    for campo, (nome, casas) in CAMPOS.items():
        if campo in padrao:
            a, b = padrao[f"{campo}_faixa"]
            v = padrao[campo]
            fmt = lambda x: f"{x:.{casas}f}"
            linhas.append(f"- **{nome}**: {fmt(v)}  (de {fmt(a)} a {fmt(b)})")
    e = padrao.get("estilo") or {}
    if e:
        linhas += ["", "## Estilo visual (só os vídeos verticais, que são Shorts prontos)", "",
                   f"- vídeos verticais medidos: {e['videos_verticais']}",
                   f"- **legenda no centro de {e['legenda_centro_pct']}% da altura**"
                   if e.get("legenda_centro_pct") else "- legenda: não encontrada",
                   f"- com legenda queimada: {e['com_legenda']} de {e['videos_verticais']}",
                   f"- com banner de texto no topo: {e['com_gancho_no_topo']} de {e['videos_verticais']}"]
    linhas += ["", "## Vídeos estudados", ""] + [f"- {t}" for t in padrao["titulos"]]
    linhas += ["", "Para acrescentar vídeos: jogue os arquivos em `data/referencias/` (ou escreva",
               "os links em `data/referencias/links.txt`, um por linha) e rode",
               "`python -m darkclip.aprender`.", ""]
    md = PASTA / "PADRAO.md"
    md.write_text("\n".join(linhas), encoding="utf-8")
    return md


def bloco_prompt() -> str:
    """O pedaço que entra no pedido da IA. Vazio quando não há vídeo de referência estudado."""
    try:
        p = PASTA / "padrao.json"
        if not p.exists():
            return ""
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return ""
    if not d.get("videos"):
        return ""
    partes = []
    for campo, (nome, casas) in CAMPOS.items():
        if campo in d:
            partes.append(f"{nome}: {d[campo]:.{casas}f}")
    if not partes:
        return ""
    est = d.get("estilo") or {}
    extra = ""
    if est.get("legenda_centro_pct"):
        extra = (f"\nESTILO medido nos Shorts verticais de referência ({est['videos_verticais']}): "
                 f"legenda no centro de {est['legenda_centro_pct']}% da altura; "
                 f"{est['com_legenda']} de {est['videos_verticais']} com legenda queimada; "
                 f"{est['com_gancho_no_topo']} de {est['videos_verticais']} com texto no topo.")
    return ("\n\nRITMO MEDIDO NOS VÍDEOS DE REFERÊNCIA DO DONO "
            f"({d['videos']} vídeo(s) que ele escolheu como exemplo do que quer):\n"
            + "; ".join(partes) + "." + extra +
            "\nUse isso como alvo de ritmo: um corte que caia muito longe desses números "
            "provavelmente não é o que esse canal quer. Não é regra rígida — é o gosto medido.")


def main() -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    fontes = _fontes()
    if fontes:
        print(f"{len(fontes)} fonte(s) na pasta de referências.")
    else:
        print(f"Nenhum vídeo novo em {PASTA} — usando os estudos que já existem.")
        print("Para ensinar mais: jogue vídeos nessa pasta (ou links em links.txt) e rode de novo.")
    novos = estudar_novos() if fontes else 0
    padrao = resumir()
    md = gravar(padrao)
    if not padrao:
        print("Nenhum estudo pôde ser lido.")
        return
    print(f"\n✅ {novos} vídeo(s) novo(s) estudado(s); padrão de {padrao['videos']} no total.")
    print(f"   Leia: {md}")
    print("   A partir de agora esse ritmo entra no pedido que a IA recebe.")


if __name__ == "__main__":
    main()

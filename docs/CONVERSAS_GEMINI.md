# Conversas com o Gemini

Registro das conversas tidas com o Gemini (gemini.google.com) sobre o DarkClip.
Regra deste arquivo: **o que o Gemini viu no código fica separado do que é opinião dele.**
Nada aqui foi aplicado ao código ainda — é material de decisão.

---

## 2026-11-26 — Cortes de gameplay, gancho dos 3 primeiros segundos e legenda

- **Onde:** gemini.google.com, conversa "Otimização do DarkClip para Gameplay"
  (link: https://gemini.google.com/app/fe9a85da180db845 — só abre na conta do dono).
- **Modelo:** Gemini no modo "Auto".
- **O que foi enviado:** trechos reais de `darkclip/ai.py` (regras do prompt em `_select_claude`,
  núcleo do `_select_heuristic`, lista `HOOK_WORDS`), de `darkclip/hooks.py`
  (`HOOK_TYPES`, `decide()`, `peak_window()`, `valid_teaser()`) e de `darkclip/render.py`
  (dicionário `STYLES`, cabeçalho ASS do `build_ass()`, agrupamento em blocos e destaque palavra a palavra).
- **O que NÃO foi enviado** (e que o próprio Gemini marcou como suposição): o formato exato da
  transcrição com timestamps, como os sinais 👁️/⚡/😂 entram no prompt, a implementação de
  `_with_context`, de `pick_teaser` e do remapeamento de tempos do jump cut, e como o ffmpeg
  monta a prévia e queima a legenda.
- **Pedido explícito:** separar "o que viu no código" de "opinião", e dizer, a cada número,
  se é medido, convenção da indústria ou chute.

### Frente 1 — Escolha dos cortes em gameplay

#### A) O que o Gemini viu no código (descrição, não julgamento)

- O prompt de `_select_claude` exige: duração entre `min_s` e `max_s` sem sobreposição; trecho que
  faça sentido sozinho; prender nos 2 primeiros segundos; o fim conter o desfecho, escrito em `payoff`;
  recuar o início e nunca encurtar o fim; não começar com conjunção ou muleta; ignorar intro,
  inscrição, patrocínio e despedida; variar assuntos; e tratar os sinais do público (🔥 💬) como
  mais importantes que a opinião da própria IA. As notas são `hook`, `flow`, `value`, `trend` de 0 a 100.
- O `_select_heuristic` soma:
  `score = hook*2 + q + numbers*0.5 + density*2 + opener + closing - abs(dur-target)*0.05`,
  mais `heat*12` e `talk*10`. O `opener` leva −15 quando o trecho começa em letra minúscula ou com
  palavra de `BAD_START`; `closing` vale 2 quando o trecho termina em `.`, `!` ou `?`.
- `HOOK_WORDS` tem 29 palavras, todas do nicho dark/mistério/crime/dinheiro.

#### B) Opinião e recomendação do Gemini

1. **Onde o desenho atual falha em gameplay** (apontando a regra):
   - A regra "faça sentido sozinho / não comece com conjunção ou muleta" descarta falas reativas
     típicas de gameplay ("E aí, mano, olha isso", "Mas ele tava ali!"), em que o sentido está na tela.
   - A regra "comece na frase mais forte, mesmo pulando a introdução" corta o *setup* visual que cria
     a tensão; e quando o pico é visual ou sonoro e o streamer está calado, não existe "frase mais forte".
   - A exigência de `payoff` em texto falha quando o desfecho é visual (clutch, bug, susto, morte).
   - `density = len(words)/dur` penaliza silêncio tenso, que em gameplay é carga dramática, não vazio.
   - `opener -= 15` por letra minúscula e `closing` por pontuação dependem de pontuação que a
     transcrição automática quase não produz em fala rápida e grito.
   - `HOOK_WORDS` não contém vocabulário de gameplay (clutch, bug, lag, drop, tilt, roubou, morri, quase).
   - Na heurística entram apenas `heat` e `talk`: ⚡ (áudio), 😂 (risada) e 👁️ (visual) não pontuam
     (marcado por ele como suposição, por depender de código não enviado).

2. **Sinais mensuráveis que ele recomenda somar** (sem modelo pesado):
   - **Pico de áudio relativo:** PCM mono a 16 kHz, RMS em janelas de 0,25–0,5 s, normalizado por
     z-score ou percentil *do próprio vídeo*.
   - **Corte de cena:** `ffmpeg select='gt(scene,T)'` ou diferença de histograma — marca respawn,
     death screen, cutscene, e mede o ritmo de edição.
   - **Variação de movimento:** `cv2.absdiff` em escala de cinza ou optical flow Farneback em
     resolução reduzida (160x90 ou 320x180) para rodar rápido.
   - **ROI de HUD/killfeed/placar/webcam:** template matching ou diferença de pixels em regiões
     pequenas. Ele marca como suposição que isso exige calibrar as regiões por jogo.
   - **Chat da live:** mensagens por segundo e taxa de emotes/risada — para ele, um dos sinais mais
     fortes que existem em gameplay ao vivo.

3. **Como mudar o prompt sem quebrar o nicho dark:** tornar o perfil paramétrico (`dark` vs `gameplay`)
   em vez de reescrever as regras. No perfil gameplay, dizer explicitamente que gancho e desfecho
   podem ser visuais ou sonoros, e relaxar a proibição de começar com conjunção quando houver sinal
   forte de ⚡/😂/👁️/🔥. Manter universais: duração, não sobrepor, evitar intro/patrocínio/CTA,
   variedade, e o peso maior dos sinais reais do público.

4. **Substituto do `payoff` em texto:** trocar o campo único por `payoff_type` mais uma descrição curta
   do que acontece na tela ou no áudio (`payoff_visual` / `payoff_audio`), mais uma âncora temporal
   (`payoff_offset_s` ou `end_buffer_s`). No pós-processamento, estender o fim com um pequeno padding
   depois do pico de áudio ou ação, em vez de cortar na pontuação gramatical.

### Frente 2 — Gancho dos 3 primeiros segundos

#### A) O que o Gemini viu no código

- `HOOK_TYPES` define seis tipos (`previa`, `pergunta`, `espera`, `choque`, `pov`, `acao`), com listas
  de textos fixos; `acao` tem lista vazia.
- `decide()` escolhe o tipo pelo modo forçado ou pelo que a IA sugeriu; quando o tipo é `previa` ou
  indefinido, busca a prévia em três níveis: `valid_teaser` (sugestão da IA), `peak_window` (energia)
  e `pick_teaser`. Sem IA, vira `previa` apenas se houver prévia e `dur >= 25`; se pediram prévia e
  não há momento forte, cai para `espera`.
- `peak_window` usa `hop=0.5`, `length=2.4`, `min_db=3.0`, compara com a **mediana do próprio corte**
  e só procura depois de 35% do corte.
- `valid_teaser` rejeita prévias que comecem antes de 25% do corte ou cuja duração não esteja entre
  1,0 s e 4,0 s.

#### B) Opinião e recomendação do Gemini

1. **O que erra nos 3 primeiros segundos:**
   - Uma prévia de 2,4 s mais o texto consome quase toda a janela crítica de 3 segundos e cria
     "dois começos" no clipe.
   - Falta marcação visual separando a prévia do início real (ele marca como suposição sobre o render):
     sem corte seco, zoom ou indicação de flashback, o espectador se confunde sobre o que é presente.
   - Em gameplay a tela já está cheia (HUD, chat, killfeed, webcam); o texto no topo pode cobrir
     informação do jogo.
   - **Os textos fixos são genéricos demais.** "ESPERA O FINAL…", "VAI DAR CERTO?" são clichês que o
     público reconhece como isca vazia. Opinião dele (declarada como chute): em gameplay, **sem texto
     costuma render mais que texto genérico**; texto só quando ele acrescenta contexto que falta.

2. **`peak_window` — valores sugeridos** (todos declarados por ele como chute, não medição):
   - `min_db`: **6,0 a 8,0 dB** acima da mediana, em vez de 3,0 — 3 dB é baixo demais e deixa passar
     respiração e efeito comum.
   - início da busca: **50% a 60%** do corte, em vez de 35%.
   - janela: **1,5 a 2,0 s**, em vez de 2,4 s, para isolar o pico sem diluir.
   - Ressalva dele: a mediana distorce em clipes muito silenciosos ou muito gritados.

3. **`valid_teaser` e o tamanho da prévia:** 2,4 s está numa faixa razoável (ele chama de convenção
   prática de edição: entre ~1,5 s e 3,0 s), mas **deveria variar pelo tipo de momento** — jumpscare ou
   one-tap pedem 1,2–1,8 s; clutch ou falha com reação pedem 2,0–3,0 s (chutes dele). Os limites de
   25% e de 1,0–4,0 s fazem sentido como guarda-corpo.

4. **A prévia nem sempre ajuda.** Ela estraga o clipe quando entrega o desfecho (placar final,
   vitória, item raro, a morte exata), quando quebra uma reviravolta, e quando o corte já abre quente.
   Ajuda quando há setup longo e o flash-forward mostra um fragmento **ambíguo**, de alta tensão,
   sem revelar o resultado.

5. **O que falta frente aos apps maduros** (ele marca como descrição de prática de mercado, suposição
   sobre a implementação interna de terceiros): enquadramento vertical dinâmico mantendo jogo e
   reação legíveis; gancho visual e sonoro sincronizado com a ação (corte de ritmo, zoom, legenda
   dinâmica) em vez de só um texto estático; aparar o "momento morto" dos segundos 0–2 para o clipe
   abrir em movimento; e controlar a poluição visual, para gancho, legenda, marca d'água e HUD não
   disputarem o mesmo espaço nos primeiros 3 segundos.

### Frente 3 — Legenda

#### A) O que o Gemini viu no código

- `STYLES` com cinco estilos; os dinâmicos usam `words 3` / `chars 16` e fonte 80–84 em `PlayResY=1920`;
  `minimal` usa 5 palavras / 26 caracteres e `frases` usa 4 / 22.
- `build_ass()` ancora a legenda com `Alignment 2` e `MarginV = int(H*0.29)` (ou centralizada com
  `Alignment 5` quando `middle`), escala a fonte com `k = min(1.0, H/1920) ** 0.6`, usa `BorderStyle 1`,
  `Outline max(3, bord*k)` e `Shadow 3`; o estilo `Hook` usa `BorderStyle 3`, `Outline 18*k`,
  `Alignment 8` e `MarginV H*0.12`.
- O bloco fecha quando atinge `st['words']`, estoura `st['chars']` ou a última palavra termina em
  `.`, `?` ou `!`.
- A cada palavra ativa o **bloco inteiro é reescrito** num novo `Dialogue`, mudando só a cor; a palavra
  ativa recebe `\fscx110\fscy110` (ou `\bord16` no estilo pill), e a primeira palavra do bloco recebe
  o `pop` de escala 104% → 100%.
- O gancho é um `Dialogue` de 0 até `min(3.5, duration)` com `\fad(150,250)`.

#### B) Opinião e recomendação do Gemini

1. **Blocos de 3 palavras / 16 caracteres:** perto do ideal para leitura rápida, mas o limite de
   16 caracteres é rígido demais para o português — com artigos e preposições o bloco cai muito para
   1 ou 2 palavras e as trocas ficam rápidas demais. Sugestão dele (chute): **2 a 4 palavras e
   18 a 22 caracteres** nos estilos dinâmicos, sempre em uma linha; **4 a 6 palavras e 24 a 30
   caracteres** nos estilos de frase.

2. **Destaque palavra a palavra:** o padrão de manter o bloco parado e mudar só a cor é, para ele,
   o mais legível e o melhor para retenção (estilo Hormozi/Submagic), e 10% de crescimento é sutil o
   bastante para não cansar. **Mas o risco de tremor é real:** no libass, aumentar `\fscx` de uma
   palavra dentro de um bloco centralizado faz a linha inteira ser recalculada e empurra as palavras
   vizinhas; o `\bord16` do estilo pill tem o mesmo efeito. Recomendação: destacar **só por cor**
   (ou peso/brilho, sem mudar largura) e deixar a animação de escala para o bloco inteiro na entrada,
   como o `pop` já faz.

3. **Zona segura em 9:16** (ele declara como convenção da indústria, variando por aparelho e versão
   do app): rodapé com descrição, áudio, perfil e barra de progresso ocupa os **18% a 25% inferiores**
   (chegando a 28–30% com descrição expandida); a coluna de botões à direita ocupa **12% a 16% da
   largura**, entre **35% e 82% da altura**; o topo ocupa os **10% a 14% superiores**.
   Veredito sobre o código: `MarginV = 29%` é **posição segura** e bem escolhida. O cuidado é a
   largura — nessa altura a linha pode encostar nos ícones da direita; ele sugere `MarginL`/`MarginR`
   de 8% a 12% da largura (até ~14% à direita na metade inferior). Sobre o layout gamer: pôr a legenda
   na emenda entre webcam e jogo é, segundo ele, uma das melhores posições possíveis; só conferir que
   `hook_v = top_h + H*0.10` não colide com ela.

4. **Outline 7 + Shadow 3:** suficiente na maioria dos casos, porque o contorno cria contraste local
   letra a letra. Falha com HUD muito poluído, explosões brancas ou chat passando atrás. Opinião
   (declarada como chute/prática): manter o contorno grosso como padrão — fica esteticamente melhor
   que a caixa retangular, que lembra legenda de TV antiga e tampa mais o jogo — e oferecer a caixa
   semitransparente (`BorderStyle 3` com alpha ~40–50%, ex. `&H66000000&`) como **estilo opcional**.

5. **Substituir a quebra por pontuação** (todos os números marcados por ele como chute):
   - **Pausa de áudio:** fechar o bloco quando o intervalo entre palavras for **≥ 0,25–0,35 s**,
     mesmo com 1 ou 2 palavras — sincroniza a troca com a respiração real.
   - **Duração máxima do bloco:** fechar em **1,4–1,8 s** para o bloco não travar na tela.
   - **Fronteira sintática leve:** com o bloco já em ~70% do limite, fechar antes de preposição,
     conjunção ou artigo (que, mas, porque, quando, para, com, e, ou, se) — "ELE NÃO VIU" / "O CARA"
     em vez de "ELE NÃO" / "VIU O CARA".
   - Manter `.`, `?`, `!` como **bônus**, nunca como regra única.

6. **O que mais daria retenção e o código não faz:**
   - **Dicionário de correção de termos de jogo** antes de gerar o ASS (clutch, nerf, buff, drop,
     flash, smoke, ranked, tilt, GG): erro grosseiro de transcrição derruba a credibilidade na hora.
   - **Variar o estilo nos picos:** quando o bloco coincide com pico de áudio, aumentar a fonte do
     bloco inteiro em 15–20%, trocar de estilo ou aplicar rotação leve (`\frz` entre −2° e +2°).
   - **Emoji contextual pontual**, no máximo 1 a cada 4–6 segundos, só em palavras de emoção forte.
   - **Ponte visual nos jump cuts:** micro overlap de 1–2 quadros na legenda em volta dos cortes secos,
     para o texto não piscar.
   - **Revisão antes de queimar:** expor um arquivo intermediário editável (JSON/SRT) para corrigir
     um nome próprio sem reprocessar transcrição e seleção.

### Observações de quem conduziu a conversa (Claude Code)

- Vários números do Gemini são **chute declarado por ele mesmo**, não medição: `min_db` 6–8 dB,
  busca a partir de 50–60%, janela de 1,5–2,0 s, pausa de 0,25–0,35 s, bloco de 1,4–1,8 s,
  18–22 caracteres. Antes de virar padrão, devem ser testados num vídeo de gameplay real e comparados
  com o comportamento atual.
- Os percentuais de zona segura em 9:16 são convenção, não medição desta data; valem como ponto de
  partida, não como especificação das plataformas.
- O ponto do **reflow do libass** ao usar `\fscx110` numa palavra dentro de linha centralizada é
  verificável sem IA: basta renderizar um clipe e olhar quadro a quadro. É o item mais fácil de
  confirmar ou descartar.
- O Gemini não viu `_with_context`, `pick_teaser`, o remapeamento do jump cut nem o render em si.
  Qualquer afirmação sobre essas partes é suposição dele.

---

## 2026-11-26 (parte 2) — Como analisar o vídeo, e o que falta para ser a melhor ferramenta

Mesma conversa do Gemini ("Otimização do DarkClip para Gameplay"), continuando depois das
três primeiras frentes.

### Frente 4 — Pipeline de análise (resolução e fps)

O dono lembrou que o Gemini já tinha dito, numa conversa anterior, que analisar o vídeo em
qualidade baixa e fps baixo rende mais. Esta rodada foi para fechar isso com número.

#### A) Fatos técnicos verificáveis que ele trouxe

- Pixels por quadro em 16:9: 1080p = 2.073.600; 480p (854x480) = 409.920 (~5x menos);
  360p (640x360) = 230.400 (~9x menos); 240p (426x240) = 102.240 (~20x menos);
  144p (256x144) = 36.864 (~56x menos).
- Intervalo entre quadros: 2 fps = 500 ms; 5 fps = 200 ms; 10 fps = 100 ms; 15 fps = 66,7 ms.
  Evento mais curto que o intervalo pode cair inteiro entre duas amostras e não aparecer em quadro nenhum.
- MP4 e WebM têm índice de busca (moov atom / Cues), então dá para pedir faixas de bytes (HTTP Range)
  e ler só um trecho, desde que o servidor aceite `Accept-Ranges`.
- O YouTube serve áudio e vídeo em faixas separadas (DASH), então dá para baixar só o áudio
  (~48–128 kbps) sem tocar no vídeo.

#### B) Recomendação dele

1. **Para analisar: 360p (640x360) a 4–6 fps** (chute dele). Em 360p são 9x menos pixels que 1080p,
   e entre 4 e 6 fps (167 a 250 ms) ainda se pega reação facial, susto, troca de câmera e início de
   luta. Abaixo disso perde contexto; acima de 480p/10–15 fps no vídeo inteiro o ganho não paga.
2. **O que se perde:** em 240p, uma fonte de HUD que tinha 16–20 px em 1080p fica com 3,5–4,5 px —
   **killfeed e número de HUD não sobrevivem**. Sobrevivem: barra de vida pela cor, flash de dano na
   borda, tela de morte/vitória, e a webcam se ocupar 15–20% da tela. Para ler texto de HUD o mínimo
   prático é 480p, ou recortar a região de interesse em resolução maior antes de reduzir o resto.
   A 5 fps sobrevive macro-movimento (perseguição, tiroteio de mais de 1 s, reação do corpo); some
   flick shot e one-tap (< 150 ms), muzzle flash de 1 quadro, bug de física de 1–2 quadros.
   Ressalva útil dele: mesmo quando o evento cai entre quadros, a **consequência** (HUD mudando,
   reação facial logo depois) aparece nos quadros seguintes.
3. **Funil de dois passes — ele recomenda com força:**
   - *Passe 1, barato, vídeo inteiro:* áudio completo + proxy 144p–240p a 2–3 fps; energia do áudio
     (hop 0,25–0,5 s, z-score), transcrição e palavras-gatilho, chat, corte de cena por scene score e
     `cv2.absdiff` em 160x90. Saída: 15 a 30 janelas candidatas; de 180 minutos de VOD sobram
     10 a 20 minutos úteis (taxa estimada por ele).
   - *Passe 2, caro, só nos candidatos:* 360p–480p a 6–10 fps, com Gemini validando o tipo de evento,
     o gancho e o desfecho visual — e **YuNet já aqui**, não só no render, para saber antes se há
     webcam ativa e se houve expressão forte.
4. **Quadros para IA de visão:** 360p–480p por quadro; JPEG qualidade 70–80 (`-q:v 4..6`) — abaixo de
   60 aparece bloco no texto, acima de 85 o arquivo quase dobra sem ganho. Para triagem de trecho
   longo, 15 a 30 quadros por minuto; para inspecionar um candidato de 20–40 s, 1 a 2 quadros por
   segundo. Contact sheet 3x3 com o tempo queimado em cada célula dá mais informação por chamada,
   desde que cada célula tenha ao menos 320x180; um quadro por vez só quando precisa ler detalhe fino.
   Observação dele: o próprio Gemini já amostra vídeo internamente (~1 fps em vídeo longo), então
   mandar o clipe curto em 360p/480p direto pode dispensar a grade.
5. **Não baixar o vídeo inteiro:** áudio de 2 horas pesa 50–110 MB contra 2–8 GB do 1080p. Ordem
   sugerida: (a) só áudio + metadados, roda whisper e energia; (b) proxy de vídeo com
   `bestvideo[height<=360]` (80–250 MB num vídeo longo); (c) `--download-sections "*INICIO-FIM"`
   em 1080p só nos trechos aprovados.
6. **Onde rodar cena e movimento:** nem no áudio (não tem informação visual) nem no 1080p final
   (desperdício). Depois dos sinais de áudio, num proxy de baixa resolução pedido ao yt-dlp, lendo
   direto de um pipe do ffmpeg para o NumPy:
   `ffmpeg -i proxy.mp4 -vf "fps=3,scale=160:90,format=gray" -f rawvideo pipe:1` — 14.400 bytes por
   quadro, cerca de 155 MB para uma hora de vídeo, sem salvar PNG em disco.

> **Ressalva de quem conduziu:** "qualidade baixa deixa tirar mais detalhe" não é bem assim.
> Resolução baixa **não acrescenta** detalhe nenhum — ela só torna cada quadro tão barato que dá para
> olhar **muito mais quadros** pelo mesmo custo, e para varrer o vídeo inteiro em vez de só trechos.
> Os próprios números do Gemini mostram o limite: a 240p o killfeed e o número de HUD somem.

### Frente 5 — O que falta para ser a melhor ferramenta

Foi enviada a lista completa do que o DarkClip já tem e do que já está no roadmap, para ele não
recomendar o que já existe.

#### B) Opinião dele (não há fato novo de código nesta parte)

1. **A melhoria única que ele escolheu:** ajuste automático das **fronteiras do corte** — início e
   fim do arco — cruzando a escolha da IA com áudio, fala e evento visual. Argumento: um Short morre
   mais por começar com enrolação, começar tarde demais ou terminar antes do desfecho do que por
   falta de efeito visual. O DarkClip já tem os sinais; falta a etapa de refino de borda.
2. **Ordem por impacto/esforço** (horas são chute dele):
   1. Filtro anti-enrolação no começo e anti-corte do desfecho — impacto alto, 4–8 h.
   2. Normalização de gíria e termo gamer PT-BR antes do ASS e do prompt — alto, 3–6 h.
   3. Áudio primeiro + proxy leve nos candidatos — alto (em velocidade, não em estética), 6–12 h.
   4. Reranking relativo entre os melhores candidatos — médio-alto, 4–8 h.
   5. Ritmo da legenda (quebra por pausa) e fim do tremor na palavra ativa — médio, 4–8 h.
   6. Gancho mais criterioso (sem texto genérico quando o início já prende) — médio, 3–6 h.
   7. VAD simples para não cortar em silêncio longo — médio, 4–8 h.
   8. Zoom leve e som só em pico real — médio-baixo, 6–10 h.
   9. Empacotar como .exe — baixo para a qualidade do corte, 1–3 dias.
   10. Mais integrações e métricas de rede antes de fechar o núcleo de edição — baixo, 2–5 dias.
3. **Concorrentes** (ele marca tudo como suposição de mercado, sem acesso ao código deles).
   O que o público percebe: ritmo enxuto sem pausa morta, legenda muito legível e bem quebrada,
   enquadramento vertical consistente, e arco com começo-meio-fim em vez de pedaço solto.
   O que é marketing: "nota viral" prometendo prever viralização, excesso de preset e efeito, e a
   promessa de um clique salvar qualquer vídeo.
4. **Onde o DarkClip já está melhor:** combinar sinais reais do público (heatmap, comentários com
   tempo, chat de live) com energia e visão, em vez de só transcrição; layout de gameplay e reação,
   que ferramenta genérica de talking head resolve mal; e funcionar offline, sem caixa-preta, com
   feedback do dono e controle de custo.
5. **Onde ele acha que há esforço com pouco retorno:** espalhar em PWA, MCP, formatos de exportação,
   empacotamento e integrações sociais antes de fechar o ciclo seleção → gancho → enquadramento →
   legenda em gameplay; excesso de tipos de gancho e de modelo visual quando um conjunto menor e bem
   calibrado é mais consistente; e **mexer em número fino sem medir antes e depois** num conjunto
   fixo de 10 a 15 cortes reais de teste.
6. **Métrica antes de publicar:** um `clip_quality_score` de 0 a 100 (pesos são chute dele), somando
   abertura limpa (0–25: pune silêncio inicial, muleta e hesitação nos primeiros 1,5–2,0 s),
   fechamento completo (0–25: termina em pausa natural ou depois do pico, com margem),
   densidade de sinal útil (0–25: fala relevante, picos, heatmap/comentários/chat, sinal visual) e
   qualidade técnica (0–25: áudio estourado, estalo no jump cut, perda do sujeito no enquadramento).
   Rejeitar abaixo de 55/100, ou usar a nota para reordenar antes de gastar render.

---

## 2026-11-26 — Teste do tremor da legenda (medido aqui, não é opinião)

O Gemini afirmou que `\fscx110\fscy110` na palavra ativa, dentro de um bloco centralizado,
faz o libass recalcular a linha e empurrar as palavras vizinhas. **Isso foi medido e confirmou-se.**

**Como foi medido:** `render.build_ass()` gerou o ASS real do estilo `amarelo` com as palavras
"ELE NAO VIU" (uma por segundo), queimado com ffmpeg sobre fundo preto 1080x1920, um PNG a cada
0,2 s, e a posição horizontal de cada letra medida pela coluna de pixels acesos.

**Resultado** (posição da primeira letra de cada palavra, em pixels):

| destaque em | "ELE" começa em | "NAO" começa em | "VIU" começa em |
|---|---|---|---|
| ELE (0,6–1,4 s) | 298 | 480 | 662 |
| NAO (1,6–2,4 s) | 297 | **465** | 663 |
| VIU (2,6–3,6 s) | 299 | 466 | **649** |

- As palavras saltam até **15 px na horizontal** a cada troca de destaque — "NAO" pula 15 px e
  "VIU" pula 14 px. Em tela de 1080 px de largura, é cerca de 1,4% da largura, três vezes por bloco.
- A largura das letras confirma que o `\fscx110` está sendo aplicado (a letra "N" vai de 43 para
  47 px, o "A" de 54 para 60 px).

**Teste da correção:** o mesmo ASS com o `\fscx110\fscy110` removido (destaque só por cor) foi
renderizado e medido do mesmo jeito. As letras ficam em **[305, 356, 401, 473, 522, 579, 655, 710, 731]**
do começo ao fim, com uma única variação de 1 px em uma letra (suavização de borda). **O tremor some.**

Conclusão: a recomendação do Gemini neste ponto está certa e é barata de aplicar — tirar
`\fscx110\fscy110` do destaque e, se quiser o "pulo", animar o bloco inteiro na entrada, como o
`pop` já faz na primeira palavra. Falta decidir com o dono se o destaque só por cor é suficiente
visualmente, já que ele perde o efeito de "crescer".

### Correção aplicada em 2026-11-26

Em `darkclip/render.py`, no destaque da palavra ativa, o `\fscx110\fscy110` foi removido —
o destaque agora é só pela cor:

```python
# antes
parts.append(f"{{\\c{st['hl']}\\fscx110\\fscy110}}{txt}{{\\r}}")
# depois
parts.append(f"{{\\c{st['hl']}}}{txt}{{\\r}}")
```

O `pop` de entrada do bloco (`\t(0,80,\fscx104...)`) **foi mantido**: ele anima o bloco inteiro,
não uma palavra isolada, então não desloca nada.

**Medição depois da correção**, nos cinco estilos:

| estilo | deslocamento máximo das letras |
|---|---|
| `amarelo` | 1 px (suavização de borda) |
| `verde` | 1 px (suavização de borda) |
| `caixa` | 0 px — ver nota abaixo |
| `frases` | sem destaque palavra a palavra |
| `minimal` | sem destaque palavra a palavra |

**Nota sobre o estilo `caixa`:** ele nunca teve tremor. Usa `\bord16` em vez de `\fscx`, e contorno
não muda o espaçamento no libass. As letras ficam exatamente nas mesmas colunas
(316/364/408, 476/522/577, 649/702/722) nos três estados do destaque; o que muda é só o
contorno de 16 px desenhado em volta da palavra ativa, que estende a mancha de pixels uns 15 px
para cada lado. Nenhuma mudança foi feita nesse estilo.

**O que mudou visualmente:** a palavra ativa não cresce mais 10%; fica marcada só pela cor
(amarelo no estilo `amarelo`, verde no `verde`). Se o efeito de crescer fizer falta, a alternativa
sem tremor é engrossar o contorno da palavra ativa (`\bord`), como o estilo `caixa` já faz.

### Conferência num clipe real (2026-11-26)

O teste anterior foi em fundo preto sintético. Este foi feito com imagem de verdade: os primeiros
9 segundos de `data/jobs/20261125-193951-a886f/src/clip_01_src.mp4`, em 1080x1920 com fundo
desfocado, e as palavras com tempo lidas do próprio `clip_01.ass` que o DarkClip gerou nesse job.
Estilo `amarelo`. Arquivos em `data/previews/tremor/`: `antes.mp4`, `depois.mp4` e
`comparacao.mp4` (lado a lado).

Medição no bloco "BEM TUDO VAMOS", enquanto o destaque anda pelas três palavras:

| | salto máximo de uma letra |
|---|---|
| antes (com `\fscx110`) | **22 px** |
| depois (só cor) | 3 px |

Os 22 px são maiores que os 15 px medidos no teste sintético porque as palavras deste bloco são
mais largas, então o 10% de aumento desloca mais.

**Achado secundário, não planejado:** dos 28 blocos de legenda desses 9 segundos, a maioria tem
**uma palavra só** — "AÍ?", "DINHEIRO,", "DINHEIRO,". O limite de `chars 16` do estilo estoura com
duas palavras portuguesas comuns ("DINHEIRO, DINHEIRO," tem 19 caracteres). Isso confirma na prática
a crítica do Gemini na Frente 3: com `chars 16`, o bloco vira uma palavra por vez em boa parte da
fala, e o destaque palavra a palavra perde o sentido, porque não há bloco para destacar dentro.
Nenhuma mudança foi feita nesse ponto ainda.

### Correção de um número do registro acima

O parágrafo "Achado secundário" diz que, dos 28 blocos daqueles 9 segundos, a maioria tinha uma
palavra só. **Está errado.** Os 28 são eventos `Dialogue` do ASS, e o `build_ass()` escreve **um
evento por palavra destacada**, não um por bloco. Contando blocos de verdade (texto distinto),
são 13 blocos: 3 de uma palavra, 4 de duas e 6 de três. O problema existe, mas atinge 3 de 13
blocos, não a maioria.

### `chars` de 16 para 18 (2026-11-26)

Aplicado em `darkclip/render.py`, nos três estilos com destaque palavra a palavra
(`amarelo`, `verde`, `caixa`). `minimal` (26) e `frases` (22) não foram tocados.

**Por que 18 e não os 18–22 que o Gemini sugeriu:** 20 foi testado e **quebra em duas linhas** no
pior caso. Medindo a largura do bloco renderizado em 1080x1920, com fonte 84 e contorno 7:

| | largura máxima | quebrou em duas linhas |
|---|---|---|
| `chars 18` | 865 px (de 960 úteis) | nenhum caso |
| `chars 20` | 865 px | "AQUELA MULHER GRANDE" |

Casos testados: "DINHEIRO, DINHEIRO,", "AQUELA MULHER GRANDE", "QUANDO VOCE ACHOU",
"ELE NAO VIU NADA", "PRECISO DE DINHEIRO", "COMECOU A CHOVER".

**Efeito nos mesmos 9 segundos de vídeo real:**

| | blocos de 1 palavra | de 2 | de 3 |
|---|---|---|---|
| `chars 16` | 3 | 4 | 6 |
| `chars 18` | 2 | 2 | 8 |

Vídeos em `data/previews/tremor2/`: `depois.mp4` (resultado final) e `chars_16_vs_18.mp4`
(lado a lado com o render de `chars 16`).

Nota: 18 é um teto por contagem de caracteres, que é uma aproximação grosseira da largura real —
"WWW" e "iii" contam igual. O jeito certo seria medir a largura do texto antes de fechar o bloco,
mas isso é uma mudança maior e não foi feita.

### Teste da CLI inteira (2026-11-26)

Comando, rodado com o Python do `.venv` do projeto:

```
python -m darkclip.cli clip --file data/jobs/20261125-193951-a886f/src/clip_01_src.mp4 \
    -n 1 --min 20 --max 45 --style amarelo --no-visual --no-comments
```

Resultado: `data/jobs/20261126-212104-38254/clip_01.mp4` — layout gamer, 16,9 s, 6 jump cuts,
nota 85, motor Gemini (o Claude não foi usado nesta execução), custo US$ 0,027.

Conferência no `clip_01.ass` gerado pela execução real:

- `fscx110` aparece **0 vezes** — a correção do tremor está valendo no caminho normal, não só no teste.
- Os blocos ficaram quase todos com 3 palavras ("SERÁ QUE É", "POLÍCIA OU O", "NÃO, ERA VAGABUNDO",
  "PEGAR O CARRO", "AGORA E VAZAR"), com poucos de 1 palavra, que são restos de frase ("VAMBORA.",
  "FORA.", "LUCIA!"). É o comportamento esperado com `chars 18`.

#### Dois tropeços de ambiente encontrados no caminho

1. **O Python global não serve.** Rodando com o `python` do PATH
   (`C:\Users\...\Python314\python.exe`), o job morre com
   "Vídeo sem legendas e faster-whisper não instalado". O `faster_whisper` está instalado só no
   `.venv` do projeto. Quem for rodar pela linha de comando precisa usar
   `.venv\Scripts\python.exe` (ou ativar o ambiente antes).
2. **Emoji derruba o job quando a saída não é UTF-8.** Com a saída do terminal em cp1252, a linha
   de log "🧠 Gemini lendo a transcrição…" levanta
   `'charmap' codec can't encode character '\U0001f9e0'` e o job inteiro para, depois da
   transcrição já estar pronta. Contornado com `PYTHONIOENCODING=utf-8`.
   Isso contraria a regra do projeto de que nada opcional pode derrubar o job inteiro — aqui quem
   derruba é a própria mensagem de progresso. **Não foi corrigido**, só registrado.

### Decisão do dono (2026-11-26)

**Sem emoji nos vídeos.** A sugestão do Gemini de "emoji contextual pontual" na legenda
(Frente 3, item 6) está **descartada** a pedido do dono. O mesmo vale para a ideia de emoji em
palavra-chave que está no roadmap. Fica na mesma linha das figurinhas, que já existem no código e
ficam desligadas por preferência dele.

O dono aprovou o resultado do clipe gerado com o destaque só por cor e `chars 18`.

### Conserto do emoji que derrubava o job (2026-11-26)

Novo `safe_print()` em `darkclip/pipeline.py`, usado pelo `Job.step()` e pelas duas linhas finais
da `darkclip/cli.py` (o título do corte vem da IA e também pode trazer emoji). Se o terminal não
conseguir escrever um caractere, ele vira `?` e o job segue; antes, o `print()` levantava
`UnicodeEncodeError` e matava o job depois da transcrição pronta.

**Reproduzido e conferido**, com a saída forçada em cp1252:

| | resultado |
|---|---|
| `print("\U0001F9E0 ...")` | `UnicodeEncodeError: charmap codec can't encode character` |
| `safe_print("\U0001F9E0 ...")` | escreve `? Gemini lendo a transcricao...` |

**CLI inteira rodada de novo sem o `PYTHONIOENCODING=utf-8`** (a condição que quebrava):
terminou, com a linha aparecendo como `? Gemini lendo a transcrição...`. Saída em
`data/jobs/20261126-213531-8754e/clip_01.mp4`, nota 82, gamer, 16,9 s, 6 cortes.

Isso não muda nada no vídeo: só o que aparece no terminal.

---

## 2026-11-26 — Refino das fronteiras do corte (a melhoria nº 1 do Gemini)

Implementado em `darkclip/ai.py`. Roda **depois** que o motor escolheu o trecho, para todos os
motores (Claude, Ollama, Gemini, momentos do Gemini e regras automáticas), dentro de
`select_clips()`. Envolvido em `try/except`: se falhar, o corte original passa e o job segue.

### As três regras

| função | o que faz |
|---|---|
| `_trim_opening()` | Pula até 3 trechos iniciais que são **só muleta** ("ah, então, tipo"), e só se ainda sobrar `min_s` de clipe. |
| `_finish_sentence()` | Termina a frase em curso em vez de cortar no meio dela. Vale para os dois motores; antes só a heurística fazia isso, via `_with_context`. |
| `_extend_tail()` | Se logo depois do fim há um pico de som ≥ 5 dB acima da **mediana do próprio corte**, estende até o som cair. |

O fim **nunca encurta**, tudo respeita `start + max_s + 8`, e um corte não invade o seguinte.
O que mudou fica registrado em `clip["edges"]`, por exemplo `{'desfecho': 3.78}`.

### Calibragem do limiar do som (medido, 15 janelas de 25 s de um vídeo de ação real)

| `rise` | disparou | extensão média | máxima |
|---|---|---|---|
| 3,0 dB | 14/15 | 2,25 s | 4,48 s |
| 4,0 dB | 10/15 | 1,74 s | 4,48 s |
| **5,0 dB** | **6/15** | **1,25 s** | **3,80 s** |
| 8,0 dB | 0/15 | — | — |

Escolhido 5,0 dB, que é o mesmo limiar que o `reacoes.py` já usa para achar reação.

### Trava que o teste obrigou a colocar

Com o limiar em 5 dB, os 6 disparos do rastro de som caíam **todos dentro de fala**: a regra não
estava pegando reação, estava pegando a frase seguinte, e o corte crescia uma frase por vez.
Numa rodada real da CLI isso esticou o corte de 37,42 s para 41,20 s, puxando a frase
"Tem nitro, tem nitro, tá", que não era o desfecho de nada.

Correção: pico que cai dentro de uma frase **que começa depois do fim** não conta. Terminar a frase
em curso é trabalho do `_finish_sentence`. Depois da trava, nas mesmas 15 janelas:

| | disparos |
|---|---|
| frase terminada | 14/15 (média +0,93 s, máx +2,62 s) |
| rastro de som | 1/15 |

### O que foi conferido

- Cinco casos sintéticos: enrolação no começo, frase cortada, risada depois do fim, caso em que
  aparar deixaria o clipe curto demais (não apara) e teto de `max_s` (respeitado).
- CLI inteira, três vezes, no mesmo vídeo. Na última rodada o Gemini escolheu 14,84 → 36,72 e o
  refino **não mudou nada** (`edges=None`) — o trecho já terminava em frase fechada e não havia
  pico fora de fala. É o comportamento conservador esperado.

### Limitação conhecida

`_trim_opening()` **nunca disparou** nos dados reais (0 de 15 janelas). Ele só sabe pular um
trecho inteiro, e os trechos da transcrição são frases ("Aí, entendeu?"), não muletas isoladas.
Para aparar a muleta **dentro** da primeira frase seria preciso tempo por palavra na seleção, que
hoje só existe depois, na hora de montar a legenda. Fica como ideia, não como coisa feita.

---

## 2026-11-27 — Frente 6: normalização de termos e gírias de jogo

Melhoria nº 2 da lista de impacto/esforço do Gemini. Antes das perguntas, foi enviado a ele o que
já havia sido feito, incluindo **duas correções ao que ele tinha dito**: o estilo `caixa` nunca
teve tremor (contorno não mexe no espaçamento do libass), e o `_select_heuristic` do repositório
já somava energia do áudio — o trecho que eu tinha colado estava desatualizado, então a suposição
dele de que o fallback estava cego para picos não verbais era falsa.

Código enviado: `transcribe.transcribe()`, `transcribe.slice_words()` e `pipeline._caption_words()`.

### B) Recomendação dele (não há fato novo de código nesta parte)

1. **Dois pontos, não um.** Uma camada de normalização com duas saídas:
   - para o **prompt** e os sinais (`annotate_transcript`), normaliza para a forma canônica, podendo
     até expandir sinônimos;
   - para a **legenda** (`_caption_words` → `build_ass`), corrige só com alta confiança, preservando
     pontuação, caixa e ritmo.
   Risco de corrigir cedo demais num lugar só: perde-se o registro literal do que foi dito, e o
   `emphasis` que a IA devolve pode deixar de casar com a grafia da legenda. Risco de corrigir tarde
   demais: o prompt continua recebendo a transcrição suja e escolhe pior.

2. **Contra falso positivo:** nunca trocar palavra ambígua sem contexto (mina, kill, bot, mato,
   base, rush, drop, safe, bait); exigir janela de 3 a 5 palavras em volta para os ambíguos
   ("plantar a mina" sim, "aquela mina" não); lista de bloqueio de palavras portuguesas comuns que
   o fuzzy nunca pode tocar; e só ligar a correção agressiva quando houver contexto de jogo.

3. **Como o Whisper erra** (ele marca como suposição): com `lang='pt'` tende a puxar o termo em
   inglês para algo familiar ao português — clutch virando "clasch", "cluth" ou "cuts"; nerf virando
   "nerfe"; gg virando "je je"; headshot virando "red shot". O inverso também acontece. Por isso:
   comparação exata só para erros já observados, regex com `\b` para siglas e expressões
   ("\bgg\b", "\bone\s*tap\b"), e fuzzy apenas como etapa secundária.

4. **Limites do fuzzy** (todos chute dele): até 4 caracteres, **não usar fuzzy** — uma edição muda
   quase tudo; de 5 a 7, distância máxima 1 (ou similaridade ≥ 0,80); de 8 em diante, distância
   máxima 2 (similaridade ≥ 0,78).

5. **Arquivo:** um `gamer_ptbr.json` geral mais arquivos opcionais por jogo
   (`games/valorant.json`, `games/cs.json`), mesclados em tempo de execução com o específico tendo
   prioridade. JSON porque é da biblioteca padrão, versiona bem no git e valida com schema.
   Separar `exact_and_regex` (com `context_any` opcional) de `fuzzy` (com `min_len` e `max_dist`).

6. **`initial_prompt` do Whisper:** ajuda, mas não substitui a correção depois. O prompt inicial é
   limitado (ele cita ~224 tokens no Whisper), então uma lista grande é truncada ou diluída. E tem
   risco real de **alucinação**: enchendo o prompt de gíria, o modelo força esses termos mesmo
   quando o locutor disse outra coisa, principalmente em áudio ruim. Recomendação: prompt curto, uma
   ou duas frases de contexto, mais a normalização depois.

7. **Núcleo do dicionário** (35 termos, chute dele, sem medição de frequência): clutch, one tap,
   headshot, spray, rush/rushar, drop/dropar, bait/baitar, smoke/smokar, flash/flashar,
   peek/peekar, wallbang, eco, save/salvar, retake, ace, flick, aimbot, wallhack, lag/lagado, fps,
   ping, tilt/tiltar/tiltado, nerf/nerfar, buff/buffar, meta, build, farm/farmar, gank/gankar,
   kite/kitar, aggro, cooldown, respawn, hitbox, gg, ez.

### Observação de quem conduziu

A lista dos 35 termos é a **grafia certa** deles, não os erros que o Whisper comete. Um dicionário
de correção precisa do par errado → certo, e **esse lado ninguém mediu**: os exemplos de erro que
ele deu ("clasch", "cuts", "je je") são suposição declarada dele, não observação.

O vídeo de teste que existe em disco é de ação, não de gameplay com gíria pesada, então o ganho
real não dá para medir com o que temos. Antes de escrever o dicionário, o passo honesto é rodar o
Whisper num vídeo de gameplay BR de verdade e **anotar os erros que ele realmente comete**. Sem
isso, o dicionário vira uma lista de palpites que pode estragar fala normal — exatamente o risco
que ele mesmo descreve na pergunta 2.

### Medição: o que o Whisper erra de verdade num gameplay BR (2026-11-27)

O dicionário de 35 termos do Gemini foi testado contra um vídeo real, antes de virar código.

**Vídeo:** "ROUBANDO O CARRO MAIS RÁPIDO DO GTA 6 NO STEALTH", do canal Rholter Plays,
13 min 12 s, sem legenda no YouTube — portanto transcrito pelo faster-whisper, que é o caminho que
o dicionário corrigiria. O vídeo inteiro foi transcrito, 1.806 palavras.

#### Quantos dos 35 termos apareceram

**Dois.** `stealth` (6 vezes) e `sniper` (2 vezes). Os outros 33 não aparecem nenhuma vez.
(`ace` e `miss` deram falso positivo na busca: eram "Acessar" e "missões".)

**E os dois que apareceram, o Whisper acertou todas as vezes**, inclusive a maiúscula:
"vamos tentar fazer isso tudo no Stealth", "Nós temos aqui uma Sniper Silenciada".

Ou seja: aplicado a este vídeo, o dicionário proposto teria corrigido **zero** palavras.

#### O que o Whisper errou de verdade

Os erros existem e são muitos, mas são de outra natureza:

| o que saiu | o que era | tipo |
|---|---|---|
| "é um Emerus Burble Drank" | nome do carro no GTA | **nome próprio do jogo** |
| "você pegar caos da rua" | "carros da rua" | palavra comum trocada |
| "um trecho aqui que não terão farpado" | "que não tem arame farpado" | fala corrida mal segmentada |
| "tem um mostcando ele na frente" | — | fala corrida, ininteligível |
| "pulpare falou" | — | fala corrida, ininteligível |
| "vai no cia, vai no cia" | — | fala corrida |
| "seguei o stealth no final" | "segurei o stealth" | verbo cortado |
| "eu já matei em geral" | "matei geral" | palavra inventada |

Três categorias, e só uma delas é dicionário:

1. **Nome próprio do jogo** (carro, arma, lugar, personagem) — aqui um dicionário ajuda, e é
   por jogo, como o Gemini sugeriu. Mas o conteúdo não tem nada a ver com a lista dele.
2. **Palavra comum trocada por outra parecida** ("caos" por "carros") — dicionário não resolve:
   "caos" é palavra portuguesa legítima, trocar sempre estragaria fala normal.
3. **Fala corrida mal segmentada** — a maior parte. Precisa de modelo melhor ou `initial_prompt`,
   não de tabela de substituição.

#### Conclusão

A melhoria nº 2 da lista do Gemini, **do jeito que ele a descreveu, não se sustenta neste material**.
A premissa dele era que a transcrição "erra constantemente nomes de armas, habilidades, mapas,
gírias gamer e anglicismos (clutch, nerf, buff, drop, flash, smoke, ranked, bot, tilt, GG)". Num
gameplay BR de verdade, esses termos simplesmente não foram ditos — é um vocabulário de FPS
competitivo, e o canal joga GTA.

Isso não mata a ideia, muda o alvo: um dicionário de **nomes próprios por jogo** (os carros e
armas do GTA, por exemplo) tem caso de uso real e verificado. Já a lista de gíria genérica seria
código morto, com risco de estragar fala normal.

Ressalva honesta: um vídeo só, de um canal só, de um jogo só. Num canal de Valorant ou CS o
resultado pode ser o oposto. Antes de descartar de vez, valeria medir o mesmo num vídeo de FPS
competitivo.

#### Dois tropeços de ambiente encontrados no caminho

1. `download._ytdlp()` cai em `["python3", "-m", "yt_dlp"]` quando não acha o executável `yt-dlp`
   no PATH. No Windows, `python3` bate no atalho da Microsoft Store e o job morre com
   "Python não foi encontrado; executar sem argumentos para instalar do Microsoft Store".
   Usar `sys.executable` em vez de `python3` resolveria. **Não corrigido**, só registrado.
2. Rodando pela linha de comando sem ativar o `.venv`, o `yt-dlp` não está no PATH e cai nesse
   mesmo caminho. Com `.venv\Scripts` no PATH, funciona.

---

## 2026-11-27 — Modo por jogo (🎮), começando pelo GTA

Em vez do dicionário de gíria que a medição derrubou, foi feito o que o dado sustenta: um modo por
jogo, em que o DarkClip reconhece de que jogo é o vídeo e lê um arquivo de aprendizagem sobre ele
antes de escolher os cortes.

### Como funciona

- `darkclip/jogos/<id>.md` é o arquivo de aprendizagem, em português, editável à mão. Para ensinar
  um jogo novo basta copiar `gta.md`, trocar o conteúdo e salvar com outro nome — **não precisa
  mexer em código**. Três seções, marcadas com `## `:
  `Reconhecer por` (uma palavra por linha), `Vocabulário` (nomes próprios) e `Como clipar`
  (texto livre, vai inteiro para o pedido da IA).
- `darkclip/jogos.py` lê os arquivos, descobre o jogo e monta o bloco do prompt.
- A detecção pontua acerto no título com peso 3 e na fala com peso 1, exige 3 pontos no mínimo, e
  olha só os 60 primeiros trechos da transcrição.
- `ai.select_clips(..., game=..., on_game=...)` chama a detecção e avisa no log do job.
  `game=""` descobre sozinho, `game="nenhum"` desliga, `game="gta"` força.
- Na CLI: `--jogo gta` ou `--jogo nenhum`.
- Tudo em `try/except`: arquivo faltando ou torto não derruba o job.

### Conferido

| caso | resultado |
|---|---|
| vídeo real, título + fala | gta, 10 pontos |
| só a fala, sem título | gta, 4 pontos |
| só o título | gta |
| vídeo de mistério (não é jogo) | nenhum jogo |
| `--jogo nenhum` | desligado |
| `--jogo gta` forçado num vídeo qualquer | ligado, "escolhido na mão" |
| `--jogo minecraft` (não existe) | segue sem modo, avisando quais jogos existem |

O bloco que entra no prompt tem 3.047 caracteres. Sem jogo reconhecido, é string vazia.

Foi escrita e depois **removida** uma função `para_whisper()`, que montaria um `initial_prompt`
com o vocabulário do jogo. Motivo: nada a usava, e a medição do dia mostrou que o Whisper já
acerta `stealth` e `sniper` — o risco de alucinação que o próprio Gemini descreveu não se paga.

### Rodada completa no vídeo de GTA

`python -m darkclip.cli clip "https://youtu.be/vNKRehuCQys" -n 2 --min 20 --max 45 --style amarelo
--no-visual --no-comments`

O log mostrou "🎮 Modo GTA ligado (reconhecido pelo título)". O Gemini escolheu dois trechos:

| corte | trecho | nota | render |
|---|---|---|---|
| 1 | 11:07, "Fugindo da polícia com o carro mais rápido do GTA 6" | 90 | **1,1 s — quebrado** |
| 2 | 2:38, "O momento em que o plano stealth quase falhou" | 86 | 19,8 s, ok |

Os dois títulos são de cena, não de fala — o que é o efeito esperado do arquivo de aprendizagem.

---

## 2026-11-27 — Bug encontrado: o áudio dos trechos baixados vem truncado

O corte 1 acima saiu com 1,1 s. A investigação levou a um bug que **não tem nada a ver com o modo
de jogo** e que já existia antes.

**O que acontece:** o download por trecho (`--download-sections`) às vezes entrega um arquivo cujo
**fluxo de áudio é mais curto que o de vídeo**.

| arquivo | vídeo | áudio |
|---|---|---|
| job de 27/11, clip_01_src.mp4 | 41 s | **5 s** |
| job de 27/11, clip_02_src.mp4 | 39 s | 39 s |
| job de 25/11, clip_01_src.mp4 | 82 s | **56 s** |
| job de 25/11, clip_02_src.mp4 | 100 s | **46 s** |
| job de 25/11, clip_03_src.mp4 | 94 s | 94 s |

Três de cinco trechos baixados vieram com áudio truncado, incluindo dois do job de 25/11, que é
anterior a qualquer mudança desta semana.

**Como isso destrói o clipe:** em `render_clip`, o jump cut cruza os trechos de fala com
`audio_active()`, que mede o áudio de verdade. Medindo o corte 1:

- `keep` só pela fala: 9 trechos, **24,1 s** de 33,2 s — correto, há 89 palavras no trecho.
- `audio_active()`: **1 trecho de 1,2 s** — correto também, porque depois de 5 s não existe áudio.
- Depois da interseção: **1,13 s**. O clipe inteiro virou isso.

O `audio_active` não está errado; ele está lendo um arquivo quebrado. A legenda acompanhou: o
`clip_01.ass` ficou com 6 eventos, todos dentro dos primeiros 0,55 s.

**Duas correções possíveis, nenhuma feita ainda:**

1. Na origem: descobrir por que o `--download-sections` corta o áudio e corrigir o download
   (talvez baixar áudio e vídeo em chamadas separadas e juntar, ou cortar de um arquivo maior).
2. Como rede de proteção: conferir, depois do download, se o áudio tem a mesma duração do vídeo, e
   avisar ou rebaixar o trecho quando não tiver. E, no jump cut, desconfiar do `audio_active`
   quando ele derrubar o corte para uma fração pequena do que a fala indica — hoje um sinal
   opcional está destruindo o clipe inteiro, o que vai contra a regra do projeto de que nada
   opcional pode derrubar o trabalho.

---

## 2026-11-27 — Zoom ilegível no layout gamer

O dono reclamou do corte de GTA: "muitas partes com zoom que ficou de um jeito que não dá para
entender o que é". A investigação achou **uma** causa, não o zoom em geral.

### O que estava certo

- O layout `gamer` (webcam em cima, jogo embaixo) estava correto.
- O recurso "webcam em tela cheia" (`_full_ranges`) também: disparou em 14,83–15,83 s e
  23,33–25,67 s, e o quadro extraído do vídeo nesses instantes mostra o streamer realmente
  ocupando a tela inteira. Detecção correta.

### O que estava errado

O close da reação. Em `_gamer_plan`, o `face_rect` é **um retângulo fixo**, calculado na posição
média do rosto, e depois esticado para a tela toda. Neste vídeo:

- webcam (`cam`): 474 x 304, no canto, em (1446, 315)
- `face_rect` calculado: 404 x 720, em (1498, 178)

O retângulo é 9:16, então vira um corredor alto: vai de y=178 a y=898, enquanto a webcam só ocupa
de y=315 a y=619. Mais da metade da altura é jogo e parede, e os 404 px de largura ainda são
ampliados para 1080 (2,7x). Resultado: um borrão.

Pior: a reação de 24,0 s cai **dentro** de um trecho em que a webcam já está em tela cheia. Aí o
rosto não está mais no canto, e o recorte fixo em x=1498 pegou a estante de DVDs do quarto.

### Correção

Duas travas, nenhuma delas mexe no zoom que funciona:

1. `darkclip/reframe.py` — o `face_rect` só é criado se pelo menos **70%** da sua altura couber
   dentro da webcam. Numa webcam pequena de canto não cabe, e o close é desligado
   (`face_rect = None`); o render já sabe pular o efeito nesse caso.
2. `darkclip/render.py` — janela de reação que se sobrepõe a um trecho de "webcam em tela cheia"
   é descartada. Ali não há o que ampliar: a webcam já está grande.

### Conferido

Plano recalculado no vídeo real: `face_rect: None`, layout segue `gamer`, os dois trechos de
webcam em tela cheia continuam valendo.

O corte foi refeito com `pipeline.rerender`. Nas grades de quadros, os três quadros borrados
(estante, chão, parede) sumiram; todos os quadros agora mostram rosto em cima e jogo embaixo, ou
a webcam em tela cheia nos momentos certos.

### O que NÃO foi feito

O close de reação continua indisponível para vídeos de webcam pequena — ele foi desligado, não
consertado. Para funcionar nesse caso seria preciso outra ideia (ampliar a webcam e preencher o
resto com fundo desfocado, em vez de recortar um corredor 9:16 da tela cheia).

---

## 2026-11-27 — Frente 7: o Gemini olhou o clipe pronto e criticou a edição

Pela primeira vez a conversa foi com **imagem**, não só com código. Foram enviadas duas imagens
do clipe de GTA já renderizado:

- `suspeitos.png`: três quadros lado a lado, em tamanho grande.
- `denso.png`: grade com um quadro por segundo dos 21 s, na ordem.

Mais os números reais do clipe: fonte 1920x1080, saída 1080x1920, webcam de 474x304 em (1446,315),
faixa de cima com 690 px de 1920, rosto em 77% das amostras, 19 mudanças de cena, 6 jump cuts.

### A) O que ele viu nas imagens

Ele descreveu os quadros corretamente, incluindo coisas que eu não tinha apontado: a placa do jogo
cortada na faixa de cima, o maço de cigarros da interface aparecendo ampliado, a barra amarela fina
no rodapé, e os dois momentos de rosto em tela cheia com a estante do quarto ao fundo.

Uma ressalva: ele disse que a webcam some nos quadros 14, 15 e 20 "onde aparece a água" e a
interface do cigarro. Eu só conferi os quadros 3 e 9. Os outros são observação dele, não medição
minha.

### B) Críticas dele, da pior para a menos grave

1. **Faixa de cima sem rosto.** O pior. O recorte de cima é fixo e não acompanha o rosto; quando o
   streamer sai do canto ou a cena troca, aquela faixa vira um pedaço ampliado e sem sentido do
   jogo, e o espectador vê a mesma cena duas vezes.
2. **O gancho vermelho em cima da ação.** Três segundos e meio de um retângulo vermelho grande no
   meio da tela, por cima do carro e do personagem, e logo abaixo da legenda: dois blocos de texto
   pesados empilhados na abertura.
3. **Legenda disputando espaço** com o gancho e passando sobre áreas claras do jogo.
4. **A linha preta de separação some** nos trechos escuros, e os dois planos colam visualmente.
5. **A barra de progresso amarela** é fina e de amarelo puro; em gameplay com interface embaixo,
   parece defeito gráfico.
6. **Transição seca** entre o layout dividido e o rosto em tela cheia.

### Respostas às perguntas

**Faixa de cima sem rosto — o que um editor humano faria:** esconder a webcam e voltar o jogo para
a tela inteira nesses segundos, reabrindo quando o rosto voltar. Ele descartou as outras duas
ideias com motivo: congelar o último quadro parece travamento do player, e deixar a faixa escura
desperdiça 36% da tela sem informação.

**Proporção:** 36% de webcam é demais quando a webcam original é pequena, porque ela é muito
ampliada. Ele usaria **25% a 30%** para a webcam e 70% a 75% para o jogo (chute dele). No código
isso é `GAMER_TOP = 0.36` em `reframe.py`.

**O gancho:** atrapalha. Sem banner quando a própria fala de abertura já puxa o assunto — e neste
clipe ela puxa: "CARA, TEM UNS 20 CARAS AQUI". Se usar texto, que seja de 2 a 4 palavras ligadas
ao evento real, nunca um segundo bloco genérico empilhado.

**Ferramentas que ele nomeou:** `crop` com coordenadas calculadas por quadro a partir do YuNet;
`overlay` com `enable='between(t,...)'` para trocar de layout; `drawbox` de 4 a 8 px para a linha
de separação; `drawbox` de 6 a 10 px com alpha para a barra de progresso; `xfade` nas trocas de
enquadramento; `MarginV` e `\pos` no ASS para separar legenda e gancho.

**O que um editor humano faria e o código não faz:** mover o recorte do jogo para acompanhar onde
a ação está acontecendo, em vez de centralizar sempre; e julgar se o clipe termina no ápice ou se
estica — ele apontou que este termina no cigarro, depois do ápice.

### O que dá para aplicar, por ordem de retorno

1. **Esconder a faixa da webcam quando não há rosto** e dar a tela toda ao jogo. É o pior erro, é o
   que o editor humano faria, e o código já tem a peça pronta: o `_full_ranges` já sabe detectar
   trechos por presença de rosto; falta o caminho inverso.
2. **Não desenhar o gancho quando a abertura já tem fala forte.** Uma condição, não um recurso novo.
3. **`GAMER_TOP` de 0,36 para 0,30.** Uma linha, mas muda todos os vídeos gamer: precisa ser olhado
   em mais de um clipe antes de virar padrão.
4. Linha de separação mais grossa e barra de progresso com alpha: cosmético, barato.

Nada disso foi implementado ainda.

### Os quatro consertos aplicados (2026-11-27)

Tudo medido no mesmo clipe de GTA, refeito com `pipeline.rerender`.

**1. Faixa de cima sem rosto → jogo em tela cheia** (o pior erro, e o mais trabalhoso)

- `reframe.py`: além do `_full_ranges` (rosto grande), agora calcula os trechos **sem rosto nenhum**
  com o `_lost_ranges` que já existia para o layout `track`, e guarda em `extra["noface"]`.
- Novo `_subtrai()`: tira dos trechos sem rosto o que coincide com "webcam em tela cheia". Sem isso
  os dois efeitos brigavam — no clipe real, (24,67–26,5) encostava em (23,33–25,67), e o último a
  ser desenhado ganhava. Depois da subtração sobrou (25,67–26,5).
- `render.py`: no filtro do layout gamer, mais uma saída do `split` recorta 606x1080 do centro,
  amplia para 1080x1920 e entra por `overlay ... enable='between(t,…)'` nesses trechos.
- Medido no clipe: três trechos sem rosto — (2,83–4,5), (16,67–18,0) e (25,67–26,5).

**2. Gancho genérico quando a fala já abre forte**

Duas funções novas em `hooks.py`:

- `abre_forte(words)`: a fala começa em até 0,8 s e tem 4 ou mais palavras nos primeiros 2,5 s.
- `especifico(texto, words)`: o gancho tem número, ou repete uma palavra de conteúdo dita nos
  primeiros 4 s. "ROUBOU O CARRO EM 11 SEGUNDOS" é específico; "SEGURA A RESPIRAÇÃO ATÉ O FINAL",
  não.

Quando a fala abre forte e o gancho não é específico, não se desenha gancho nenhum.

Duas tentativas antes de acertar, que valem registro:
- A primeira versão só descartava o texto **pronto do catálogo**. Não adiantou: neste clipe quem
  escreveu "Segura a respiração até o final" foi a **própria IA**, com `hook_type: espera`.
- A segunda comparava o texto com a lista do catálogo, normalizando acento e caixa. Também não
  pegou: a IA escreveu uma **variação**, não uma cópia ("ESPERA O FINAL…" é o texto pronto).
- Só o critério de conteúdo — número ou palavra da própria fala — resolveu.

**3. `GAMER_TOP` de 0,36 para 0,30**

A faixa da webcam passou de 690 px para 576 px de 1920, e o jogo ganhou 114 px. Motivo: a webcam
de origem tem 474 px de largura e era ampliada para 1080; com 30% ela estica menos e o jogo, que é
o que o público veio ver, fica maior.

**4. Linha de separação e barra de progresso**

- Linha: de 6 px `black@0.8` para 10 px `black@0.95`. Ela sumia nos trechos escuros.
- Barra: de 10 px de amarelo puro para 14 px com `@0.75` e `format=yuva420p`. Fina e opaca demais,
  parecia defeito gráfico em cima do HUD.

### Resultado

Nas grades de quadros, antes e depois:

- Sumiram os quadros em que a faixa de cima mostrava um pedaço ampliado e ilegível do jogo. Nos
  segundos sem rosto a imagem agora é uma só, contínua.
- O retângulo vermelho "SEGURA A RESPIRAÇÃO ATÉ O FINAL" não aparece mais: a abertura é
  "CARA, TEM UNS 20 CARAS AQUI", que já puxa sozinha.
- A divisão entre webcam e jogo é visível mesmo nas cenas escuras.
- A webcam ocupa menos tela e o jogo, mais.

### O que ainda não está bom

O recorte do jogo em tela cheia é **centralizado e fixo**. Num dos segundos o carro fica meio para
fora do quadro. É exatamente o que o Gemini apontou: um editor humano move o recorte para onde a
ação está. Isso não foi feito.

---

## 2026-11-28 — Frente 8: por que o GTA V saiu picado, e um corte com 1 segundo

O dono rodou o DarkClip no vídeo "VAI CHORAR??????? - GTA V COM INSTINCT FAMILY" (job
`20261127-212857-e3cec`, dois cortes, `min_s=45`, `max_s=90`, estilo `frases`) e não gostou:
um vídeo ficou picado e o outro saiu com 1 segundo. Os dois foram medidos antes de qualquer
conversa.

### Medição 1 — o jump cut não estava cortando silêncio

Corte escolhido de 70,2 s, renderizado em 45,0 s, com 10 cortes e 27,8 s removidos (40%).
Comparando cada pedaço removido com a energia do áudio — mediana do corte: **−26,0 dB**:

| pedaço | duração | média | vs. mediana | tinha fala? |
|---|---|---|---|---|
| 10,2–17,3 s | 7,0 s | −25,0 dB | **+1,0** | não |
| 23,6–23,9 s | 0,3 s | 0,0 dB | **+26,0** | não |
| 26,4–28,2 s | 1,9 s | −24,4 dB | **+1,6** | não |
| 32,5–35,1 s | 2,6 s | −22,5 dB | **+3,5** | não |
| 40,1–56,3 s | 16,2 s | −27,2 dB | −1,2 | não |
| 68,3–69,9 s | 1,6 s | −20,0 dB | **+6,0** | não |

**Nenhum era silêncio.** Um está estourado em 0,0 dB; outro é 6 dB mais alto que a mediana. O jump
cut é montado a partir das palavras (`keep_intervals`, `max_gap=0.5`), e em gameplay o intervalo
entre frases é o jogo fazendo barulho. A proteção que existia (`_loud`) usava **percentil 75 do
vídeo inteiro + 3 dB** — num vídeo de 13 minutos esse limiar nunca é alcançado pela ação local:
protegia só 4,5 s dos 70.

### Medição 2 — o corte de 1 segundo

59,9 s escolhidos, 1,1 s renderizados. O arquivo baixado do trecho tem **67 s de vídeo e 4 s de
áudio**. É o mesmo bug do `--download-sections` já registrado: agora são **4 de 7** trechos
baixados com áudio truncado, em jobs diferentes, incluindo jobs anteriores a qualquer mudança
desta semana.

### Busca por material de referência

O dono pediu para procurar algum `.md` com conteúdo mais avançado sobre sistemas de corte.
Procurei no projeto e em `C:\deploy` inteiro: **não existe nada melhor do que o que já está aqui.**
O melhor material é `docs/Plataformas de clipes com IA.md` (36 KB), que já estava no repositório e
estava sendo pouco usado. Dele saíram os números que foram levados ao Gemini:

- openshorts: corta pausas a partir de 0,36 s, deixa 0,13/0,10 s de respiro, e alterna a escala
  (1,00 / 1,12 / 1,05 / 1,16) a cada corte para o jump cut parecer troca de câmera.
- clipsmith: usa o `silencedetect` do ffmpeg (−35 dB, pausas ≥ 0,6 s, margem 0,15 s) em vez dos
  tempos da legenda, e nunca corta "like" — em português, "tipo" e "né".
- SupoClip: transcrição em unidades numeradas, e o modelo devolve **só IDs**, nunca timestamps.
- openshorts: ajusta os tempos do LLM à palavra mais próxima, no máximo 0,35 s antes e 0,45 s depois.

### B) O que o Gemini recomendou

**Regra de jump cut, em fórmula** (números declarados como chute dele). Com
`db_gap = pico do intervalo − mediana do próprio corte`:

- **cortar** quando `gap ≥ 0,8 s` e `db_gap < +2,5 dB`;
- também cortar quando `gap ≥ 3,0 s` e `db_gap < +4,0 dB`;
- **não cortar** quando `gap < 0,8 s`, quando `db_gap ≥ +4,5 dB` por pelo menos 0,6 s, ou quando o
  intervalo vem até 1,5 s antes de um pico de +5 dB (é o setup do evento).

**Silêncio vs. ação sem fala, só pelo áudio:** silêncio é nível perto ou abaixo da mediana **com
pouca variação**; ação é pico acima da mediana **ou** alta variância entre janelas curtas. Ele
acrescentou a separação por banda: fala concentra energia entre 300 Hz e 3,4 kHz, enquanto
impacto e motor pesam abaixo de 250 Hz.

**Densidade de corte:** 10 cortes em 45 s é alto. Ele recomenda **4 a 8 cortes por minuto**, até
12 só em clipe muito dinâmico, e um **teto de 25% a 30%** do material removido — nunca eliminando
um bloco contínuo de ação de 4–5 s só porque ninguém falou.

**Alternar a escala a cada corte:** vale com moderação, não a cada micro-corte — em GTA isso faz o
jogo "pulsar" e pode dar zoom em cima do HUD. Melhor: alinhar o corte a uma troca de cena natural
do jogo, ou cortar logo depois de um pico sonoro, que mascara a emenda.

**Download:** ele explica o truncamento pelo DASH (áudio e vídeo em faixas separadas e
fragmentadas; se um segmento de áudio falha ou o remux corta no limite errado, as trilhas saem com
durações diferentes) e recomenda baixar inteiro e recortar localmente com ffmpeg.

**Para a IA decidir melhor onde cortar:** mandar uma janela expandida (−8 s antes e +8 s depois do
candidato), um mapa de eventos e energia a cada 2–5 s, e pedir que ela escolha entre unidades
numeradas em vez de inventar timestamps.

### O que foi aplicado agora

1. **`pipeline._loud()` passou a usar a mediana do próprio corte + 2,5 dB**, em vez do percentil 75
   do vídeo inteiro + 3 dB. O 2,5 dB é exatamente o limiar da fórmula do Gemini.
2. **Novo `render._jumpcut_moderado()`**: a pausa mínima vai afrouxando (0,5 → 0,8 → 1,2 → 2,0 s)
   até o corte manter pelo menos 65% do material. É o teto de 35% (o Gemini sugeriu 25–30%; ficou
   um pouco mais folgado para não desligar o jump cut em vídeo de fala corrida).

**Medido no mesmo corte, antes e depois:**

| | protegido por som | sobra do corte |
|---|---|---|
| antes (p75 do vídeo +3 dB) | 4,5 s | 42,4 s de 70,2 s (**60%**) |
| depois (mediana do corte +2,5 dB) | 25,0 s | 53,6 s (**76%**) |

O material jogado fora caiu de 40% para 24%, abaixo do teto — tanto que o teto nem precisou entrar
em ação neste clipe.

### O que ainda não foi feito

- O número de cortes continua 10, agora em 53,6 s (≈11 por minuto). O teto limita **quanto** se
  remove, não **quantas vezes** se corta. A faixa de 4–8 por minuto do Gemini não é respeitada.
- O áudio truncado do download ainda não tem conserto.
- A janela expandida e o mapa de eventos no prompt não foram feitos.

### Busca no GitHub por projeto melhor (2026-11-28)

O dono pediu para procurar no GitHub arquivos `.md` e projetos deste tipo, e ver se existe algo
melhor. Foram lidas a lista `sasateguh/awesome-ai-video-for-creators`, o README do
`artbyjazi/autoclip` e um artigo de terceiro sobre o NeonClipping.

**A lista ranqueada existe e é o "arquivo md desse tipo" que faltava:**
[awesome-ai-video-for-creators](https://github.com/sasateguh/awesome-ai-video-for-creators) —
atualizada toda semana, com seções "Clipping and shorts" e "Editing automation". Ela não traz
nenhum limiar técnico (só estrelas e licença), mas serve de índice: dos 20+ projetos de clipagem
listados, `clips-studio`, `opensource-clipping`, `chopify` e `openshorts` já estavam em
`docs/REPOSITORIOS.md`.

#### Três coisas que valem a pena, e que o DarkClip não faz

**1. O LLM devolve índice de palavra, não timestamp** (`autoclip`, e o SupoClip já citado).
O README do autoclip justifica: modelo erra aritmética, mas copia bem um número que enxerga. Os
tempos são buscados depois, nos tempos medidos por palavra. No DarkClip a IA devolve
`start`/`end` em segundos e depois o `_snap` tenta consertar — é o caminho inverso, e mais frágil.

**2. Energia de voz na faixa de 2 a 4 kHz** (`NeonClipping`, segundo o artigo). Ele pontua
momentos por salto de volume contra uma **linha de base de 2 minutos**, por energia nessa faixa
(grito) e por transição de baixo para alto. É exatamente a separação por banda que o Gemini
sugeriu para distinguir fala de ação, e é barata: já temos o PCM na mão em `signals.audio_energy`.

**3. "Crop paths never interpolate across a cut"** (`autoclip`). Os planos são detectados primeiro
e enquadrados separadamente, para não existir movimento de câmera atravessando um corte. O
DarkClip tem câmera virtual com zona morta, mas não garante isso.

Outras anotações: o NeonClipping tem modo profundo com fluxo óptico Farneback e dá **15 s de
contexto de cada lado** ao LLM (bate com a janela expandida que o Gemini sugeriu), e aprende dos
votos do dono a partir de 8 avaliações — o DarkClip já tem `feedback.py` fazendo algo parecido.

#### Veredito

**Não achei um projeto que substitua o DarkClip.** Nenhum dos listados combina heatmap do YouTube,
comentários com timestamp, chat de live, energia e visão de IA como ele já faz, e vários são mais
simples. O que há são **três técnicas pontuais** acima que valem ser copiadas. Ressalva: a leitura
da lista veio parcialmente resumida por modelo, e o NeonClipping foi lido por um artigo de
terceiro, não pelo README — os números dele (2 min de linha de base, 2–4 kHz, 15 s) não estão
confirmados na fonte primária.

### Conserto do áudio truncado e o corte refeito (2026-11-28)

**Bug reproduzido na mão**, no mesmo trecho que falhou (678,28–746,20 s):

| download | vídeo | áudio |
|---|---|---|
| com `--force-keyframes-at-cuts` (como estava) | 67,87 s | **3,95 s** |
| sem a flag | 67,97 s | **38,47 s** |

Tirar a flag não resolve: o `--download-sections` trunca o áudio desse vídeo de qualquer jeito.

**Conserto:** novo `pipeline._conserta_audio()`. Depois de baixar um trecho, compara a duração das
duas trilhas; se o áudio tiver menos de 95% do vídeo, refaz o áudio a partir do `audio.m4a` do
vídeo inteiro, que o modo inteligente já baixou. Sem esse arquivo, apenas avisa e segue.

**O ponto delicado era a sincronia**, não a presença do áudio. O yt-dlp corta em quadro-chave, e o
arquivo pode não começar no segundo pedido. Por isso o novo `pipeline._alinha_audio()` usa o
pedacinho de áudio que sobrou como assinatura e o procura no áudio completo por correlação de
envelope (4 kHz, janelas de 20 ms, busca de ±6 s); se o casamento for fraco, não mexe.

Medido neste trecho: deslocamento de **0,1 s**, e o áudio do arquivo consertado passou de 3,95 s
para 67,85 s, batendo com os 67,87 s de vídeo.

Registro de um erro meu no caminho: comparei a transcrição do arquivo consertado com a do vídeo
original e li uma deriva de ~1,75 s. Era artefato — as duas transcrições quebram as frases em
pontos diferentes, então as fronteiras não são comparáveis. A correlação de envelope, que mede o
áudio direto, mostrou 0,1 s.

### O corte refeito

| | antes | depois |
|---|---|---|
| duração | 45,0 s | **58,2 s** |
| cortes | 10 | 9 |
| removido | 27,8 s (40%) | **15,1 s (21%)** |

Com mais material sobrando, o corte voltou a ter prévia (30,42–33,42 s) e 6 momentos de reação.

### As três técnicas do GitHub, aplicadas (2026-11-28)

**1. A IA devolve número de trecho, não segundo** (autoclip, SupoClip)

`signals.annotate_transcript()` agora numera cada linha (`#0`, `#1`, …). O `CLIP_SCHEMA` ganhou
`start_id`/`end_id`, e a regra no prompt diz em letra maiúscula para copiar os números em vez de
calcular segundos. O novo `ai._por_id()` converte os ids nos tempos **medidos** daqueles trechos;
se os ids não vierem ou não fizerem sentido (invertidos, fora da faixa), volta ao `_snap` sobre os
segundos, como antes. `start`/`end` continuam no schema como rede de segurança.

Conferido na transcrição real: `#10` a `#20` → (90,2 s, 177,17 s), batendo com os tempos medidos
`segs[10].start = 90,35` e `segs[20].end = 176,92` (com o recuo de 0,15 s e a sobra de 0,25 s que
o código já aplicava). Ids invertidos, fora da faixa ou ausentes devolvem `None` e caem no
caminho antigo.

**Ainda não rodou com IA de verdade:** o `rerender` reaproveita o trecho já escolhido, então o
caminho novo foi testado em unidade, não ponta a ponta. A primeira rodada completa da CLI vai
dizer se o Gemini respeita os ids.

**2. Energia de voz entre 2 e 4 kHz** (NeonClipping)

Novos `signals.band_energy()` (FFT a 16 kHz, janelas de 0,5 s, soma de potência na faixa) e
`signals.shout_ranges()` (acima de 6 dB sobre a mediana da faixa **no próprio corte**). O
`pipeline` une esses trechos aos de volume alto antes do jump cut, com o novo `_une()`.

A ideia: motor, explosão e trilha pesam nos graves; grito e risada se destacam entre 2 e 4 kHz.
Medido no corte real: 12 trechos de grito somando 13,5 s. A proteção por volume total dava 29,0 s;
juntas, 30,5 s. O ganho é modesto porque boa parte já estava protegida, mas é um sinal diferente,
que pega o grito que o volume total não distingue do barulho de fundo.

**3. O enquadramento não atravessa um corte de cena** (autoclip)

O `_camera()` já saltava no corte, mas o `_interp()` depois **espalhava esse salto** pelos quadros
até a amostra seguinte — um travelling curto por cima de uma troca de plano. Agora o `_camera()`
devolve também a marca de corte e o `_interp()` segura o valor quando o próximo ponto é um corte.

Medido num caso montado (câmera em 0,30, corte em t=1,0 levando para 0,80): **4 quadros** no meio
do caminho antes, **0** agora.

### Resultado no clipe

| | 45 s original | depois do jump cut | com as três técnicas |
|---|---|---|---|
| duração | 45,0 s | 58,2 s | **58,9 s** |
| cortes | 10 | 9 | **8** |
| removido | 27,8 s (40%) | 15,1 s (21%) | **14,3 s (20%)** |

### Rodada completa da CLI com as três técnicas (2026-11-28)

`python -m darkclip.cli clip "https://youtu.be/RbqDR8chFA4" -n 2 --min 45 --max 90 --style frases
--no-visual` → job `20261128-095628-320c4`.

**A IA respeitou os ids.** O Gemini devolveu `start_id`/`end_id` e os tempos saíram dos trechos:

| corte | ids | tempo medido do primeiro id | do último id |
|---|---|---|---|
| clip_01 | #90 → #93 | 703,28 s | 725,94 s |
| clip_02 | #72 → #78 | 575,47 s | 620,69 s |

**O conserto do áudio disparou em produção.** No log: "Refazendo o áudio do trecho (o áudio do
trecho veio com 5 s para 53 s de vídeo)". Esse é exatamente o corte que antes sairia com ~1 s;
saiu com **35,1 s**.

**Os cortes pararam de picotar:** 5 e 1 jump cuts, com 11,4 s e 1,0 s removidos, contra os 10
cortes e 27,8 s da rodada que o dono reclamou.

#### Um defeito que os ids deixaram à vista

No clip_01 a IA escolheu #90–#93, que são **22,7 s**, com `--min 45`. O código então fazia
`e = s + min_s`: esticava somando 45 segundos no relógio e terminava o corte **num segundo
inventado, no meio de uma frase**. Trocado por estender até o **fim de um trecho de fala**,
limitado por `max_s`.

Ressalva medida: neste job a transcrição vai até 742,0 s e o alvo caía em 748,1 s, fora dela — aí
não há trecho para onde estender e o comportamento volta a ser o antigo. A melhora só aparece
quando o alvo cai dentro da transcrição.

#### Dois bugs encontrados na própria rodada

1. `--style frases` **não existia na CLI**: o estilo está no `render.STYLES` e no app, mas a lista
   de opções do argparse tinha só quatro. Agora a lista vem do próprio `render.STYLES`.
2. O emoji 🎮 que eu havia posto na ajuda do `--jogo` **derrubava o `--help`** num terminal
   cp1252, com `UnicodeEncodeError`. O `safe_print` não cobre a saída do argparse. Emoji removido
   do texto de ajuda.

---

## 2026-11-28 — Frente 9: legenda errada, zoom que cortava nomes, e o passe visual 360p/1fps

### Defeito 1 — a legenda não era o que eles falavam

**Causa medida:** o vídeo tinha legenda automática do YouTube (`source.pt-orig.vtt`). Ela traz
tempo por palavra, então `_manual_subs()` dava falso e o Whisper **nunca era chamado** para o
texto da tela. O texto da legenda automática desse vídeo é ruim; saiu na tela, literalmente:
"quem tá na quinta feira disse que está havendo aqui próximo com mais 77".

**Conserto:** `download.py` passou a marcar `sub_auto` (a legenda escolhida não está em
`meta["subtitles"]`, ou seja, veio das automáticas), o `pipeline` guarda isso em
`job.data["source"]`, e `_caption_words()` chama o Whisper também nesse caso. Os **tempos** da
legenda automática continuam valendo para escolher o trecho; só o **texto da tela** passa a vir
do Whisper.

**Medido, no mesmo corte:**

| antes | depois |
|---|---|
| "história sabia foi a" | "Tem que guardar essa corrida pra história, sabia?" |
| "nissei vazou além" | "Foi a corrida que fez o Batera que tava." |
| "disso é o pior" | "É, o pior que…" |

### Defeito 2 — o zoom cortava os nomes dos jogadores

Era culpa da correção que eu tinha feito antes: nos trechos sem rosto, o jogo tomava a tela
recortando 606x1080 do centro de um quadro 1920x1080. Quando o jogo estava no **lobby**, o
recorte pegou o meio da lista de jogadores e ampliou — nomes cortados no meio.

**Conserto:** nesses trechos o quadro agora **cabe inteiro, com fundo desfocado** atrás, usando a
mesma receita que o layout `track` já usava. Perde-se tamanho, mas nada fica cortado.

### O passe visual a 360p e 1 fps

Novo `darkclip/visao.py`. Lê o vídeo por cano (`fps=1,scale=640:360`, cinza, `rawvideo`), sem
gravar quadro em disco, e mede por segundo: `movimento` (média de |quadro − anterior|), `bordas`
(fração de pixels com gradiente forte), `acao_x` (centro de massa do movimento na largura) e
`menu` (muita borda com pouco movimento).

**Custo medido:** 15,5 s de CPU para 54 quadros de um trecho de 48 s em 1080p. O Gemini estimou
"2 a 10 s" para 13 minutos — está uma ordem de grandeza abaixo, porque o decode processa o vídeo
inteiro mesmo amostrando 1 fps.

**Os limiares do Gemini não serviram.** Ele sugeriu `bordas > 0,12` e `movimento < 4,0`. Medindo o
vídeo real:

| | movimento | bordas |
|---|---|---|
| lobby | 0,2 a 1,3 | 0,058 a 0,087 |
| ação | 19 a 110 | 0,005 a 0,037 |

O limiar de movimento dele bateu; o de bordas nunca acontece (o p90 do vídeo inteiro é 0,069),
porque o texto do menu, reduzido a 360p, não gera borda tão forte. Ficou **0,045**, tirado do
próprio dado. `visao.calibrar()` imprime a distribuição para refazer isso noutro vídeo.

**Ligado no render:** no layout gamer, os trechos de menu entram na mesma lista que já manda
mostrar o quadro inteiro com fundo desfocado. Desligável com `DARKCLIP_VISAO=0`.

**Conferido no clipe:** achou o lobby em 15–22 s e 25–27 s, que é exatamente onde ele está, e o
clipe refeito mostra a lista de jogadores inteira, sem nome cortado.

### O que ficou pronto mas não ligado

`visao.resumo()` já devolve `movimento_medio`, `movimento_pico`, `pct_menu`, `bordas_media` e
`acao_x` por trecho, e fica guardado em `plan.extra["visao"]`. **Ainda não entra no pedido da IA**
nem guia o recorte pela ação (o `acao_x` é calculado e ignorado). São os dois próximos passos do
desenho que o Gemini propôs.

---

## 28/11/2026 11:16 · gemini-3.8-flash

**Pergunta:** Duas perguntas sobre o DarkClip, as duas com dado medido por mim. Separe (A) FATO do que você vê nos meus números e (B) OPINIÃO, e diga se cada número seu é medido, convenção ou chute.

PERGUNTA 1 - O HEATMAP DO YOUTUBE ("a ondinha")

O dono perguntou se dá para usar mais a ondinha que aparece na barra do YouTube quando passa o mouse. Conferi: o DarkClip JÁ usa. Hoje ele faz três coisas com o heatmap:
- marcador 🔥 em cada linha da transcrição que vai no pedido da IA, quando o valor passa de 0,55;
- entra na nota final junto com energia, comentários e visão (blend_score);
- semeia as janelas que o Whisper transcreve em vídeo longo.

O que ele NÃO fazia, e eu acabei de implementar: mandar para a IA a LISTA ranqueada dos picos. Os comentários já tinham essa lista; o heatmap não tinha. Agora o pedido inclui, por exemplo:
  707-730s (reassistido 1.00)
  0-8s (reassistido 0.77)
  357-372s (reassistido 0.75)

Dados reais deste vídeo (13 min de GTA V): o heatmap tem 100 pontos de 7,6 s cada, valor de 0,0 a 1,0. Agrupando os pontos acima de 0,6 que estão a menos de 20 s um do outro, sobram 3 picos. A IA, sem ver essa lista, escolheu um corte que contém o pico de 1,00 (acertou) e outro com heat 0,15 (fora de qualquer pico).

Perguntas:
1a) Além da lista ranqueada, o que mais dá para extrair dessa curva? Pense em derivada (onde o interesse SOBE de repente), largura do pico, e o valor do começo do vídeo, que é sempre alto porque todo mundo assiste o início e não significa nada.
1b) O pico do heatmap marca o MOMENTO, mas um corte precisa de começo e fim. Como usar o pico para definir a fronteira? Quantos segundos antes do pico começar, e quanto depois terminar?
1c) O primeiro ponto do heatmap quase sempre vale alto (aqui 0,77 nos primeiros 8 s) só porque é o começo. Como descontar esse viés com fórmula?
1d) Que peso o heatmap merece contra os outros sinais? Hoje ele é um entre cinco.

PERGUNTA 2 - AS PALAVRAS ERRADAS DA LEGENDA SÃO APELIDOS, E OS NOMES ESTÃO NA TELA

Troquei o texto da legenda para vir do Whisper em vez da legenda automática do YouTube, e melhorou muito. Mas sobraram palavras erradas, e elas têm um padrão: são APELIDOS de jogador. Exemplos do que saiu na tela:
  "colôno" (repetido 5 vezes, com acento circunflexo que o Whisper inventou)
  "fazou", "engrimar", "Sete ounando", "o NC", "FMW"

E aqui está o ponto: esse mesmo vídeo tem telas de LOBBY onde os nomes dos jogadores aparecem ESCRITOS. Eu já leio o vídeo em 360p a 1 fps e sei detectar essas telas (borda alta). Os nomes que eu li na tela incluem: ctorLudgero, eyashii, lefFF, odaatv, uninhoS07, olenBR, oolfz, arcioBandit, nDiesel85 (alguns cortados na borda do meu recorte).

Perguntas:
2a) Vale fazer OCR dessas telas de lobby para extrair os nomes e usar como vocabulário? Em 360p dá para ler nome de jogador, ou preciso extrair o quadro em resolução maior só nessas telas?
2b) Se eu tiver a lista de nomes, uso como initial_prompt do Whisper, ou corrijo depois por distância de edição? Você já me alertou que o initial_prompt pode alucinar o termo onde ninguém falou. Com nome próprio esse risco é maior ou menor?
2c) Qual ferramenta de OCR para isso em Python no Windows, sem instalar coisa pesada? Quero nome concreto.
2d) Tem jeito mais simples que eu não estou vendo? Os nomes também aparecem no chat do vídeo, na descrição e nos comentários.

Não repita conselho que já me deu: eu já tenho energia do áudio por 0,5 s, energia na faixa de 2-4 kHz, YuNet a 6 fps, corte de cena por histograma, o passe visual 360p/1fps com movimento, bordas e centro da ação, transcrição numerada com a IA devolvendo id, e arquivo de aprendizagem por jogo.


**Gemini:**

---

### PERGUNTA 1 - O HEATMAP DO YOUTUBE ("a ondinha")

#### 1a) O que mais extrair da curva (derivada, largura e subida)

**(A) FATO (dos seus dados):**
* O vídeo tem 100 amostras a cada 7,6 s.
* Há um pico em 11:47–12:10 (707–730s, valor 1.00) e outro em 05:57–06:12 (357–372s, valor 0.75).
* A IA selecionou um corte que coincidiu com o pico 1.00 e outro fora do heatmap (heat 0,15).

**(B) OPINIÃO:**
1. **Derivada de Subida ($\Delta Heat / \Delta t$):** O pico absoluto marca onde a pessoa *soltou* o cursor ou onde o clímax terminou. O início da ação está na **maior taxa de variação positiva** (onde a curva empina). Calcule a diferença finita: $\Delta H_i = H_i - H_{i-1}$. Se $\Delta H_i > 0,15$ [chute], ali começou o evento que fez a audiência rebobinar.
2. **Largura à Meia-Altura (FWHM):** Picos muito estreitos (1 ponto isolado = 7,6 s) costumam ser apenas um susto rápido ou clique acidental de navegação. Picos largos (3 ou mais pontos $\ge 0,5 \times \text{Pico}$) indicam um diálogo longo ou confronto contínuo.
3. **Ponto de Retorno (Replay Inflow):** No YouTube Desktop, quando alguém reassiste, ela clica antes do pico e deixa rodar até o pico. O ponto onde a curva começa a subir do vale anterior é a âncora real de início da piada.

---

#### 1b) Como usar o pico para definir a fronteira (segundos antes/depois)

**(A) FATO (dos seus dados):**
* Cada ponto do heatmap cobre uma janela de 7,6 s. Portanto, qualquer resolução direta do heatmap tem erro intrínseco de $\pm 3,8\text{ s}$ [medido pelo seu passo de amostragem].

**(B) OPINIÃO:**
O pico marca o clímax ou a reação (gargalhada, morte, batida). Para definir a janela bruta antes de alinhar com a transcrição/silêncio:
* **Início bruto:** $15\text{ s}$ a $20\text{ s}$ antes do ponto máximo do pico [convenção para montagem de clipes de comédia/gameplay: precisa de contexto da preparação].
* **Fim bruto:** $7\text{ s}$ a $10\text{ s}$ depois do valor do heatmap cruzar abaixo de $0,4 \times \text{Pico}$ [chute baseado no comportamento de retenção pós-punchline].
* **Filtro fino:** Nunca corte pelo segundo do heatmap. Use o heatmap só para isolar o intervalo de interesse (ex: 11:30 a 12:20) e delegue o segundo exato de corte para a pontuação da legenda ou silêncio da voz (VAD).

---

#### 1c) Como descontar o viés do começo com fórmula

**(A) FATO (dos seus dados):**
* O intervalo de 00:00 a 00:08 (0–8s) marcou 0,77 de calor puramente por retenção inicial, sem correlação necessária com o melhor momento.

**(B) OPINIÃO:**
A curva média de retenção do YouTube segue um decaimento logístico/exponencial natural nos primeiros segundos (drop-off de clique). Você deve aplicar uma curva de penalidade multiplicativa ou subtrair uma curva de referência:

**Fórmula prática (Multiplicativa Normalizada):**
$$H_{\text{corrigido}}(t) = H(t) \cdot \min\left(1,0,\; \left(\frac{t}{t_{\text{grace}}}\right)^\alpha\right)$$

* $t$: tempo em segundos do centro da amostra.
* $t_{\text{grace}} = 45\text{ s}$ [convenção de taxa de drop-off de vídeos longos de YouTube].
* $\alpha = 0,7$ [chute para suavizar a rampa].
* *Resultado prático:* Em $t = 3,8\text{ s}$ (primeiro ponto), o multiplicador é $(3,8 / 45)^{0,7} \approx 0,17$. O calor de $0,77$ vira $0,13$, eliminando falsos positivos na introdução.

---

#### 1d) Peso do heatmap contra os outros sinais

**(A) FATO (dos seus dados):**
* A IA achou o momento $1,00$ sem olhar o ranking e também achou um trecho $0,15$ que julgou bom textualmente.
* O heatmap já é 1 de 5 variáveis no seu `blend_score`.

**(B) OPINIÃO:**
O heatmap é o único dado gerado por milhares de humanos reais reagindo ao conteúdo final; todos os outros sinais (energia de áudio, 2-4 kHz, YuNet, bordas) são apenas *proxies* indiretos de interesse.
* **Proposta de Peso Relativo:** Ele deve valer **40% do blend_score** [convenção de ensemble onde existe um sinal crowdsourced com ground truth].
* **Caso de Exceção (Veto Negativo vs Positivo):** Se um trecho tem heatmap $\ge 0,80$, ele deve forçar a inclusão na lista da IA quase que obrigatoriamente. Mas um heatmap baixo (como o $0,15$ que a IA pescou) **não deve** ser vetado se a densidade de diálogo e o pico de 2-4 kHz forem altos — pode ser um momento excelente que o público original não reassistiu simplesmente porque a história seguiu em frente sem replay.

---

### PERGUNTA 2 - OS APELIDOS E A TELA DE LOBBY

#### 2a) OCR no lobby em 360p ou resolução maior?

**(A) FATO (dos seus dados):**
* No seu OCR a 360p, as palavras saíram truncadas: `ctorLudgero` (faltou o V), `arcioBandit` (faltou o M), `uninhoS07` (faltou o J), `nDiesel85` (faltou o Vi/V).

**(B) OPINIÃO:**
* **360p não serve para fontes compactas de HUD de jogo.** A altura em pixels (x-height) de letras de nomes em listas de GTA V a 360p costuma ficar abaixo de $8\text{ px}$ [medido indiretamente pelo erro de truncamento de caractere inicial]. Redes OCR (Tesseract, Paddle) exigem ao menos $16\text{ px}$ a $20\text{ px}$ de altura na letra para não fundir glifos [convenção técnica de visão computacional].
* **Solução sem pesar o pipeline:** Como você já detecta as telas de lobby a 1 fps/360p (pelas bordas altas), dispare uma extração pontual via `ffmpeg` puxando **apenas 1 quadro em 1080p** exatamente no segundo detectado (`ffmpeg -ss mm:ss -i input.mp4 -vframes 1 frame_lobby.png`). Custo computacional quase nulo e legibilidade perfeita.

---

#### 2b) `initial_prompt` no Whisper vs Pós-processamento

**(A) FATO (dos seus dados):**
* O Whisper gerou: "colôno", "fazou", "engrimar", "Sete ounando", "o NC", "FMW".
* Os nomes originais eram variações de Ludgero, MarcioBandit, JuninhoS07, etc.

**(B) OPINIÃO:**
* **Risco com nomes próprios no `initial_prompt`:** É **muito alto**. O modelo Whisper tem prior fonético e forte tendência a alucinar tokens raros colocados no prompt se o áudio contiver grunhidos, risadas ou chiado de microfone de jogo.
* **Abordagem Correta (Híbrida com Pós-processamento Estrito):**
  1. No `initial_prompt`, injete apenas uma frase contextual neutra com termos curtos: *"Gameplay de GTA V com os jogadores Ludgero, Marcio, Juninho."* Isso não força a escrita literal das strings coladas como `uninhoS07`.
  2. Faça um **dicionário de substituição fonética/edição no pós-processamento** (ex: `RapidFuzz` com Levenshtein $\ge 80\%$ de similaridade ou Double Metaphone). Exemplo: se o Whisper cuspiu "colôno", mas o lobby tem "Colono", a substituição é determinística no Python via regex/fuzzy search, sem chance do Whisper inventar fala onde não houve.

---

#### 2c) Ferramenta de OCR em Python no Windows (leve e sem tralhas)

**(B) OPINIÃO:**
* **Recomendação direta:** `rapidocr-onnxruntime` (`pip install rapidocr_onnxruntime`).
  * **Por que ela:** Roda via ONNX em CPU no Windows sem precisar compilar DLLs, não precisa de binários externos instalados no sistema operacional (ao contrário do Tesseract, que exige instalar o executável `.exe` e gerenciar `PATH`), consome cerca de 15 MB de RAM e é otimizada para detecção de linhas de texto soltas com orientação livre.
* **Alternativa se não quiser rede neural:** Se o lobby de GTA tiver fonte regular com fundo sólido, use `pytesseract` com binarização simples por threshold do OpenCV (`cv2.threshold`), mas você terá a dependência externa do binário do Tesseract instalado na máquina Windows.

---

#### 2d) Jeito mais simples (Chat, Descrição, Metadados)

**(A) FATO (da sua observação):**
* A descrição, o chat gravado e os comentários do vídeo contêm os nomes dos participantes.

**(B) OPINIÃO:**
* **Sim, ler a descrição via `yt-dlp` é 10x mais barato e confiável que OCR.**
  Ao baixar o vídeo com `yt-dlp --dump-json` ou `.description`, você já recebe o texto bruto. Youtubers brasileiros de GTA V invariavelmente colocam no corpo da descrição:
  `Participantes:`
  `- Fulano: youtube.com/...`
  `- Ciclano: @ciclano`
* **Implementação imediata:**
  1. Passe um regex simples na descrição do vídeo procurando por linhas após "Com:", "Participantes:", "Canal do" ou handles com `@`.
  2. Colete essas palavras, junte com as palavras mais citadas nos comentários (geralmente fãs marcam o timestamp do streamer favorito: *"o @marcio mito aos 10:00"*) e alimente seu arquivo de aprendizagem local antes mesmo de abrir o arquivo de vídeo no OpenCV.
* **Prioridade de fonte de vocabulário:** Descrição/Comentários (Zero processamento) > OCR do Lobby em 1080p sob demanda (Baixo processamento) > Leitura frame a frame (Inviável).

---

## 2026-11-28 — Frente 10: nomes cortados, apelidos na legenda e a "ondinha" do YouTube

### O zoom nos nomes: metade resolvido

A regra de menu que eu tinha feito exigia **movimento baixo**, então pegava o lobby parado mas não
o momento em que o jogador passa a câmera pela lista dizendo "olha o meu time". Medido:

| | movimento | bordas |
|---|---|---|
| lobby parado | 0,2 a 1,3 | 0,058 a 0,087 |
| lobby com a câmera andando | 53 a 95 | 0,056 a 0,116 |
| ação pura | 19 a 110 | 0,003 a 0,044 |

Nova regra `visao.com_texto()`: borda ≥ 0,055 **independente do movimento**. Achou (10–23 s),
(26–29 s) e (36–38 s), que é onde a lista aparece. Esses trechos agora mostram o quadro inteiro.

**O que ainda não está resolvido, e por quê.** Sobrou um quadro com o nome "MarcioBandit" gigante
e cortado. Medi: naquele segundo a borda é **0,0051**, das mais baixas do clipe. Não é tela de
texto — é **um nome grande sobreposto ao jogo**, que por definição tem poucas bordas. A métrica de
densidade de borda não pega isso.

A causa é outra: ali está ativo o recurso "webcam em tela cheia", que recorta uma faixa 9:16 e
amplia 1,78x. Ele disparou em 23,2–24,8 s porque o detector de rosto achou um rosto grande — mas
naquele instante o movimento é de 63 a 110, que é troca de cena, não webcam calma. Provavelmente
é detecção falsa. Tentei vetar pela regra de texto e **não funcionou**: os trechos não se
sobrepõem (texto acaba em 23,0, o full começa em 23,2). Consertar direito pede outra verificação,
que não foi feita: exigir que o rosto grande esteja perto de onde a webcam costuma ficar, ou pedir
mais tempo de confirmação.

### A legenda: o que sobrou são apelidos

Depois de trocar o texto para o Whisper, a legenda virou português de verdade. As palavras que
ainda saem erradas têm um padrão só: **apelido de jogador**. Saiu na tela "colôno" (cinco vezes,
com acento inventado), "fazou", "engrimar", "Sete ounando", "o NC", "FMW".

E os nomes **estão escritos na tela** nas telas de lobby que o passe visual já detecta.

O Gemini recomendou, por ordem de custo: ler a descrição do vídeo (de graça), depois OCR do lobby
num quadro 1080p pontual, e nunca varredura quadro a quadro. Sobre o OCR: 360p não serve, porque
nome de HUD fica abaixo de 8 px de altura e o reconhecedor precisa de 16 a 20 px; a saída é puxar
**um quadro em 1080p** no segundo já detectado. Ferramenta sugerida: `rapidocr-onnxruntime`, que
roda por ONNX na CPU sem instalar binário externo. E alertou que pôr nome próprio no
`initial_prompt` do Whisper tem risco **alto** de alucinação; melhor corrigir depois por distância
de edição (RapidFuzz, similaridade ≥ 80%).

**Conferi a saída mais barata e ela não serve neste vídeo:** a descrição tem 168 caracteres e só
traz os links do próprio canal (`victorludgero`), nenhum participante. A ideia é boa, mas não se
sustenta aqui.

### A ondinha do YouTube: já usada, e agora melhor

O dono perguntou se dá para usar a curva de "mais reassistidos". **Já era usada** em três lugares:
marcador 🔥 por linha da transcrição, peso na nota final (`blend_score`) e semente das janelas que
o Whisper transcreve.

Faltava uma coisa, e foi feita: **a IA nunca recebia a lista ranqueada dos picos**. Os comentários
recebiam esse tratamento; o heatmap, não. Novo `signals.heat_peaks()` agrupa os pontos acima de
0,6 que estão a menos de 20 s um do outro e manda os maiores no pedido. Neste vídeo, de 100 pontos
de 7,6 s, sobram 3 picos:

```
707-730s (reassistido 1.00)
0-8s     (reassistido 0.77)
357-372s (reassistido 0.75)
```

Sem essa lista, a IA tinha acertado um corte contendo o pico de 1,00 e escolhido outro com
heat 0,15, fora de qualquer pico.

O Gemini sugeriu ainda dar **40% do peso** ao heatmap no `blend_score`, por ser o único sinal feito
de gente de verdade reagindo. **Não apliquei**: mudar o peso mexe em todos os vídeos e precisa ser
medido antes, não trocado por argumento.

### O quadro que faltava: detecção falsa de "webcam em tela cheia" (2026-11-28)

**O que estava acontecendo.** Entre 23,2 e 24,8 s o `_full_ranges` marcou "webcam em tela cheia" e
o render recortou uma faixa 9:16 ampliada 1,78x, cortando o nome "MarcioBandit" ao meio. Olhando o
que o detector de rosto viu nesses segundos:

```
23,00  rostos pequenos (0,035-0,046), um deles a webcam em cx 0,74
23,17  UM rosto grande: cx 0,40, tamanho 0,161        corte de cena
23,50  nenhum rosto                                    corte de cena
24,00  nenhum rosto                                    corte de cena
24,33  UM rosto grande: cx 0,50, tamanho 0,232         corte de cena
24,83  volta ao rosto pequeno em cx 0,10
```

A webcam daquele vídeo fica em cx 0,74. Os rostos "grandes" apareceram em 0,40 e 0,50, com 0,7 s
sem rosto nenhum no meio e **4 cortes de cena em 1,66 s**. Não era a webcam: era a cena trocando.
A memória de 1 s do `_full_ranges`, que existe para não piscar, soldou tudo num trecho só.

**Trava nova (`_full_estavel`)**: o rosto grande precisa aparecer de verdade em pelo menos 60% das
amostras do trecho, sem contar a memória que preenche buraco.

Medido nos dois candidatos deste clipe:

| trecho | rosto grande visto | cortes/s | resultado |
|---|---|---|---|
| 23,2–24,8 s | **44%** | 1,8 | rejeitado |
| 32,3–33,7 s | **89%** | 1,4 | mantido |

**Uma tentativa que falhou, e vale registrar:** comecei exigindo também no máximo 1 corte de cena
por segundo. Isso rejeitou o trecho legítimo junto (1,4 cortes/s). A densidade de cortes **não
separa** os dois casos — em gameplay o detector de cena dispara o tempo todo. Quem separa é a
fração de amostras com rosto. O limite de cortes ficou em 2,5/s, só como teto largo.

**Resultado:** o nome "MarcioBandit" agora aparece inteiro e legível.

**O que sobra, e não é bug:** no mesmo quadro, um texto na borda esquerda ("…itas por você")
continua cortado. Isso é o recorte normal do layout gamer, que usa 868 px de 1920 na faixa do jogo
— 45% da largura. Não é detecção errada, é o preço de encaixar 16:9 em 9:16.

**Pista que não deu em nada:** tentei detectar "letra grande na tela" medindo borda num quadro
reduzido 4x, esperando que letra grande sobrevivesse e HUD fino sumisse. Medido: nome gigante
0,0632, ação pura entre 0,0565 e 0,1049 — **sem separação**. Densidade de borda, fina ou grossa,
não distingue um nome gigante sobre o jogo de gameplay normal. Abandonado.

### Os apelidos da legenda: o diagnóstico mudou (2026-11-28)

Antes de escrever dicionário nenhum, fui ler os nomes. Extraí um quadro do lobby em 1080p
(`ffmpeg -ss 24 -i … -frames:v 1 -vf crop=620:620:560:120`) e li a lista a olho:

**Hayashii (HAYA, host), uJeFFF (IDPP), Bodaotv (PSBR), BruninhoS07 (BS07), StolenBR (INST),
Adoolfz (IDPP), MarcioBandit (CLNR), VanDiesel85** — mais VictorLudgero, o dono do canal.

**Nenhum deles é "colôno".** Isso derruba a hipótese de que as palavras erradas eram apelidos.
"Colono" é palavra portuguesa de verdade, usada como xingamento entre jogadores brasileiros, e
combina com o contexto ("Colono!", "É muito ruim", "Adeus, Colono"). O erro do Whisper foi só o
acento circunflexo inventado: escreveu "colôno" onde é "colono".

O que isso significa: o problema que sobra não é vocabulário de nome próprio, é **qualidade de
transcrição em fala rápida e sobreposta**. Um dicionário de apelidos não consertaria "colôno",
"fazou" nem "engrimar".

**As fontes grátis de nome, medidas:** descrição (168 caracteres, só os links do próprio canal),
comentários guardados e título rendem apenas **Ludgero** e **Victor**. A sugestão do Gemini de
tirar os participantes da descrição não se sustenta neste vídeo.

**Teste do modelo maior, não concluído.** Tentei comparar o Whisper `small` (o padrão, em
`config.WHISPER_MODEL`) com o `medium`, para ver se o acento e as palavras truncadas somem. O
download de ~1,5 GB não terminou: chegou a 575 MB e, a cada nova tentativa, o `huggingface_hub`
começa um arquivo parcial novo em vez de continuar o anterior. Ficaram parciais em
`~/.cache/huggingface/hub/models--Systran--faster-whisper-medium` ocupando cerca de 575 MB.

**Caminhos que restam, nenhum aplicado:**
1. Terminar o download do `medium` e medir (`DARKCLIP_WHISPER_MODEL=medium`). Decide se o problema
   é o tamanho do modelo.
2. OCR do lobby com `rapidocr-onnxruntime` para ter os nomes de verdade. Serve para o título e a
   descrição do corte saírem com o nome certo, mesmo que não conserte "colôno".

---

## 2026-11-29 — Área de aprendizado com os vídeos do dono

### O que faltava

O `darkclip/estudo.py` já media um vídeo de referência (cortes por minuto, duração da cena,
silêncio, palavras por minuto, o que acontece nos 3 primeiros segundos) e escrevia um
`RELATORIO.md`. **Mas aquilo parava ali:** um humano lia. Nada daquilo voltava para o pedido que a
IA recebe na hora de escolher o corte.

### O que foi feito: `darkclip/aprender.py`

Pasta nova `data/referencias/`. O dono joga vídeos lá (ou escreve links em `links.txt`, um por
linha) e roda `python -m darkclip.aprender`. Ele estuda o que ainda não foi estudado, junta todos
os estudos pela **mediana** e grava `padrao.json` e `PADRAO.md`. O novo `ai._ref_block()` põe esse
ritmo dentro do pedido da IA.

Mediana e não média de propósito: um vídeo de 44 cortes por minuto no meio de outros calmos
puxaria a média e estragaria o padrão.

### O padrão medido nos 4 estudos que já existiam

| | mediana | faixa |
|---|---|---|
| cortes por minuto | **33,9** | 13,0 a 44,0 |
| duração média da cena | 1,77 s | 1,52 a 5,05 |
| primeiro corte em | 1,42 s | 1,00 a 10,88 |
| cortes nos 3 primeiros segundos | 2 | 0 a 2 |
| silêncio | 2,1% | 0,7 a 4,5 |
| palavras por minuto | 148 | 83 a 248 |

### O achado que isso revelou

**Os vídeos que o dono escolheu como referência têm 33,9 cortes por minuto. Os cortes que o
DarkClip produz têm cerca de 10.** São três vezes mais lentos que o gosto dele.

E isso contradiz o conselho do Gemini: ele tinha dito que 4 a 8 cortes por minuto é a densidade
saudável, e que 10 cortes em 45 s era "alto demais". Medido no material de referência do próprio
canal, 10 por minuto é **pouco**. A opinião dele estava a uma ordem de grandeza do gosto real
deste canal.

Isso não quer dizer que é só aumentar o número de cortes: os vídeos de referência são Shorts já
editados à mão, com corte de câmera e de cena, enquanto o jump cut do DarkClip só tira pausa de
fala. São coisas diferentes. Mas o alvo de ritmo agora está medido, não chutado, e vai no pedido
da IA.

### Busca por skills

Procurei skills que servissem ao projeto. A única relevante que existe na conta é **`copywriting`**
(já ativa): escrita persuasiva, títulos, CTAs — serve para o título e a descrição do corte. Busca
por "prompt engineering", "comportamento de IA" e "título viral" não devolveu nada.

---

## 29/11/2026 06:50 · gemini-3.8-flash

**Pergunta:** Quero uma análise PARTE POR PARTE do DarkClip. Abaixo está o sistema inteiro, com o tamanho real de cada módulo e o que ele faz. Depois dos módulos, listo o que já foi medido e consertado nos últimos dias, para você NÃO repetir conselho.

Para cada módulo que você julgar relevante, responda em três linhas: (1) qual é o elo mais fraco dele, (2) o que mudar, com número quando couber, (3) quanto isso vale — alto, médio ou baixo — contra o esforço. Não precisa comentar todos: ordene do que mais importa para o que menos importa, e seja franco quando um módulo estiver bom e não precisar de nada.

OS MÓDULOS (linhas de código reais)

pipeline.py (788) — orquestra os jobs: clip, story, legendar, silencios, rerender. Decide se baixa só a legenda+heatmap, só os trechos escolhidos, ou o vídeo inteiro. Mede energia do áudio, chama a transcrição, a seleção, o render.
render.py (671) — ffmpeg. Formatos 9:16/4:5/1:1, jump cut, zoom, legenda ASS, gancho, barra de progresso, modelos visuais, efeitos sonoros.
ai.py (659) — seleção dos trechos em cascata: Claude -> Ollama -> Gemini lendo a transcrição -> momentos do Gemini -> regras automáticas. Monta o prompt com todos os sinais. Refina as fronteiras do corte.
reframe.py (433) — rosto com YuNet a 6 fps, câmera virtual com zona morta, corte de cena por histograma, tela dividida, layout gamer (webcam em cima, jogo embaixo), webcam em tela cheia.
central.py (402) — calendário do canal, números via yt-dlp, aprendizado com as views reais, agendador de posts.
mcp_server.py (321) — servidor MCP para o Claude usar o DarkClip.
comments.py (290) — comentários com timestamp, frases citadas, reações, chat de live -> curva de atenção.
social.py (277) — postagem no Facebook, Instagram, YouTube.
gemini.py (264) — Gemini assistindo o vídeo pela Interactions API.
transcribe.py (248) — VTT -> palavras com tempo; faster-whisper de reserva; mede o atraso da legenda.
signals.py (238) — heatmap do YouTube, energia do áudio em dB, energia na faixa 2-4 kHz (grito), picos do heatmap, transcrição anotada e numerada, nota final ponderada.
templates.py (213) — modelos visuais (cartão, título fixo, @ do canal).
vision.py (204) — Claude "assiste" o vídeo por quadros-chave.
hooks.py (202) — 6 tipos de gancho, final em loop, prévia pelo pico de som, e a regra nova que suprime gancho genérico.
download.py (187) — yt-dlp: modo inteligente, legenda, heatmap, download por trecho.
aprender.py (171) — NOVO: estuda os vídeos de referência do dono e devolve o ritmo medido para o prompt.
estudo.py (153) — mede como um vídeo de referência foi editado.
visao.py (149) — NOVO: passe visual a 360p e 1 fps (movimento, bordas, centro da ação, tela de menu).
doctor.py (128) — diagnóstico da instalação.
jogos.py (110) — modo por jogo: arquivo de aprendizagem por jogo em markdown.
cli.py (110) — linha de comando.
feedback.py (108) — joinha do dono vira exemplo no prompt.

O QUE JÁ FOI MEDIDO E CONSERTADO (não repita)

- Legenda: tirado o \fscx da palavra ativa (as vizinhas pulavam 22 px); chars de 16 para 18; e o texto da tela agora vem do Whisper quando a legenda do YouTube é automática (ela tem tempo por palavra mas o texto é ruim).
- Fronteiras do corte: refine_edges tira enrolação do começo, termina a frase e estende até o fim de um pico de som, com limiar de 5 dB sobre a mediana do próprio corte.
- Jump cut: a proteção de áudio alto passou a usar a mediana do corte, não o percentil do vídeo. O descarte caiu de 40% para 20%.
- Download por trecho entregava áudio truncado (67 s de vídeo, 4 s de áudio, em 4 de 7 trechos). Agora o áudio é reposto do arquivo completo, com o deslocamento medido por correlação de envelope (deu 0,1 s).
- A IA devolve id de trecho da transcrição numerada, não segundo.
- Passe visual 360p/1fps: detecta tela de menu e lista de nomes (borda >= 0,055) e manda mostrar o quadro inteiro em vez de recortar. Custo medido: 15,5 s de CPU para 54 quadros.
- Enquadramento não atravessa mais corte de cena, e a "webcam em tela cheia" exige rosto grande em 60% das amostras (detecção falsa tinha 44%).
- Modo por jogo: arquivo markdown por jogo entra no prompt quando o vídeo é reconhecido.
- Heatmap: agora a lista ranqueada dos picos vai no prompt, não só o marcador por linha.

O NÚMERO QUE MAIS ME INCOMODA

Medi os 4 vídeos que o dono escolheu como referência: mediana de 33,9 cortes por minuto, cena média de 1,77 s, primeiro corte em 1,42 s. Os cortes que o DarkClip produz têm cerca de 10 cortes por minuto. Você tinha me dito que 4 a 8 por minuto é o saudável e que 10 em 45 s era demais — o gosto medido do canal é o triplo disso.

Ressalva minha: os de referência são Shorts editados à mão, com corte de câmera e de cena; o jump cut do DarkClip só tira pausa de fala. São coisas diferentes.

Perguntas finais, além da análise por módulo:
1) Como fechar essa distância de ritmo sem ficar picotado? O DarkClip precisa de um tipo de corte que ele não tem hoje?
2) Olhando a lista de módulos, qual é o maior buraco do sistema — algo que NÃO existe e deveria existir?
3) Qual módulo está grande demais para o que faz e provavelmente esconde problema?


**Gemini:**

### Análise dos Módulos (ordenados por impacto no problema real)

#### 1. `render.py` (671 linhas)
- **Elo mais fraco:** Confunde ritmo com silêncio; só corta se houver pausa na fala, deixando trechos longos de fala contínua visualmente parados.
- **O que mudar:** Criar *corte de câmera sintético* (punch-in de 15% a 20% no foco da ação ou alternância de layout) mantendo o áudio 100% contínuo a cada 1,8 s a 2,5 s em falas longas.
- **Quanto vale:** **Alto** contra esforço Médio.

#### 2. `reframe.py` (433 linhas)
- **Elo mais fraco:** A decisão de layout (gamer, split, tela cheia) é estática demais durante o corte; ela não reage dinamicamente aos picos de fala.
- **O que mudar:** Alternar o layout no meio do corte: forçar webcam em tela cheia por 1,5 s a 2,0 s exatamente nos picos de 2–4 kHz (grito/reação), voltando para o layout gamer logo em seguida.
- **Quanto vale:** **Alto** contra esforço Médio.

#### 3. `hooks.py` (202 linhas)
- **Elo mais fraco:** O primeiro estímulo visual demora para mudar; na referência humana, o primeiro corte ocorre em 00:01.42, enquanto o gancho atual segura o plano inicial por muito tempo.
- **O que mudar:** Fixar uma regra rígida: o primeiro corte visual da timeline DEVE acontecer entre 00:01.20 e 00:01.50 (ex: teaser visual de 1,3 s -> corte seco para o início da fala).
- **Quanto vale:** **Alto** contra esforço Baixo.

#### 4. `pipeline.py` (788 linhas)
- **Elo mais fraco:** Concentra orquestração, fallback de download, correlação de envelope e regras de decisão; acumula efeitos colaterais difíceis de rastrear.
- **O que mudar:** Isolar a medição de áudio e correlação em um utilitário separado e delegar os fluxos de render para comandos isolados, baixando o módulo para menos de 500 linhas.
- **Quanto vale:** **Médio** contra esforço Médio.

#### 5. `visao.py` (149 linhas)
- **Elo mais fraco:** Amostragem fixa de 1 fps a 360p perde cutscenes rápidas, mortes e transições de tela que acontecem em frações de segundo.
- **O que mudar:** Subir a amostragem dinamicamente para 3 fps exclusivamente nas janelas onde o `signals.py` acusar pico de áudio ou pico de heatmap.
- **Quanto vale:** **Médio** contra esforço Baixo.

#### 6. `ai.py` (659 linhas)
- **Elo mais fraco:** Cascata excessiva (Claude -> Ollama -> Gemini -> regras) gera latência e critérios conflitantes sobre o que é um corte bom.
- **O que mudar:** Fixar um modelo primário e no máximo um fallback de contingência com timeout de 12 s; enxugar prompts que tentam microrregular ritmo (deixar o ritmo para a matemática do código).
- **Quanto vale:** **Médio** contra esforço Médio.

---

### Módulos que estão bons (não mexa agora)
- **`transcribe.py`**, **`download.py`**, **`doctor.py`**, **`jogos.py`** e **`signals.py`**: Cumprem funções pontuais, tiveram os gargalos resolvidos recentemente e não são os causadores da falta de dinamismo.

---

### Respostas às Perguntas Finais

#### 1) Como fechar a distância de ritmo (33,9 cortes/min vs ~10) sem ficar picotado?
* **O que VI nos dados informados:** A referência tem cena média de 1,77 s e mediana de 33,9 cortes por minuto.
* **Minha OPINIÃO técnica:** Tentar chegar a 33 cortes/min cortando áudio (jump cut tradicional) tornará o vídeo inaudível e gago. O que os canais de gameplay fazem não é corte de áudio: é **corte visual contínuo (L-cut / J-cut visual)**. O áudio do criador corre fluido por 10 segundos, mas o vídeo sofre 5 mudanças:
  1. *00:00.00 a 00:01.40:* Webcam grande (rosto reagindo).
  2. *00:01.40 a 00:03.10:* Corte seco para gameplay 9:16 (ação acontecendo).
  3. *00:03.10 a 00:04.80:* Punch-in digital de 20% na mira/jogo.
  4. *00:04.80 a 00:06.50:* Layout gamer (webcam em cima, jogo embaixo).
* **O que o DarkClip precisa:** De um **Jump Cut Visual Independente do Áudio**. O áudio dita a história; o vídeo troca de plano a cada 1,5 s a 2,2 s usando os dados de transcrição (início de palavras-chave) para sincronizar o corte de câmera.

#### 2) Qual é o maior buraco do sistema (o que NÃO existe e deveria existir)?
* **Falta um módulo de Direção Visual de Ritmo (`pacing.py` ou `director.py`).**
* Hoje o DarkClip decide *onde começa e termina o clipe* e depois manda renderizar. Não existe uma camada intermediária que receba um trecho de 45 segundos e planeje: *"Neste trecho vou inserir 22 eventos visuais: 8 trocas de enquadramento, 6 punch-ins, 4 cortes secos de layout e 4 zooms lentos"*. O sistema pula da *seleção bruta* direto para o *ffmpeg*, sem planejar a cadência quadro a quadro.

#### 3) Qual módulo está grande demais e esconde problemas?
* **`pipeline.py` (788 linhas).**
* É o maior arquivo do repositório. Em sistemas locais com ffmpeg e IA, quando o orquestrador passa de 500 linhas, ele invariavelmente está assumindo tratamento de exceção de download, remux de áudio que falhou, cálculo de tempo e controle de estado. Se o pipeline quebrar silenciosamente em um dos modos (story, clip, legendar), o diagnóstico vira tentativa e erro. Ele precisa apenas orquestrar chamadas de módulos especializados.

### Leitura de quem conduziu (2026-11-29)

A resposta acima é a melhor que o Gemini deu até agora, porque bate com uma ressalva que eu já
tinha feito sozinho e a transforma em diagnóstico de arquitetura.

**O ponto central:** os 33,9 cortes por minuto dos vídeos de referência **não são corte de áudio**.
São corte **visual** — o áudio do streamer corre contínuo enquanto a imagem troca de plano a cada
1,5 a 2,2 s: webcam grande, corte seco para o jogo, punch-in de 20% na ação, layout gamer, e de
volta. O DarkClip só sabe cortar quando a fala para. Por isso ele nunca vai chegar perto desse
ritmo pelo caminho atual, e tentar chegar aumentando o jump cut deixaria o áudio picado.

**O buraco que ele apontou, e que eu concordo que existe:** falta uma camada entre a escolha do
trecho e o ffmpeg. Hoje o sistema decide onde o corte começa e termina e manda renderizar. Não
existe nada que receba 45 segundos e planeje "aqui vão 22 eventos visuais: 8 trocas de
enquadramento, 6 punch-ins, 4 cortes de layout". Ele chamou isso de `director.py` ou `pacing.py`.

As peças para construir isso **já existem todas**: `visao.py` dá movimento e centro da ação por
segundo, `signals.py` dá pico de áudio e grito na faixa de 2–4 kHz, `reframe.py` já sabe fazer
quatro layouts, e `render.py` já aplica zoom e troca de layout por trecho. O que falta é quem
decide a cadência.

**O que eu NÃO faria agora**, apesar de ele sugerir: quebrar o `pipeline.py` em módulos menores.
Ele tem razão que 788 linhas é muito para um orquestrador, mas refatorar isso agora move código
que está funcionando e medido, sem mudar nada no vídeo que sai. Fica para quando não houver
melhoria de resultado na fila.

**Também não aplicaria às cegas** o "fixar um modelo primário com timeout de 12 s" no `ai.py`: a
cascata existe para o sistema funcionar sem chave nenhuma, que é regra do projeto. Trocar isso
tiraria o modo offline.

### `direcao.py`: a camada de direção visual (2026-11-29)

Construída a partir do diagnóstico acima. Fica entre escolher o trecho e chamar o ffmpeg, e
planeja **o que a imagem mostra em cada pedaço**, sem tocar no áudio.

Três planos, todos já suportados pelo render: `gamer` (webcam em cima, jogo embaixo), `jogo`
(quadro inteiro com fundo desfocado) e `rosto` (webcam em tela cheia).

Regras que ele respeita:
- **nunca** troca de plano em cima de tela de menu ou lista de nomes — ali vai o quadro inteiro;
- prefere trocar num limite real (fim de frase, corte de cena, começo de pico de som) a até 0,6 s
  do alvo, em vez de num segundo redondo;
- plano mínimo de 1,2 s, para não virar pisca-pisca;
- o alvo de duração sai do **padrão medido nos vídeos do dono** (1,77 s), não de palpite.

**A trava mais importante.** O plano `rosto` só é oferecido dentro das janelas em que o `reframe`
já confirmou que a webcam ocupa a tela. Fora delas, "webcam em tela cheia" recorta uma faixa 9:16
do jogo — foi exatamente o que cortou o nome "MarcioBandit" ao meio. Na primeira versão eu usei um
booleano `tem_rosto` e o planejador encheu o corte de 6 planos de rosto, todos inseguros; trocado
por uma lista de janelas, caiu para 1, que é o único lugar onde cabe.

**Medido no mesmo clipe:**

| | antes | com a direção |
|---|---|---|
| planos visuais | 1 (layout fixo) | **11** |
| trocas por minuto | ~0 | **14,5** |
| jump cuts de áudio | 5 | 5 |

Os 14,5 ainda estão longe dos 33,9 da referência. O que falta é o **punch-in** (aproximação de
15-20% dentro do mesmo plano), que o Gemini citou e que o render só aplica hoje nos layouts
`track` e `blur` — no `gamer` não existe. Esse é o próximo passo para fechar a distância, e não
depende da webcam.

Desligável com `DARKCLIP_DIRECAO=0`.

### Punch-in no layout gamer (2026-11-29)

O que faltava para fechar o ritmo. O `render.py` já tinha zoom, mas só nos layouts `track` e
`blur`, e aplicado ao **quadro inteiro** — no `gamer` isso cortaria a faixa da webcam, que é o que
situa o espectador.

**Feito:** a aproximação de 12% entra só na faixa do **jogo**, antes do `vstack`. A webcam de cima
fica parada. A escala muda por quadro (`eval=frame`) e um `crop` devolve o tamanho da faixa.

**Quando acontece:** plano sim, plano não, pulando o plano de rosto e os planos curtos demais. É a
técnica do openshorts citada em `docs/Plataformas de clipes com IA.md` (escala alternada a cada
corte para o pulo parecer troca de câmera).

Primeira tentativa minha foi diferente e ficou ruim: uma janela de 1,4 s **dentro** de cada plano,
com folga nas pontas. Como o alvo de plano é 1,77 s, quase nenhum plano tinha espaço e saíram só
2 aproximações em 40 s. Trocado por plano alternado inteiro.

**Prova de que o filtro faz o que diz** (mesmo instante do mesmo vídeo, com e sem):

| comparação | diferença média |
|---|---|
| sem punch × com punch | 31,55 níveis de cinza |
| recorte central de 12% do sem punch × com punch | **1,25** |

Ou seja: o quadro ampliado é exatamente o centro do quadro normal, e o 1,25 é ruído de
reamostragem.

**Ritmo do clipe, medido a cada passo:**

| | eventos visuais por minuto |
|---|---|
| antes de tudo (layout fixo) | ~0 |
| com a direção de planos | 14,5 |
| **com planos + punch-in** | **21,0** |

Alvo medido nos vídeos de referência do dono: 33,9. Ainda falta, mas são 11 planos e 5
aproximações num corte que antes não tinha evento visual nenhum.

---

## 2026-11-29 — Aprender o ESTILO visual, não só o ritmo

O dono perguntou como ensinar o sistema a aprender a parte visual (legenda, texto na tela,
gancho), e se havia skill ou repositório pronto.

### A busca

Não existe repositório que extraia estilo de edição. Os que existem
([Subtitle-Timer](https://github.com/Mhmad627/Subtitle-Timer),
[Video-Subtitles-Detector](https://github.com/Aalaa4444/Video-Subtitles-Detector),
[pyDetectSub](https://github.com/IvRogoz/pyDetectSub),
[VideoSubtitleRemover](https://github.com/SysAdminDoc/VideoSubtitleRemover)) só acham **onde** a
legenda está, e todos pelo mesmo caminho: **densidade de borda por linha da imagem**. Foi esse
caminho que usei, sem dependência nova.

### `estilo.py`

Mede, a 2 quadros por segundo, nos primeiros 90 s: a faixa da legenda (somando a borda horizontal
por linha ao longo do tempo — texto com contorno gera muita transição clara/escura na mesma
linha), a cor dominante dos pixels claros dessa faixa, de quanto em quanto tempo a faixa muda, e
se há borda concentrada no terço de cima nos primeiros segundos (banner de gancho).

### Dois erros meus, medidos e corrigidos

1. **Eu preenchia todo vídeo para 9:16 com tarja preta.** Num vídeo horizontal as tarjas empurram
   o conteúdo para o meio, e a legenda "aparecia" a 38% da altura só por causa disso. Agora mede
   no formato do próprio vídeo.
2. **A conta da troca de legenda estava invertida**, dando "troca a cada 29,8 s". Corrigida para
   segundos entre trocas.

### O resultado, e o filtro que ele obrigou

| vídeo | formato | legenda |
|---|---|---|
| A saga da BMW (#shorts) | 360x640 | centro em **71%** da altura |
| ACF FEZ NA REMAP (#fypviral) | 360x640 | centro em **72%** |
| MATINHO… GTA V | 1280x720 | 48% |
| Os MELHORES… HAYLIGHTS | 1280x720 | 63% |

Os dois de 1280x720 são **gameplay bruto, não Short editado**: ali a "faixa de legenda" é o HUD do
jogo. O `aprender.py` agora só usa os **verticais** para o estilo.

### A validação que caiu no colo

Os dois Shorts de referência põem a legenda no centro de **71,3%** da altura. O DarkClip usa
`MarginV = 29%` a partir da base, que é exatamente **71% a partir do topo**. O ajuste que já
estava no código bate com o gosto medido do canal — agora com prova, não por acaso.

### Limitação declarada

A amostragem é de 2 quadros por segundo, então **troca de legenda mais rápida que ~1 s não é
medível** por aqui. Legenda palavra a palavra muda a cada ~0,3 s. O texto do `descrever()` diz
isso em vez de inventar um número.

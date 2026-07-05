# Revisão: Capítulo 2 — Arquitetura Transformer

## Erros técnicos

**1. self_attention sem causal mask (2.3, código Python)**

A função `self_attention` implementa atenção bidirecional (encoder-style), sem máscara causal. Para um capítulo voltado a decoder-only models (GPT/LLaMA — o que roda on-premise conforme o livro propõe), isso é um erro relevante. A própria seção 2.8 diz que a máscara causal é "crucial". Sem a máscara, a posição 0 pode atender às posições 1, 2, 3 (futuro), o que quebra a propriedade autorregressiva. O código deveria incluir `masked_fill` com `-inf` antes do softmax ou, no mínimo, uma nota explícita: "esta é a versão encoder (bidirecional); para decoder, adicione causal mask."

```python
# O que falta (antes do softmax):
causal_mask = torch.triu(torch.ones(seq_len, seq_len), diagonal=1).bool()
scores = scores.masked_fill(causal_mask, float('-inf'))
```

**2. Fórmula FFN (2.6) não corresponde ao SwiGLU do LLaMA (2.6)**

O texto afirma que "Modelos recentes como LLaMA usam SwiGLU" mas a fórmula mostrada é `FFN(x) = ReLU(x * W1 + b1) * W2 + b2` — que é o FFN clássico do Transformer original. SwiGLU é estruturalmente diferente: usa três projeções lineares com gating element-wise.

```
SwiGLU(x) = (SiLU(x @ W_gate) * (x @ W_up)) @ W_down
           onde SiLU(z) = z * sigmoid(z)
```

Não é só trocar ReLU por SiLU — o mecanismo de gating com multiplicação element-wise é fundamentalmente diferente. Se o leitor implementar a fórmula mostrada achando que é SwiGLU, estará errado. Solução: mostrar a fórmula correta do SwiGLU ou mover a menção ao SwiGLU para um parágrafo separado com a fórmula correta, mantendo a fórmula ReLU como "Transformer original" para contraste.

**3. Ausência do KV Cache (capítulo inteiro)**

O KV Cache é o mecanismo que torna a inferência de decoder-only models eficiente na prática. Sem ele, a cada novo token gerado o modelo reprocessaria toda a sequência do zero (complexidade O(n²) em vez de O(n)). Para um livro sobre "rodar LLMs on-premise", entender KV Cache é essencial — ele afeta diretamente o dimensionamento de memória (VRAM), throughput e latência. O capítulo não menciona KV Cache em nenhum momento. Isso é uma lacuna significativa: o leitor sai do capítulo 2 sem entender por que a geração é sequencial apesar do paralelismo do Transformer, nem por que o consumo de memória cresce com o comprimento da sequência. Recomendo uma subseção 2.8.1 ou um destaque dentro de 2.8.

**4. Prefill vs Decode (2.8)**

O fluxo em 2.8 trata toda a passagem pelo Transformer como um processo uniforme. Na prática, há duas fases distintas com comportamentos de GPU radicalmente diferentes:

- **Prefill**: o prompt inteiro é processado em paralelo (compute-bound, satura a GPU)
- **Decode**: um token por vez, com KV Cache (memory-bound, GPU subutilizada)

Ferramentas como vLLM otimizam essas fases separadamente. Para alguém que vai rodar LLMs on-premise, entender essa diferença é importante para dimensionar corretamente. A seção 2.8 menciona "paralelo" no treinamento/prefill, mas não explicita a diferença entre as duas fases. A frase "o Transformer processa todas as palavras simultaneamente" (em 2.5) é verdade para o prefill mas não para o decode — e isso precisa ser qualificado.

---

## Imprecisões

**5. MultiHeadAttention: projeção Linear(d_model, d_model) (2.4)**

A classe `MultiHeadAttention` projeta Q, K, V com `Linear(d_model, d_model)`. Na prática, a projeção é frequentemente `Linear(d_model, d_k * num_heads)` — projeta diretamente para o espaço concatenado das cabeças, e depois faz reshape. O código mostrado está correto (matematicamente equivalente: projeta para d_model e depois divide), mas é menos idiomático e não reflete como implementações reais (PyTorch `nn.MultiheadAttention`, HuggingFace) fazem. Não é um erro, mas se o leitor for ler código-fonte de modelos reais, encontrará a versão com projeção direta. Sugestão: nota de rodapé.

**6. "Toda a indústria migrou em menos de dois anos" (2.1)**

A migração foi rápida, mas não completa em 2 anos. BERT (2018) e GPT-2 (2019) popularizaram Transformers, mas RNNs/LSTMs ainda eram usadas em produção até ~2020, especialmente em dispositivos embarcados. A frase não é falsa, mas é hiperbólica. "Em menos de três anos, a maior parte da indústria de NLP migrou" seria mais preciso.

**7. T5 como "Ambas" tarefas (2.9)**

A tabela diz que T5 cobre "Ambas" (compreensão e geração). T5 foi treinado como encoder-decoder com o paradigma text-to-text, e tecnicamente consegue fazer ambas. Mas em 2024-2026, modelos decoder-only (GPT, LLaMA) cobrem a grande maioria das tarefas práticas, e T5 é raramente usado em produção nova. O texto poderia mencionar que T5 é relevante historicamente e para tarefas específicas de seq2seq como tradução, mas para a maioria das aplicações modernas (especialmente on-premise), modelos decoder-only são predominantes.

---

## Melhorias estruturais

**8. Analogia Q/K/V (2.3)**

A analogia da "sala de aula" é boa, mas poderia ser mais precisa. Cada palavra não "faz três perguntas" literalmente — o mesmo embedding é projetado por três matrizes de pesos diferentes (W_q, W_k, W_v). A analogia sugere que a palavra ativamente "pergunta", quando na verdade as projeções são transformações lineares fixas (aprendidas). Ajuste fino: "O embedding de cada palavra é projetado em três vetores diferentes usando matrizes de pesos aprendidas: Query, Key e Value."

**9. Diagrama de fluxo (2.8) — faltam hiperparâmetros**

O fluxo está visualmente excelente, mas poderia incluir os hiperparâmetros-chave para dar concretude:
- `d_model`: 4096 (LLaMA 7B), 8192 (LLaMA 70B)
- `num_layers`: 32 (LLaMA 7B), 80 (LLaMA 70B)
- `num_heads`: 32 (LLaMA 7B), 64 (LLaMA 70B)
- `vocab_size`: 32000 (LLaMA), 151936 (Qwen)

Isso conecta a teoria abstrata com números que o leitor verá em `config.json` dos modelos reais.

**10. GPT vs BERT vs T5 — poderia incluir uma nota sobre "era pós-decoder-only" (2.9)**

Desde ~2023, a maioria dos modelos SOTA são decoder-only (GPT-4, Claude, Gemini, LLaMA, Mistral, DeepSeek, Qwen). BERT e T5 são importantes historicamente e para compreensão do design space, mas um parágrafo contextualizando essa convergência para decoder-only ajudaria o leitor a entender por que o livro foca nessa arquitetura.

---

## Acentos e formatação

Múltiplas palavras sem acento ao longo do capítulo. Afeta principalmente:
- `época`, `inglês`, `alemão`, `francês`, `posição`, `sintáticas`, `semânticas`, `sinônimos`, `antônimos`, `instituição`, `correferência`, `três`, `família`, `prática`, `versatilidade`, `sutil`

Recomendo passar um spell-checker de português no capítulo inteiro.

---

## Resumo — o que corrigir

| # | Gravidade | Local | Problema |
|---|-----------|-------|----------|
| 3 | **Alta** | Capítulo inteiro | Ausência de KV Cache — essencial para entender inferência |
| 2 | **Alta** | 2.6 | Fórmula FFN incompatível com SwiGLU mencionado |
| 1 | **Alta** | 2.3 | self_attention sem causal mask |
| 4 | Média | 2.8 | Prefill vs Decode não explicitado |
| 8 | Média | 2.3 | Analogia Q/K/V pode induzir interpretação errada |
| 5 | Baixa | 2.4 | MultiHead não reflete implementações reais |
| — | Cosmético | Vários | Acentos ausentes |

### Pontos fortes

- Fluxo 2.8 está muito bem diagramado
- Timeline histórica do capítulo 1 estabelece bom contexto
- RoPE e RMSNorm bem introduzidos como evoluções modernas
- Código Python concreto e executável (quando corrigida a causal mask)
- A menção a SwiGLU como evolução do FFN é correta (só a fórmula precisa ser corrigida)

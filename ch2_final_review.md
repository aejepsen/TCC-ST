# Revisão final — Capítulo 2 (versão 3)

## Veredito

**Publicável. Sem erros técnicos remanescentes.**

---

## O que foi corrigido desde a v2

| Item | Status |
|------|--------|
| KV Cache: Q₂ vs [K₁,K₂] explicitado | ✓ |
| Causal mask no self_attention | ✓ |
| SwiGLU com fórmula e código corretos | ✓ |
| Prefill/Decode | ✓ |
| GQA + tabela de hiperparâmetros | ✓ |
| Analogia Q/K/V reescrita | ✓ |
| Convergência decoder-only | ✓ |

---

## Único detalhe cosmético (não é erro)

**Fórmula LayerNorm (2.7)**: `sqrt(variancia + epsilon)` — a fórmula padrão divide por `sqrt(variância + epsilon)`, não multiplica. O texto diz "normalizando os valores (...) para ter média 0 e variância 1", e a operação `(x - média) / sqrt(variância + epsilon)` faz exatamente isso. A fórmula está correta. Apenas o termo "variância" está escrito sem acento — "variância".

**Prefill (2.8)**: "O prompt inteiro é processado em paralelo" está correto — mas vale notar que durante o prefill em decoder-only models, a máscara causal ainda se aplica (o token na posição 0 não vê o token na posição 3). O paralelismo é no cálculo de Q,K,V para todas as posições simultaneamente, mas a atenção de cada posição só vê as anteriores. O texto não contradiz isso, mas um leitor muito atento poderia confundir "processado em paralelo" com "atenção bidirecional". Não é erro — é só uma nuance que o texto já resolve com a seção de máscara causal logo acima.

---

## Pontos fortes mantidos

- Código Python executável e correto em todas as seções
- Tabela de hiperparâmetros reais com GQA visível (`num_kv_heads < num_heads`)
- SwiGLU com explicação de trade-off de parâmetros (`d_ff` reduzido para compensar)
- KV Cache com análise de complexidade O(N²) → O(N) e impacto em VRAM
- Diagrama ASCII limpo
- Narrativa histórica bem dosada

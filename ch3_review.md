# Revisão: Capítulo 3 — Setup do Ambiente

## Erros técnicos

**1. VRAM rule of thumb está errada (3.1)**

O texto diz: "um modelo com N bilhões de parâmetros em FP16 precisa de aproximadamente N × 2 GB de VRAM". Está correto: FP16 = 2 bytes por parâmetro → N × 2 bytes → N × 2 GB para N bilhões. Mas a regra para Q4 também está imprecisa: "N × 0.5 GB". Q4 = 4 bits = 0.5 bytes por parâmetro. Modelo de 8B em Q4: 8 × 0.5 = 4 GB para pesos. Porém, na prática, Q4_K_M (formato comum no Ollama) usa ~4.5 GB para 7B-8B porque há overhead de metadados e escalas de quantização. Os valores da tabela estão OK (LLaMA 8B Q4 = ~4.5 GB), mas a fórmula "N × 0.5 GB" subestima ligeiramente. Melhor: "N × 0.5 GB para os pesos, mais ~10-15% de overhead para metadados de quantização."

**2. KV Cache não incluído na estimativa de VRAM (3.1)**

Os exemplos de VRAM consideram apenas os pesos do modelo. Em produção, você precisa de VRAM adicional para:
- KV Cache (cresce com contexto × camadas × dimensão)
- Ativações (dependem do batch size)
- Overhead do runtime (CUDA context, PyTorch allocator)

Para um LLaMA 8B com contexto 8K e batch size 1: ~1 GB extra para KV Cache. Com context_length 128K (Llama 3.1), o KV Cache pode consumir 10-15 GB sozinho. A seção 2.8 explicou isso em detalhe — mas a 3.1 não faz referência. Adicionar uma nota: "Os valores acima referem-se apenas ao carregamento dos pesos. Em inferência com contexto longo, o KV Cache adiciona consumo significativo de VRAM (ver Seção 2.8)."

**3. Multi-GPU no vLLM descrito como "Tensor Parallel" apenas (3.5)**

A tabela diz "Multi-GPU: Tensor Parallel" para vLLM. vLLM também suporta Pipeline Parallel (para modelos que não cabem em uma GPU mesmo com TP) desde a versão 0.4+. Não é erro — Tensor Parallel é o caso mais comum — mas está incompleto para modelos muito grandes. Para 70B em 2×A100 40GB, é TP=2; para 405B, precisaria de PP também.

**4. PagedAttention vs Continuous Batching — separação confusa (3.5)**

A tabela lista "Continuous batching: Não" para Ollama e "Sim" para vLLM. Ollama implementa uma forma básica de continuous batching desde ~2024 com o llama.cpp backend. Não é tão sofisticado quanto o PagedAttention do vLLM, mas "Não" é muito categórico. Melhor: "Básico (fila FIFO)" para Ollama.

**5. Formato de modelo no Ollama (3.5)**

A tabela diz "Formato de modelo: GGUF" para Ollama. Ollama usa llama.cpp como backend, e llama.cpp suporta GGUF. Mas o Ollama abstrai isso — o usuário faz `ollama pull` e recebe o modelo no formato interno do Ollama (que é derivado de GGUF). A coluna está correta para o que importa (o engenheiro que faz fine-tuning precisa exportar para GGUF), mas pode confundir: "GGUF (via llama.cpp)" seria mais preciso.

**6. Ollama `--verbose` não é flag de `ollama run` (3.4)**

O texto diz: `ollama run llama3.2 --verbose`. A flag `--verbose` existe em `ollama run`, mas a sintaxe correta é `ollama run llama3.2` e depois `/set verbose` dentro da sessão interativa, ou via API. `ollama run` aceita flags como `--keepalive`, mas `--verbose` como flag CLI pode não funcionar em todas as versões. Para garantir: usar `/set verbose` no modo interativo.

---

## Imprecisões

**7. Tabela "Modelos recomendados para começar" — VRAM (3.4)**

A coluna VRAM lista ~5 GB para modelos 7B-8B. Na prática, modelos 7B Q4_K_M ocupam 4.4-5.5 GB no Ollama. A tabela simplifica para "~5 GB" — é uma aproximação razoável. Mas `deepseek-coder-v2:16b` listado com ~10 GB: DeepSeek Coder V2 usa MoE (Mixture of Experts) com 16B total mas apenas 2.4B ativos por token. Na prática, consome ~10-12 GB de VRAM (16B × 0.5 + overhead do MoE routing). Está OK mas o leitor pode estranhar ao ver 16B e associar com 8 GB pela fórmula.

**8. "vLLM não exige chave" (3.5)**

O código diz `api_key="nao-necessario"`. Isso funciona, mas o texto poderia mencionar que em produção você DEVE configurar uma API key via `--api-key` para segurança. O padrão sem chave é inseguro para deploys expostos.

**9. Colab — RAM limitada a ~12 GB (3.7)**

Google Colab gratuito oferece ~12 GB de RAM do sistema, mas a GPU T4 tem 16 GB de VRAM. A tabela está correta sobre RAM (importante para carregar modelos grandes do disco). Mas a seção diz "GPU T4 (16 GB de VRAM) — suficiente para rodar modelos de até 7B". Com Q4, uma T4 roda até 13B. 7B é conservador; poderia mencionar 7B FP16 (~14 GB, cabe na T4) e 13B Q4 (~8 GB, também cabe).

**10. Colab — comando ollama serve (3.7)**

O código do Colab inicia Ollama com `subprocess.Popen(["ollama", "serve"])` e faz `time.sleep(5)`. Isso é frágil — 5 segundos podem não ser suficientes em algumas execuções. Melhor: polling loop até a API responder.

```python
import time, requests
for _ in range(30):
    try:
        requests.get("http://localhost:11434/api/tags")
        break
    except:
        time.sleep(1)
```

**11. Comando `ollama pull` vs `ollama run` (3.4)**

A seção diz que `ollama run llama3.2` faz download automático. Está correto, mas não menciona que o `ollama run` faz download + executa em sequência, enquanto `ollama pull` só faz download (útil para pré-carregar modelos em scripts de setup).

**12. CUDA 12.5 — hardcoded (3.2)**

O capítulo fixa CUDA 12.5 em todos os comandos. Em junho/2026, CUDA já pode estar em 13.x. Instruções com versão fixa envelhecem rápido. Recomendo: adicionar nota "Verifique a versão mais recente do CUDA compatível com seu driver em https://developer.nvidia.com/cuda-toolkit".

---

## Pontos fortes

- **Checklist de validação executável (3.8)**: shell script + Python — excelente para o leitor validar o ambiente
- **Tabela de hardware por cenário (3.1)**: cobre de hobby até produção, com e sem GPU
- **Ollama vs vLLM lado a lado (3.5)**: ajuda o leitor a decidir quando usar cada um
- **Colab como alternativa (3.7)**: inclusivo para quem não tem GPU
- **Troubleshooting com soluções (3.9)**: cobre os erros mais comuns com comandos de solução
- **Exemplo de código concreto para vLLM + OpenAI client**: mostra exatamente a compatibilidade
- **Acentos corrigidos na maioria do texto** (bem melhor que capítulos anteriores)

---

## Resumo — o que corrigir

| # | Gravidade | Local | Problema |
|---|-----------|-------|----------|
| 2 | **Alta** | 3.1 | KV Cache não considerado na estimativa de VRAM |
| 6 | Média | 3.4 | `--verbose` como flag de `ollama run` pode não funcionar |
| 1 | Baixa | 3.1 | Fórmula Q4 sem overhead de quantização |
| 10 | Baixa | 3.7 | `time.sleep(5)` frágil no Colab |
| 4 | Baixa | 3.5 | Continuous batching no Ollama é "Básico", não "Não" |
| 12 | Baixa | 3.2 | CUDA 12.5 fixo — adicionar nota sobre verificar versão mais recente |
| 8 | Cosmético | 3.5 | Mencionar `--api-key` para segurança em produção |

### Veredito

O capítulo está **muito bom** — é o tipo de conteúdo que realmente ajuda alguém a subir um ambiente LLM on-premise. A checklist de validação é o destaque: prática, executável, cobre todos os componentes. O erro mais importante é o #2 (KV Cache ausente da estimativa de VRAM), que pode levar o leitor a subdimensionar hardware para produção — especialmente com contextos longos. Os demais são ajustes pontuais.

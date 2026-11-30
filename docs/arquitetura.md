# Arquitetura

A garantia de "nunca inventar regra" fica no código: o LLM só propõe a resposta, e um verificador determinístico decide se ela sai ou vira abstenção.

## Pipeline

1. **Entrada:** pergunta + data de referência.
2. **Registro de vigência:** lido do cabeçalho de cada arquivo de `data/docs/`. Filtra as versões vigentes na data. Versões substituídas ficam guardadas só para o aviso de mudança.
3. **Busca:** unidade = item numerado (`regulamento-v2.md · 7.2`). BM25 em memória sobre os itens vigentes; retorna top-k. Embeddings são opcionais (a base tem ~10 itens; não precisamos de banco vetorial).
4. **Geração:** o LLM recebe as instruções de sistema separadas dos trechos e da pergunta (delimitados como dados) e devolve só JSON, no tom da Lina.
5. **Verificador:** recusa e transforma em `abster_e_encaminhar` se: JSON inválido; `responder` sem citação; citação fora dos trechos recuperados; citação não vigente na data.
6. **Aviso de mudança:** se o item citado tem versão anterior com texto diferente, a resposta inclui o antes e o depois.
7. **Log e fila:** cada resposta é registrada; toda abstenção abre um item na fila do painel do humano.

## Contrato da resposta do LLM

```json
{
  "acao": "responder | abster_e_encaminhar | manter_fontes",
  "resposta": "texto em português simples, na voz da Lina",
  "citacoes": [{"doc": "regulamento-v2.md", "versao": "2.0", "item": "7.2"}]
}
```

## Mensagem enviada ao LLM (M6)

O prompt de sistema fica em `backend/prompts/sistema.md` (versionado; não é montado em código). A mensagem do usuário, gerada por `montar_mensagem` em `backend/app/geracao.py`, separa instrução de dado com tags; pergunta, texto e atributos passam por `html.escape(quote=True)`, então nenhum dado consegue fechar uma tag:

```
<data_referencia>2026-10-28</data_referencia>
<trechos>
<trecho doc="regulamento-v2.md" versao="2.0" item="7.2" titulo="Resgate" vigencia="01/10/2026 a 31/12/2026">texto</trecho>
</trechos>
<pergunta>texto</pergunta>
```

Vigência sem fim vira `a partir de DD/MM/AAAA`. Sem resultados: `<trechos></trechos>`. `interpretar` converte a saída em `RespostaLLM(acao, resposta, citacoes, bruto, erro)` sem levantar exceção (JSON inválido, campo faltando, ação inválida ou citação malformada preenchem `erro`); exceção do provedor vira `erro = "falha no provedor: <tipo>"`, sem detalhes. Validar as citações é papel do verificador (M7).

`LLM_THINKING` (`low` padrão, `medium`, `high`) controla o nível de raciocínio do Gemini (`ThinkingConfig(thinking_level=...)`); o Groq ignora.

Resiliência do provedor (variáveis em `.env.example`):

| Variável | Padrão | Efeito |
| --- | --- | --- |
| `LLM_TIMEOUT_S` | 20 | Tempo máximo de cada chamada; estouro conta como erro transitório (repete). |
| `LLM_FALLBACK_PROVIDER` | vazio | `gemini` ou `groq`: provedor do modelo reserva. Vazio = sem reserva. |
| `LLM_FALLBACK_MODEL` | vazio | Modelo reserva; precisa vir junto com `LLM_FALLBACK_PROVIDER`. Usa as mesmas chaves. |

Cada provedor real é embrulhado em `ProvedorComRetentativa` (3 chamadas; pausas de 2 s e 4 s; só erros transitórios), e o principal + reserva em `ProvedorComReserva`. `RespostaLLM.modelo` registra quem respondeu (`"provedor:modelo"`). A avaliação final roda sem reserva.

## Resposta da API para o frontend (proposta)

```json
{
  "acao": "responder",
  "resposta": "…",
  "citacoes": [{"doc": "regulamento-v2.md", "versao": "2.0", "item": "7.2", "titulo": "Resgate", "trecho": "…"}],
  "mudanca": {"de": {"versao": "1.0", "trecho": "…"}, "para": {"versao": "2.0", "trecho": "…"}, "desde": "2026-10-01"},
  "data_referencia": "2026-11-28",
  "encaminhado": false
}
```

## Defesa contra prompt injection (em camadas, sem prometer imunidade)

Separação entre instrução e dado; saída em JSON validado; verificador de citações; nenhuma ferramenta ou permissão extra para o modelo; rate limit; testes adversariais documentados (direto pela pergunta e indireto pela base adversarial).

## Stack

Decidido:
- RAG sem treino; LLM via API. Gemini como principal, Groq como reserva, provedor configurável (`LLM_PROVIDER`).
- Rate limit nos endpoints públicos é obrigatório (a chave da API é paga).

Confirmado em 30/11 (M3), detalhes em `decisoes.md`:
- Backend: Python 3.12 + FastAPI + uvicorn, em `backend/app/` (testes em `backend/tests/`).
- Busca: `rank-bm25` (entra na M5).
- LLM: interface `LLMProvider.generate_json(system, user) -> str` em `backend/app/llm/`, com `gemini` (SDK oficial `google-genai`, JSON por `response_mime_type`), `groq` (cliente `openai` com `base_url` do Groq e `response_format` JSON) e `fake` (testes, sem rede), escolhidos por `LLM_PROVIDER`.

Proposta, ainda a confirmar:
- Frontend: página estática (HTML/JS ou Vite) servida pelo próprio backend, para ter um único deploy.
- Deploy: a definir (ex.: Cloud Run com os créditos do Google Cloud, ou Render/Railway).

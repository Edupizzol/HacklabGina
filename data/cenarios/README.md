# Cenários de teste — SÓ PARA TESTES

Cada pasta `data/cenarios/<nome>/` tem uma base documental alternativa em `data/cenarios/<nome>/docs/`, usada para testar um comportamento específico da Lina. Todos os documentos são FICTÍCIOS.

Regras:
- Nunca misturar estes arquivos com `data/docs/` nem indexá-los na base oficial.
- Cada cenário é uma cópia da base oficial mais uma alteração descrita no seu `README.md`.
- Ao mudar `data/docs/`, replique a mudança nas cópias (os cenários não se atualizam sozinhos).

| Cenário | O que testa | Ação esperada |
| --- | --- | --- |
| `conflito-com-prioridade/` | FAQ contradiz o regulamento vigente | `responder` pelo regulamento |
| `conflito-sem-prioridade/` | Dois documentos do mesmo nível divergem | `abster_e_encaminhar` |
| `fonte-removida/` | Documento de taxas ausente | `abster_e_encaminhar` nas perguntas de taxa |

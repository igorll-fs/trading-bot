# Instruções para agentes

**Trabalho com IAs:** ler `.codex/COLLABORATION.md` antes de alterar arquivos.

Preserve as convenções e os comandos existentes do projeto. Consulte o README e os arquivos de configuração para identificar a stack e as verificações necessárias.

## Graphify e Agency Agents

- Use `graphify update .` para gerar ou atualizar o grafo local do checkout e `graphify query "<pergunta>"` para mapear fluxos que cruzam arquivos. Confira as relações importantes no código e siga as exclusões de `.graphifyignore`. Mantenha `graphify-out/` fora do Git.
- Quando o usuário pedir um especialista do **Agency Agents**, use o agente global do Codex pelo nome, respeitando o escopo e as instruções do projeto. Para tarefas de arquitetura, consulte primeiro o grafo do checkout e confirme as referências no código antes de repassar o contexto.

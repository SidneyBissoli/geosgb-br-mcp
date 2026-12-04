"""O núcleo das quatro camadas de teste por ferramenta, em Python.

Port do `@sbissoli/mcp-tool-tests` 0.5.0 (mcp-br-commons), que é um pacote npm e não serve a este
servidor: mesma semântica, mesmos nomes (em snake_case) e o MESMO formato de gravação (`caso`, `tool`,
`args`, `gravadoEm`, `interacoes`; `.json.gz` acima de 64 KB), para que uma gravação daqui se leia com
as ferramentas dos oito irmãos TypeScript. Se um segundo servidor Python aparecer, isto vira pacote no
PyPI em vez de cópia.

- `casos`: o tipo do caso e os ajudantes `algum`/`todos`/`contem`;
- `gravacao`: gravação e reprodução das idas ao portal pela costura do httpx (`AsyncClient` com um
  transport nosso), no lugar do `globalThis.fetch` dos irmãos;
- `cliente`: chama UMA tool como um cliente MCP de verdade (`Client` em memória do SDK);
- `guardas`: cobertura, gravação em dia, `limit` sem paginador e os portões de tamanho.
"""

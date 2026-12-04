# Imagem do contêiner do geosgb-br-mcp: o servidor MCP por Streamable HTTP
# (`geosgb-mcp-http`, src/geosgb_mcp/http.py) atrás do Worker de borda em worker/,
# que serve https://geosgb.sidneybissoli.com/mcp. Construída pelo `wrangler deploy`
# a partir de worker/wrangler.jsonc (image: ../Dockerfile), no CI (deploy-container.yml).
#
# Duas etapas: a primeira constrói o wheel do código desta árvore (não o do PyPI, para
# que o contêiner e a tag sejam o mesmo commit); a segunda instala só o wheel e as
# dependências de produção. Sem cache em disco: o servidor não guarda nada além da lista
# de substâncias em memória, e o disco do contêiner é efêmero.

FROM python:3.12-slim AS build
WORKDIR /src
RUN pip install --no-cache-dir build==1.3.0
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN python -m build --wheel --outdir /dist

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 PORT=8080
COPY --from=build /dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm /tmp/*.whl \
    && useradd --system --uid 10001 geosgb
USER geosgb
EXPOSE 8080
CMD ["geosgb-mcp-http"]

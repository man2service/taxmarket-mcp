# Built in CI (GitHub Actions) and pushed to a container registry, then deployed to
# Kakao Cloud (PlayMCP in KC) via "이미지 등록". The public comparison-test dataset is
# bundled inside the package (src/taxmarket_mcp/_data/catalog.json), so there is no
# build-time download and no runtime network dependency — the KC runtime blocks egress.
# The server speaks MCP over Streamable HTTP (stateless) at /mcp/ — see server.py.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080 \
    HOST=0.0.0.0

WORKDIR /app

# README.md is required by pyproject's `readme = ...` at wheel-build time. `src` carries
# the package AND the bundled catalog.json (shipped into the wheel via force-include).
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir . \
    && python -c "from taxmarket_mcp.data import Catalog; i=Catalog().index(); assert i.family_count>10, i.family_count; print('bundled catalog:', i.family_count, 'families,', i.ranking_count, 'rankings')"

EXPOSE 8080

# Honors $PORT / $HOST if the platform injects them.
CMD ["python", "-m", "taxmarket_mcp"]

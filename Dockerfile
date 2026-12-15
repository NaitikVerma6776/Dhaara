# One image serves the React app and the FastAPI drainage API on the same origin.
# The original Copernicus GeoTIFF is not copied. The API reads the processed grids.

FROM node:22.12.0-bookworm-slim AS frontend
WORKDIR /src/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
ENV VITE_API_BASE=
RUN npm run build

FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DOWNSTREAM_REQUIRE_DATA=1
ENV DOWNSTREAM_REQUIRE_FRONTEND=1
ENV PORT=8080

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY hydrology ./hydrology
COPY server ./server
COPY data/processed/grid ./data/processed/grid
COPY feasibility/data/osm_kunah.json ./feasibility/data/osm_kunah.json
COPY --from=frontend /src/web/dist ./web/dist

EXPOSE 8080
CMD ["sh", "-c", "exec python -m uvicorn server.main:app --host 0.0.0.0 --port ${PORT:-8080} --workers 1"]

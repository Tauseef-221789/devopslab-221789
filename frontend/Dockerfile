# syntax=docker/dockerfile:1.7
# Angular frontend image. Build context: ./frontend

# --- 1. Build the production bundle -------------------------------------------------------
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build:prod

# --- 2. Serve it with nginx ---------------------------------------------------------------
FROM nginx:1.27-alpine AS runtime
ARG APP_VERSION=dev
LABEL org.opencontainers.image.title="flight-delay-frontend" \
      org.opencontainers.image.description="Angular dashboard for the flight delay benchmark" \
      org.opencontainers.image.version="${APP_VERSION}"

# API_BASE_URL is written to assets/config.json at container start (empty = same origin, via the /api proxy)
ENV API_BASE_URL=""
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY docker/40-runtime-config.sh /docker-entrypoint.d/40-runtime-config.sh
RUN chmod +x /docker-entrypoint.d/40-runtime-config.sh
COPY --from=build /app/dist/flight-delay-benchmark/browser /usr/share/nginx/html

EXPOSE 4200
HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=5 \
  CMD wget -qO- http://127.0.0.1:4200/ >/dev/null || exit 1

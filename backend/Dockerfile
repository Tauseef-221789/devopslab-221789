# syntax=docker/dockerfile:1.7
# PHP backend image. Build context: ./backend  (the research dataset arrives as the named
# build context "dataset", see compose.yaml; without it the image has no data and /api/results returns 500).

# --- 1. Production Composer dependencies -------------------------------------------------
FROM composer:2 AS vendor
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-interaction --no-progress --prefer-dist --optimize-autoloader --no-scripts

# --- 2. Default (empty) dataset stage; override with --build-context dataset=../dataset ---
FROM scratch AS dataset

# --- 3. Runtime ---------------------------------------------------------------------------
FROM php:8.3-apache AS runtime
ARG APP_VERSION=dev
LABEL org.opencontainers.image.title="flight-delay-backend" \
      org.opencontainers.image.description="PHP REST API for the flight delay benchmark" \
      org.opencontainers.image.version="${APP_VERSION}"

ENV APP_VERSION=${APP_VERSION} \
    DATASET_PATH=/app/dataset/flight_delay_results.csv \
    USERS_DB_PATH=/app/data/users.sqlite \
    CORS_ALLOWED_ORIGINS=http://localhost:4200,http://127.0.0.1:4200

RUN cp "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini" \
 && a2dissite 000-default \
 && a2dismod -f autoindex status >/dev/null
COPY docker/php.ini "$PHP_INI_DIR/conf.d/99-app.ini"
COPY docker/ports.conf /etc/apache2/ports.conf
COPY docker/vhost.conf /etc/apache2/sites-available/app.conf
RUN a2ensite app >/dev/null
# Accounts live in SQLite; the container root is read-only, so compose mounts a volume here.
RUN mkdir -p /app/data && chown www-data:www-data /app/data

WORKDIR /app
COPY --from=vendor /app/vendor ./vendor
COPY composer.json ./
COPY src ./src
COPY public ./public
COPY --from=dataset flight_delay_results.csv ./dataset/flight_delay_results.csv

EXPOSE 5000
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=5 \
  CMD php -r 'exit(@file_get_contents("http://127.0.0.1:5000/api/health") ? 0 : 1);'
# Apache's master process binds the port as root and serves requests as www-data.

# Деплой на сервер (публичный доступ)

Стек поднимается за обратным прокси **Caddy** с автоматическим HTTPS: один домен,
фронтенд на `/`, API на `/api`. Наружу открыт только Caddy (порты 80/443), база и
бэкенд — во внутренней сети Docker.

## 0. Что понадобится
- VPS с публичным IP (Ubuntu 22.04+, 1–2 ГБ RAM). Провайдеры: Hetzner, DigitalOcean,
  Vultr; в РФ — Timeweb Cloud, Selectel, Yandex Cloud.
- Доменное имя, указывающее на IP сервера. Если домена нет — возьмите **бесплатный**
  поддомен на [DuckDNS](https://www.duckdns.org) (например `mytennis.duckdns.org`) и
  пропишите там IP сервера. Caddy выдаст валидный сертификат и на него.

## 1. Подготовка домена
Создайте A-запись `ваш-домен → IP сервера` (в DuckDNS — просто впишите IP в панели).
Проверьте: `ping ваш-домен` должен резолвиться в IP сервера.

## 2. Сервер: Docker
```bash
# на сервере (Ubuntu)
sudo apt update && sudo apt install -y docker.io docker-compose-plugin git
sudo usermod -aG docker $USER && newgrp docker      # чтобы docker без sudo
```
Откройте порты 80 и 443 (если включён ufw):
```bash
sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw allow OpenSSH && sudo ufw enable
```

## 3. Код на сервер
```bash
git clone <URL-вашего-репозитория> tennis && cd tennis
```
> Важно: в репозитории уже лежат данные игроков и фото
> (`app/modules/prediction/data/`) и модель (`logreg_model/`) — они нужны для сборки.
> Если их нет, перенесите вручную (`scp`), т.к. на сервере их неоткуда сгенерировать.

## 4. Секреты
```bash
cp .env.prod.example .env.prod
openssl rand -hex 32          # сгенерировать значение для secret_key
nano .env.prod                # заполнить DOMAIN, ACME_EMAIL, secret_key,
                              # admin_token и пароль БД (одинаковый в database_url
                              # и POSTGRES_PASSWORD)
```

## 5. Запуск
```bash
docker compose -f docker-compose.prod.yml up -d --build
```
Первый запуск Caddy сам получит TLS-сертификат (нужно, чтобы домен уже резолвился в
этот сервер и порты 80/443 были открыты). Через ~10–30 сек открывайте:

**https://ваш-домен** — приложение, **https://ваш-домен/api/players** — API.

## Обновление версии
```bash
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

## Полезное
- Логи: `docker compose -f docker-compose.prod.yml logs -f caddy` (или `app`).
- Остановить: `docker compose -f docker-compose.prod.yml down` (данные БД и сертификаты
  сохранятся в volume'ах).
- Локальная разработка по-прежнему через обычный `docker-compose.yml`
  (`docker-compose up --build`) — этот файл не трогался.

# Настройки публикаций Vibe Science (X, Instagram, LinkedIn)

Собрано 2026-12-16 из репозитория `psalovsky/vibe_science` (коммит `aabbaaf`) и из чата «ТАЛАРИС».
Ключей и паролей здесь нет. Они лежат только в GitHub Secrets репозитория `vibe_science`.

## Аккаунты

| Сеть | Аккаунт | Buffer channel ID | Проверка канала в коде |
|---|---|---|---|
| X | @VibeScience_ (https://x.com/VibeScience_), имя «Vibe Science» | ищется автоматически, можно задать `BUFFER_X_CHANNEL_ID` | service `twitter`, handle `vibescience_`, X account ID `2129650997819564032` |
| Instagram | vibe_science_ | `6b16e2355ead0a865d4779ab` | service `instagram`, name `vibe_science_` |
| LinkedIn | страница `vibe-science-research` | `6b16cc8b5ead0a865d462ace` | service `linkedin`, page ID `145558663` |

Описание профиля X: *Open science for curious minds. AI-assisted research, bold hypotheses, reproducible experiments. Curiosity is the starting point. Evidence is the deciding factor.*

Сайт: https://psalovsky.github.io/vibe_science/ (GitHub Pages, ветка `main`, папка `/docs`).

## Как устроено

GitHub Actions в `vibe_science` → Buffer API (`https://api.buffer.com`, GraphQL) → соцсети.
Buffer выбран бесплатный: до 3 каналов, до 10 постов в очереди на канал, 1 API-ключ.
Сторонних платных сервисов нет.

- **Расписание:** один пост в день, 10:00 Europe/Stockholm. Слот выбирает GitHub (`customScheduled`), недельное расписание в Buffer не трогается.
- **Источник постов:** issue в `vibe_science`. Тексты запуска лежат в `social/x-launch-posts.json` (номер issue → текст). Картинки лежат в `social/x-visual-assets.json`, файлы в `docs/assets` на GitHub Pages.
- **Квитанция:** перед отправкой бот пишет комментарий-квитанцию в issue. После ответа Buffer он её обновляет. Квитанция в статусе pending сама не повторяется: сначала надо сверить очередь в Buffer.

### Триггеры

| Сеть | Workflow | Автоматически | Вручную (Actions → Run workflow) |
|---|---|---|---|
| X | `publish-x.yml` | **новый issue от psalovsky ставится в очередь сразу**; чужой issue ставится после метки `share-on-x` | `issue_number` (0 = вводный пост), `dry_run` |
| Instagram | `publish-instagram.yml` | метка `share-on-instagram` | `issue_number` (-1 = серия запуска, 0 = манифест), `dry_run` |
| LinkedIn | `publish-linkedin.yml` | метка `share-on-linkedin` | `issue_number` (0 = вводный пост), `dry_run` |

Служебные workflow: `verify-buffer.yml` (проверка канала X, только чтение), `finish-x-launch.yml` (разовая очередь запуска #2–8), `refresh-x-visuals.yml`. Последний был разовой операцией миграции: он меняет картинки в постах из очереди, но при этом **ставит новые посты взамен #0 и #1**, не сверяясь с `x-external-publications.json`. Он запускается и сам, при изменении `social/x-visual-assets.json`. Повторно запускать только после проверки, что старые посты удалены.

### Секреты и переменные (Settings → Secrets and variables → Actions)

| Имя | Тип | Значение |
|---|---|---|
| `BUFFER_API_KEY` | secret | ключ Buffer API с правом создавать посты |
| `BUFFER_X_CHANNEL_ID` | variable, необязательная | если задана, должна совпадать с найденным каналом X |
| `X_AUTOPUBLISH_ENABLED` | variable | `true` включает реальную отправку в X |
| `INSTAGRAM_AUTOPUBLISH_ENABLED` | variable | `true` включает отправку в Instagram по метке |
| `LINKEDIN_AUTOPUBLISH_ENABLED` | variable | `true` включает отправку в LinkedIn по метке |

Если переменная не задана, публикация по метке или новому issue работает как dry run: показывает превью и ничего не отправляет. **Исключение в `vibe_science`:** ручной запуск Instagram и LinkedIn с `dry_run: false` отправляет пост, даже если `*_AUTOPUBLISH_ENABLED` не задана. Переменная там блокирует только публикацию по метке. В новом конвейере этого репозитория отправка всегда требует и `dry_run: false`, и переменную `true`.

### Особенности сетей

- **Instagram:** без картинки пост не отправляется, поэтому сначала нужно добавить issue в `x-visual-assets.json`. Ссылки в тексте нет, в конце стоит «link in bio» и хэштеги `#VibeScience #OpenScience #Research`. В metadata: `type: post`, `shouldShareToFeed: true`, `isAiGenerated: true`.
- **LinkedIn:** тексты те же (`x-launch-posts.json`), канал проверяется по slug страницы.
- **X:** заголовки подаются нейтрально, как анонс обсуждения, без выдуманных научных выводов. Бот не ставит упоминаний, ответов, подписок и репостов при правках.

## Правила

1. **Новый issue в `vibe_science` от psalovsky сразу ставит пост в очередь X.** Не создавать issue без согласия владельца: это публикация.
2. Перед публикацией показать владельцу тексты и картинки.
3. Посты в X (#0 и #1) уже вышли через vidIQ, их держит `social/x-external-publications.json`. Не отправлять их повторно. Нельзя публиковать один и тот же текст и вручную, и через workflow.
4. Квитанцию со статусом успеха не удалять. Квитанцию в статусе pending удалять только после сверки очереди и истории в Buffer.
5. Публикуется только публичный репозиторий `vibe_science`. Приватные репозитории не упоминать и не раскрывать.
6. В `vibe_science` пишут только по-английски.
7. Talaris (летающий диск) и Talaris Space (issue #7, космический корабль) — это разные темы.

## Статус на 2026-12-07 … 2026-12-15

- X: Buffer API проверен, очередь запуска #2–8 поставлена, картинки заменены. Фактическая доставка в X отдельно не подтверждена.
- LinkedIn и Instagram: workflow добавлены 2026-12-07, канал проверяется по ID. Есть пакет запуска (`issue_number = -1`).
- 2026-12-13/15: на сайт добавлены страница Talaris и копия журнала: https://psalovsky.github.io/vibe_science/research/talaris-journal/. Посты о Talaris не сделаны.

## Новый порядок: статьи пишем здесь, площадки забирают их сами (pull)

В этом репозитории нет секретов и нет публикующих workflow. Каждая площадка раз в день забирает одобренные статьи своими силами:

| Площадка | Где workflow | Когда | Что делает |
|---|---|---|---|
| FindAIValue (`findaivalue.com/insights/`) | `WorkLeverage/.github/workflows/sync-insights.yml` | ежедневно 07:17 UTC + кнопка Run workflow | копирует статьи с каналом `findaivalue` в `apps/web/content/insights/` и картинки в `apps/web/public/insights/`, коммитит в `main`; Railway деплоит сайт |
| Vibe Science (сайт + X, Instagram, LinkedIn) | `vibe_science/.github/workflows/sync-publications.yml` | ежедневно 07:41 UTC + кнопка Run workflow | собирает `docs/articles/<slug>/`, коммитит в `main` (GitHub Pages), затем ставит посты в Buffer на ближайший свободный день в 10:00 по Стокгольму |

Обе площадки используют только свои права: `GITHUB_TOKEN` своего репозитория и уже существующий `BUFFER_API_KEY` в `vibe_science`. Код публикации берётся из `main` этого репозитория, поэтому в `main` сюда может писать только владелец.

1. Создать папку `articles/YYYY-MM-DD-slug/` по образцу `articles/_template/`: `article.md` и обложку. Писать на английском.
2. Открыть PR. Workflow `Check articles` проверит формат и длину постов (с настоящей ссылкой) и покажет превью, ничего не отправляя. Черновики тоже проверяются.
3. Поставить `status: approved` и слить PR в `main`. Ближайший ежедневный запуск опубликует статью. Чтобы не ждать, запустить вручную: сначала FindAIValue (Actions → Sync insights → Run workflow), затем Vibe Science (Actions → Publish articles from psalovsky/publications → Run workflow, снять `dry_run`).
4. Поля статьи:
   - `channels` — где публиковать: `site` (Vibe Science), `findaivalue`, `x`, `instagram`, `linkedin`;
   - `home` — основная копия: `site` или `findaivalue`. На неё указывают `rel=canonical` второй копии и ссылка `{url}` в постах. Посты ждут, пока основная копия откроется.
5. Журнал публикаций Vibe Science и соцсетей — `social/publications-ledger.json` в `vibe_science`. Повторный запуск не дублирует посты. Запись `pending` сама не повторяется: сначала сверить очередь в Buffer.
6. Снять статью с FindAIValue: вернуть `status: draft` или убрать `findaivalue` из `channels`; следующая синхронизация удалит её папку (только папки, созданные синхронизацией). С сайта Vibe Science и из соцсетей статья сама не удаляется.

### Переключатели в `vibe_science` (Settings → Secrets and variables → Actions → Variables)

| Имя | Что это |
|---|---|
| `SITE_PUBLISH_ENABLED` | `true` — публиковать статьи на сайт Vibe Science (новая переменная) |
| `X_AUTOPUBLISH_ENABLED`, `INSTAGRAM_AUTOPUBLISH_ENABLED`, `LINKEDIN_AUTOPUBLISH_ENABLED` | уже есть; `true` — отправлять в соответствующую сеть |

Пока переменная не `true`, канал работает в режиме превью. Для FindAIValue переключателя нет: одобренная статья с каналом `findaivalue` публикуется.

**Старые workflow в `vibe_science` пока работают:** новый issue от psalovsky по-прежнему ставит пост в X. Чтобы не было дублей, анонсы статей идут только через статьи, а issue в `vibe_science` остаются для обсуждения исследований.

## Копия кода

Workflow, скрипты и файлы `social/` скопированы в `reference/vibe-science/` как образец.
Они лежат **не** в `.github/workflows`, поэтому здесь не запускаются. В коде есть проверка `REPO = "psalovsky/vibe_science"`, поэтому из другого репозитория он ничего не отправит.

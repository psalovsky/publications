# Публичные ресурсы и площадки для статей

Собрано 2026-12-16 из PROFILE.md (freelance-zapad), репозитория vibe_science, сайта findaivalue.com и почты (письма от сервисов).

## 1. Что уже есть

| Ресурс | Адрес | Статус | Публикация отсюда |
|---|---|---|---|
| Сайт Vibe Science | https://psalovsky.github.io/vibe_science/ | работает, GitHub Pages | **да:** раздел `/articles/` |
| X | https://x.com/VibeScience_ | работает. По письмам Buffer посты выходят ежедневно в 09:00–09:03 UTC с 07.12 по 15.12 | да, через Buffer |
| LinkedIn, страница | vibe-science-research (Buffer) | работает. По письмам Buffer посты выходят ежедневно | да, через Buffer |
| Instagram | vibe_science_ | работает. Пост 08.12 вышел | да, через Buffer (нужна картинка) |
| LinkedIn, личный профиль | https://es.linkedin.com/in/paul-salowski-a4228a10 | работает. Из Buffer **отключён 07.12** | нет. Свободного слота в Buffer нет: на бесплатном тарифе 3 канала |
| GitHub | https://github.com/psalovsky | работает | репозиторий и issue |
| FindAIValue | https://findaivalue.com/ | работает (Next.js, репозиторий WorkLeverage) | **раздела статей нет:** нужно сделать |
| Talaris, журнал | https://talaris-journal.up.railway.app | работает | только ссылки |
| ИИ-команда (RU) | https://ii-komanda.ru/ | работает | — |
| Partenit | https://partenit.io/ | работает | — |
| arXiv | arXiv:2604.20795 (соавтор) | опубликовано | — |
| Medium | аккаунт есть (рассылки приходят на имя Paul). Адрес профиля и статьи не найдены | **уточнить** | нет |
| Facebook | аккаунт есть: через него подтверждён профиль на Freelancer.com. Страница и группа не найдены | **уточнить** | нет |
| Telegram-каналы | в почте и профилях не найдены | **уточнить:** нужны названия | нет |

## 2. Западные площадки, где публикации имеют вес

Для AI-инженерии и исследований. Порядок — по пользе для поиска клиентов и репутации.

| Площадка | Зачем | Бесплатно | Авто-публикация |
|---|---|---|---|
| **LinkedIn Articles / Newsletter** (личный профиль) | основной канал для B2B-клиентов и рекрутеров | да | API для статей закрыт: вручную. Пост можно через Buffer, если освободить слот |
| **Medium** + издания Towards Data Science, Towards AI, Level Up Coding | охват и поиск Google. Статья в издании весит больше личного блога | да (заявка редактору) | API закрыт для новых ключей: импорт по ссылке (Import story), canonical на наш сайт |
| **Substack** | своя рассылка и подписчики | да | нет API: вручную или по RSS |
| **dev.to** | разработчики, хорошо индексируется | да | **да, API, canonical_url** |
| **Hashnode** | блог разработчика, можно на своём домене | да | **да, GraphQL API** |
| **Hacker News** (Show HN) | самый сильный разовый всплеск для технических проектов | да | вручную, только по существу |
| **Reddit:** r/MachineLearning, r/LocalLLaMA, r/LangChain | обсуждение и обратная связь | да | вручную, по правилам сабреддита |
| **Hugging Face** (Blog community, Papers, Spaces) | вес в ML-сообществе. Демо как Space | да | да (git) |
| **Zenodo + ORCID** | DOI для статей и отчётов. Ссылаться можно как на публикацию | да | **да, API Zenodo** |
| **ResearchGate, Google Scholar** | научный профиль, видна статья с arXiv | да | вручную |
| **Product Hunt** | запуск FindAIValue | да | вручную, один раз |
| **YouTube** | демо-ролики (call center, ПДД, Talaris) | да | API есть |
| Bluesky, Threads, Mastodon (sigmoid.social) | дублирование X для исследователей | да | Bluesky и Mastodon — API. Threads есть в Buffer |

## 3. Предлагаемая схема

1. Оригинал статьи на нашем сайте (Vibe Science, а для бизнес-тем FindAIValue) — **canonical**.
2. Автоматически: X, Instagram, LinkedIn-страница (Buffer), dev.to, Hashnode, Zenodo (DOI для исследовательских текстов).
3. Вручную по чек-листу из этого репозитория: личный LinkedIn (статья), Medium (импорт), Substack, HN/Reddit — когда есть повод.

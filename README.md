<div align="center">

# eHealth API Docs

**API‑документація ЕСОЗ**

<br/>

[![PROD](https://img.shields.io/badge/PROD-docs.ehealth.gov.ua-0b6bcb?style=for-the-badge)](https://docs.ehealth.gov.ua)
[![PREPROD](https://img.shields.io/badge/PREPROD-docs--preprod-b36b00?style=for-the-badge)](https://docs-preprod.ehealth.gov.ua)
[![DEMO](https://img.shields.io/badge/DEMO-docs--demo-12805c?style=for-the-badge)](https://docs-demo.ehealth.gov.ua)
[![STAGE](https://img.shields.io/badge/STAGE-docs--stage-5a6b7a?style=for-the-badge)](https://docs-stage.ehealth.gov.ua)

![OpenAPI](https://img.shields.io/badge/OpenAPI-3.1-6ba539?style=flat-square&logo=openapiinitiative&logoColor=white)
![Scalar](https://img.shields.io/badge/Scalar-1.62.9--ehealth--custom-0f1a24?style=flat-square)

[Модель](#модель) · [Структура](#структура) · [Гілка і середовища](#гілка-і-середовища) · [Оновлення контенту](#оновлення-контенту)

</div>

<br/>

## Модель

<p align="center">
  <img src="docs/structure.svg" alt="base і overlay збираються у dist для кожного середовища, dist публікується через portal" width="900"/>
</p>

| Папка | Що це |
|---|---|
| **`base/`** | OpenAPI кожного сервісу для кожного середовища. |
| **`overlay/`** | Конфіг шар поверх `base/`: gov IDs, badges, description, version. Дані з ключем `(service, METHOD, path)`. |
| **`dist/<env>/`** | Згенеровані артефакти, які публікує сайт. |

### Версія документа живе в `overlay/`

Версія це конфігурація, а не контент. `base/<service>/<env>.yaml` версії не містить: це те, що приходить від вендора.
Версії всіх середовищ сервісу лежать в `overlay/<service>/meta.yaml`:

```yaml
version:
  prod: "9.15.6"
  demo: "9.15.20"
```

`build/assemble_site.sh` викликає `build/apply_overlay.py`, який вписує версію в `info.version` та в рядок `**Version: …**`
на початку опису, тож опублікований `specs/<service>.yaml` це `base` + `overlay`. Теги релізів (`build/tag_releases.sh`) беруться з того самого файлу.
Файл від вендора без версії підходить як є. Версію зі спеки, що її містить, знімає
`build/apply_overlay.py strip <spec>`, знайдену версію він друкує в stderr: її треба записати в `meta.yaml`.
Якщо в `base/` версія все ж є, перемагає overlay. Якщо для середовища версії в overlay немає, збірка падає.

## Гілка і середовища

Одна гілка — `main`. Специфікації: `base/<service>/<env>.yaml`, згенероване: `dist/<env>/`.

| Середовище | Docs URL |
|---|---|
| **PROD** | https://docs.ehealth.gov.ua |
| **PREPROD** | https://docs-preprod.ehealth.gov.ua |
| **DEMO** | https://docs-demo.ehealth.gov.ua |
| **STAGE** | https://docs-stage.ehealth.gov.ua |

- PR, що змінює `base/<service>/<env>.yaml` або `dist/<env>/`, деплоїть це середовище.
- Зміни спільних файлів (`portal/`, `build/`, `overlay/`, `static/`, `.github/`) деплоять усі середовища.
- Зміни `portal/` спершу тестуються на пісочниці 8095, потім виходять в усі середовища.
- `overlay/` глобальний: ID та порядок диктує Confluence.

## Структура

```text
api-docs/
├── base/                         специфікації OpenAPI
│   └── <service>/{prod,preprod,stage,demo}.yaml
│       general-mis · medical-events · ehealth-pis · ehealth-trusted-pis
│
├── overlay/                      ids · badges · description · meta
│
├── dist/
│   └── {prod,preprod,stage,demo}/
│
├── static/                       статичні специфікації БЕЗ середовищ: static/<name>/{index.html,openapi.yaml},
│                                 публікуються лише в PROD за власним шляхом /<name>/ (напр. /man-templates-rendering/)
│
├── portal/
│   ├── index.html                єдина Scalar‑оболонка (віддається на /)
│   ├── assets/                   scalar.standalone.js · fonts/ (e‑Ukraine)
│   └── nginx.conf                референс віддачі: gzip / кеш / CORS
│
├── build/
│   ├── scalar_prebuild/          prebuild.mjs: специфікації → dist/<env>/*.json
│   ├── changed_envs.sh           за змінами шляхів визначає, які середовища деплоїти
│   └── stamp_deploy_badge.sh     ставить "deployed <час>" при деплої
│
└── .github/workflows/            CI: preview + env‑deploy
```

<details>
<summary><b>Нотатки до файлів</b></summary>

<br/>

- **`base/<service>/<env>.yaml`** — OpenAPI 3.1 сервісу.
- **`dist/<env>/<service>.json`** — той самий документ, уже оброблений Scalar
  (bundle, coercion, навігація); саме його вантажить `index.html`, сторінка ~2x
  швидша. Генерується з `base/<service>/<env>.yaml`.
- **`scalar.standalone.js`** підключається як
  `?v=<base>-ehealth-custom.<sha256:8>`: `base` — статична версія апстріму, з якої
  форкнулись; хеш — від вмісту файлу, міняється на кожен реальний білд і б'є кеш
  (`assets/` кешується `Cache-Control: immutable` на рік у `nginx.conf`).

</details>

<details>
<summary><b>Індикатор деплою у верхньому правому куті</b></summary>

<br/>

Індикатор показує час останнього деплою **того сервісу, який зараз відкрито** на
сторінці (`#medical-events`, `#general-mis`, `#ehealth-pis`, `#ehealth-trusted-pis`),
наприклад `deployed 14 Sep 2026 15:30 EEST`. Деплой одного сервісу змінює час лише
в нього: якщо вийшов деплой Medical Events на stage, то на `docs-stage.ehealth.gov.ua`
у PIS час лишається попереднім.

Час сервісу — це час останнього merge в `main`, що змінив його файли
(`base/<service>/<env>.yaml` або `overlay/<service>/`). Він береться з git‑історії
під час деплою, окремо ніде не зберігається. `build/stamp_deploy_badge.sh`
проставляє його в копію `index.html`, яка публікується; сам `index.html` у
репозиторії не змінюється.

Для прев'ю PR сервіси, які змінює цей PR, отримують поточний час.

Усі шляхи в `index.html` відносні, тож сайт працює з будь‑якого шляху на будь‑якому
хості (nginx, CDN, S3, GitHub Pages).

</details>

## Оновлення контенту

Є два окремі процеси: зміна специфікації і зміна конфігурації.

```mermaid
flowchart LR
    subgraph SPEC["Зміна специфікації (base/)"]
        direction LR
        A1["PR у base/"] --> A2["Review"] --> A3["Merge + CI"] --> A4["Release tag"] --> A5["Deploy"]
    end
    subgraph CFG["Зміна конфігурації (overlay/)"]
        direction LR
        B1["PR у overlay/"] --> B2["Review"] --> B3["Merge + CI"] --> B4["Deploy"]
    end
```

| | Специфікація (`base/`) | Конфігурація (`overlay/`) |
|---|---|---|
| Що змінюється | `base/<service>/<env>.yaml` | gov IDs, badges, description, version |
| Release tag | створюється | **не змінюється** |
| Версія | оновлюється | **не змінюється** |
| Час деплою сервісу | оновлюється | оновлюється |

Тобто зміну в `overlay/` можна замерджити й задеплоїти окремо: вона оновить час
деплою сервісу в індикаторі, але не створить новий реліз і не змінить git‑тег.

Перед PR перегенеруйте `dist/` (потрібні Node і локальний Chrome; `npm ci` скрипт робить сам):

```bash
build/regen_dist.sh            # усі середовища
build/regen_dist.sh preprod    # лише одне (prod | preprod | stage | demo)
```

Скрипт для кожного середовища збирає site-root (`build/assemble_site.sh`), запускає
`prebuild.mjs` і копіює `scalar-docs/*.json` та `manifest.json` у `dist/<env>/`.
Перевірити, що `dist/` не застарів (те саме, що робить CI):

```bash
for e in prod preprod stage demo; do build/assemble_site.sh $e /tmp/site-$e; done
```

CI на кожен PR перевіряє, що `dist/` відповідає `base/` і `overlay/`; прев'ю
піднімається на коміт (`<PR>.docs-<env>.ehealth.gov.ua` для кожного зачепленого середовища),
а середовища, зачеплені змінами, деплояться на merge у `main`.

## Об'єднаний документ

Усі перетворення та що перевіряти після оновлення специфікацій: [docs/merged-build.md](docs/merged-build.md).

## Перехід на об'єднаний документ: старі посилання

Зараз адреси мають вигляд `/<service>/tag/<tag>/<METHOD><path>`. В об'єднаному документі
вони стають `/tag/<ENT-тег>/<METHOD><path>[~pis|~tpis]`. Щоб старі посилання (Confluence,
листи, закладки) не зламались, nginx віддає 301 на нову адресу.

- `overlay/old-urls/<env>.json` — знімок старих адрес кожного середовища (`gen_old_links_map.py snapshot`).
  Його не перегенеровують після переходу: старих JSON на prod більше не буде.
- `build/assemble_confluence_site.sh` кладе в корінь сайту `old-links.map`
  (`gen_old_links_map.py map`); збірка падає, якщо стара операція не має нової адреси.
- `portal/nginx.merged.conf` підключає `old-links.map` і замінює `portal/nginx.conf`.

Чекліст деплою об'єднаного документа:

1. Перед переходом кожного середовища оновити його знімок з живої документації:
   `curl -s -o <dir>/prod-<service>.json https://<docs-host>/scalar-docs/<service>.json`
   для чотирьох сервісів (`docs.` / `docs-preprod.` / `docs-stage.` / `docs-demo.ehealth.gov.ua`), потім
   `build/gen_old_links_map.py snapshot <dir> > overlay/old-urls/<env>.json`.
2. Зібрати сайт (`build/assemble_confluence_site.sh <env> <out>`) і перевірити, що є `<out>/old-links.map`.
3. Підставити `portal/nginx.merged.conf` замість `portal/nginx.conf`, `nginx -t`, reload.
4. Після кожного деплою: reload nginx (мапа читається лише при старті/reload).
5. Перевірити: `build/check_old_links.py https://<docs-host> overlay/old-urls/<env>.json` — має бути 0 bad.

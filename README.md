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
- **`dist/<env>/ehealth.yaml`** — об'єднаний документ чотирьох сервісів; **`ehealth.json`** — він же,
  уже оброблений Scalar (bundle, coercion, навігація); саме його вантажить `index.html`, сторінка ~2x
  швидша. Обидва генерує `build/regen_dist.sh` з `base/` і `overlay/`.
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

Скрипт для кожного середовища зводить чотири сервіси в один документ (див. [Об'єднаний документ](#обєднаний-документ)),
запускає `prebuild.mjs` і копіює результат у `dist/<env>/`.
Перевірити, що `dist/` не застарів (те саме, що робить CI):

```bash
for e in prod preprod stage demo; do build/assemble_site.sh $e /tmp/site-$e; done
```

CI на кожен PR перевіряє, що `dist/` відповідає `base/` і `overlay/`; прев'ю
піднімається на коміт (`<PR>.docs-<env>.ehealth.gov.ua` для кожного зачепленого середовища),
а середовища, зачеплені змінами, деплояться на merge у `main`.

## Об'єднаний документ

Сайт показує **один документ** на середовище (`dist/<env>/ehealth.yaml` + `ehealth.json`), зібраний із чотирьох
специфікацій сервісів у `base/`. Вендор і далі постачає сервіси окремо, тому `build/regen_dist.sh` на кожній
поставці заново зводить їх в один документ:

| Скрипт | Що робить | Дані |
|---|---|---|
| `build/apply_confluence_links.py` | таблиця метаданих у кожному методі: ESOZ API ID (посилання на Confluence), Scope, Auth, Accessibility | `overlay/confluence-links.json`, `overlay/auth.json` |
| `build/merge_services.py` | один документ; однакові METHOD + path різних сервісів — `<path>~pis` / `<path>~tpis`; назви `PIS.` / `TRUSTED PIS.`; сервери PIS; розділ Overview | `overlay/overview.md`, `overlay/service-servers.json` |
| `build/apply_confluence_tree.py` | бокове меню за Confluence: категорія → сутність → методи; посилання всередині документа | `overlay/confluence-tree.json`, `overlay/manual-placement.json` |
| `build/yaml_io.py` | спільний запис YAML для скриптів вище | — |
| `build/merged_inputs.py` | контрольні суми входів (`dist/<env>/inputs.sha256`): CI падає, якщо `base/` чи `overlay/` змінено без `regen_dist.sh` | — |

Один раз зроблене й уже лежить у репозиторії: `portal/index.html` (один документ), патч Scalar P13 і групи меню P14
(`SCALAR_PATCHES.md`), `portal/old-links/<env>.map` (301 зі старих адрес `/<service>/...`, підключає `portal/nginx.conf`).

### Чекліст кожної поставки (нові або змінені методи)

1. Покласти специфікацію сервісу в `base/<service>/<env>.yaml`, версію — в `overlay/<service>/meta.yaml`.
2. `build/regen_dist.sh <env>`.
3. **Кожен метод має потрапити в сутність Confluence.** Якщо якийсь метод не знайшов сутності, збірка
   падає і друкує список таких методів. Для кожного:
   - є сторінка в Confluence — додати метод у `overlay/confluence-tree.json` (і `confluence-links.json`);
   - сторінки ще немає — додати рядок `"<service> <METHOD> <path>": "<сутність>"` в `overlay/manual-placement.json`
     (сутність — назва з бокового меню, напр. `"Person [ENT-050]"`).
   `<path>/decoded-payload` окремо додавати не треба: він іде за своїм методом.
   Не залишати методи поза групами Confluence (`ALLOW_UNPLACED=1` — лише для локальної перевірки).
4. Переглянути в прев'ю, що нові методи стоять у правильній сутності, а не лише «десь».
5. `build/assemble_site.sh <env> /tmp/site` — перевірка, що `dist/` не застарів (те саме робить CI).

Рішення щодо розділу Overview: [docs/overview-decisions.md](docs/overview-decisions.md).

# Hari Om Construction

[Company website](https://hariomconstruction.in/) · [Architecture](#architecture-and-data-flow) · [Offline checks](#offline-website-checks) · [Local preview](#local-preview)

Hari Om Construction presents its pipeline projects and prepares tender enquiries through a static website. Staff use a separate, access-controlled application for billing and project records. An optional scheduled Worker delivers reminders.

## Follow a tender enquiry

1. Start on the [projects page](https://hariomconstruction.in/projects) and review how the Kaithal scope and provisional connection count are presented.
2. Follow the [contact form](https://hariomconstruction.in/contact#enquiry) into the [draft builder](site.js). Visitors review the prepared message in their own email or WhatsApp app before sending it.
3. Run the [offline tests](.github/tests/test_site.py) to check the enquiry links, form labels and social previews. This review path requires no staff access or live submission.

## Live services

| Service | Address | Source directory | Access |
| --- | --- | --- | --- |
| Public company website | [hariomconstruction.in](https://hariomconstruction.in) | Repository root | Public |
| Office workspace | [tools.hariomconstruction.in](https://tools.hariomconstruction.in) | `office/` | Cloudflare Access |
| Office reminders | Scheduled Worker | `office-reminder-worker/` | Runs on its configured schedule |

## Public website

The company website is built with HTML, CSS, and browser JavaScript. It presents:

- **Home** — company introduction, service overview, and contact links.
- **About** — company profile, principles, and working approach.
- **Services** — pipeline construction, City Gas Distribution, skilled manpower, operations and maintenance, and project coordination.
- **Projects** — the Kaithal city gas contract, its three work areas and provisional connection figure.
- **Credentials** — GST and Udyam registration details and a way to request tender documents.
- **Quality and safety** — the company’s quality, safety, and environmental approach.
- **Gallery** — representative pipeline photographs with source credits.
- **Careers** — a way to start a career enquiry.
- **Contact** — office details, project quotes and tender enquiries.
- **[Company profile](output/pdf/Hari-Om-Construction-Profile.pdf)** — a two-page PDF with services, project experience and procurement contacts.

Contact and careers forms create a draft in WhatsApp or the visitor’s email app. Visitors review the draft and send it themselves. Project and tender enquiries also offer a copy option. The website keeps no lead database. Dark mode is the default and the browser remembers the visitor’s choice when storage is available.

Gallery photographs are illustrative stock images, not a verified Hari Om project portfolio. Their Pexels credits appear on the gallery page. Replace them with company-approved photographs and descriptions before presenting any image as Hari Om work.

## Office workspace

The office application is a separate browser-based workspace:

- **Projects and estimates** — project register, estimates, tax totals, and printable estimate documents.
- **Site operations** — site diary, attendance, expenses, tasks and follow-ups, documents, materials and stock, and construction calculators.
- **Business records** — suppliers and purchase orders, invoices and payments, labour timesheets, equipment and compliance reminders, and project cost reports.
- **Utilities** — CSV exports, downloadable JSON workspace backup, PDF Studio, and links to official portals.

### Monthly project cost report

The project cost and cash report groups invoices by invoice date and collections by the date a payment is recorded. For example, a ₹75,000 invoice issued on 28 March and paid on 4 April is reported like this:

| Reporting month | Amount billed | Cash collected |
| --- | ---: | ---: |
| March | ₹75,000 | ₹0 |
| April | ₹0 | ₹75,000 |

Outstanding is the current total of unpaid invoices. When the payment is recorded, that invoice no longer contributes to the outstanding balance. The report also shows expenses, estimated wages, and purchase orders as separate figures; these categories are not combined with invoiced revenue or collections.

PDF Studio can merge selected PDFs, rotate pages, extract page ranges, and apply a text stamp. PDF files are handled in the browser and the edited file is downloaded to the user’s device. The current tool does not perform OCR; password-protected files may not open.

## Reminder Worker

The Worker reads upcoming tasks, purchase order deliveries, invoice due dates, equipment servicing, and compliance renewals from the office workspace. Its cron schedule is 03:30 UTC, or 09:00 India Standard Time.

It sends an email or WhatsApp digest only when the matching workspace preference is enabled and the required provider secrets are configured. Successful sends are logged by date and channel to prevent duplicate daily digests. Without provider configuration, it sends nothing.

## Architecture and data flow

~~~mermaid
flowchart LR
    Visitor[Public visitor] --> PublicSite[Static company website]
    PublicSite --> Pages[Cloudflare Pages]
    OfficeUser[Approved office user] --> Access[Cloudflare Access]
    Access --> OfficeUI[Office workspace]
    OfficeUI --> Local[Browser local storage]
    OfficeUI --> API[Cloudflare Pages Functions]
    API --> D1[(Cloudflare D1)]
    Worker[Scheduled reminder Worker] --> D1
    Worker --> Email[Email provider]
    Worker --> WhatsApp[WhatsApp Cloud API]
~~~

Cloudflare Access protects the office hostname. The Pages Functions also verify the Access JWT before accepting workspace or photo requests. The verifier checks the issuer, audience, signing key, token time limits, and approved office identity. The API performs its own check; the user interface is not the security boundary.

The Pages Functions expose these application endpoints:

- `GET /api/state` reads the approved user’s saved workspace sections.
- `PUT /api/state` writes one validated section. Only `workspace`, `operations`, and `business` are accepted, with a maximum section payload of 850,000 bytes.
- `POST /api/photos` stores a site-report image in D1. JPEG, PNG, and WebP files are accepted up to 350 KB.
- `GET /api/photos?id=…` returns a photo only after the same user check.

The office Pages project binds the database as `DB`. Its schema is in `office/migrations/0001_office.sql`.

### Storage and synchronization

The browser keeps a local copy of workspace data in local storage so the interface can continue working when the network is unavailable. Online, `office/sync.js` loads and saves shared sections through the Pages API. It checks for remote changes every 20 seconds and retries queued local changes. Site-report photos are stored through the photo API.

D1 stores one JSON snapshot per user and section, rather than one database row per project, invoice, or attendance entry. Updates replace a section snapshot and increment its version. If two devices edit the same section before either receives the other’s update, the last successful save can replace the other device’s changes. Download a JSON backup before substantial edits, and avoid editing the same section on multiple devices at the same time.

Local browser storage is not a substitute for the shared database or a downloaded backup. Signing out of Cloudflare Access does not remove the browser’s local copy. Use a private browser profile on shared computers and clear its site data when you finish.

### PDF processing and external services

PDF Studio loads the pinned `pdf-lib` browser library from jsDelivr when a PDF action is selected. The PDF file is processed in the browser and is not uploaded to the workspace API. The public website bundles its own fonts.

The optional reminder Worker sends through Resend and the WhatsApp Cloud API. Provider credentials belong in Cloudflare Worker secrets, never in source files, browser fields, or workspace records.

## Repository layout

~~~text
.
├── index.html, about.html, services.html, ...
├── styles.css                 Public-site layouts, responsive styles, and themes
├── site.js                    Public navigation, photo controls and enquiry drafts
├── theme.js                   Saved dark/light theme preference
├── images/                    Website and credited gallery images
├── fonts/                     DM Sans and Manrope web fonts and licences
├── output/pdf/                Company profile for the public download links
├── office/
│   ├── index.html             Office workspace entry point
│   ├── office.css             Workspace layout and interface styles
│   ├── office.js              Projects, estimates, diary, and core workspace
│   ├── operations.js          Site operations, stock, documents, calculators
│   ├── business.js            Procurement, invoices, timesheets, assets, reports
│   ├── pdf.js                 Browser-based PDF Studio
│   ├── sync.js                Local cache, D1 sync, and photo requests
│   ├── functions/             Access-checked Pages API functions
│   ├── migrations/            D1 schema migrations
│   └── wrangler.toml          Office Pages and D1 binding configuration
└── office-reminder-worker/
    ├── worker.js              Scheduled reminder digest
    ├── wrangler.toml          Cron and D1 binding configuration
    └── README.md              Provider setup and secret names
~~~

The public site and office app intentionally have separate styles and entry points. Each Cloudflare Pages project uses a different root directory while reading from this repository.

The `office.hariomconstruction.in` hostname is reserved for Nextcloud; the office workspace is published at `tools.hariomconstruction.in`.

## Offline website checks

Run the [public-site checks](.github/tests/test_site.py) from the repository root before pushing a change. Use Python 3.11 or newer. The tests use the standard library and local files only. They do not run JavaScript, contact external sites, submit enquiries, inspect office data or require credentials.

~~~console
python -I -B .github/tests/test_site.py -v
~~~

On Windows, use `py -3.11` in place of `python` if needed. [GitHub Actions](.github/workflows/static-site.yml) repeats these checks on pushes and pull requests with read-only repository permissions. The workflow has no deployment step. A connected Pages build can start independently of the checks.

| Change | What the tests check | What to verify manually |
| --- | --- | --- |
| Add or rename a page | The nine public routes match the sitemap. Each page’s main menu links to all public routes and marks the current page. | Open the new route directly and use both the menu and footer to reach it. |
| Edit content or forms | Local HTML links, fragment IDs, image references, gallery alt text, headings, page titles and wrapped field labels. | Check keyboard focus, image descriptions and the enquiry flow. Use fictional entries and stop before sending. |
| Update shared assets | Each stylesheet or script has a consistent, nonempty `v` parameter across pages that use it. | Change the version when the file changes. The test cannot detect a stale version repeated on every page. |
| Update the company icon | The public pages reference the same square PNG, and the ICO fallback exists. | Export both files from [the original mark](images/mark.svg). Keep the [favicon URL](https://hariomconstruction.in/favicon.png) stable for Search and the organization logo. |
| Change search metadata | Canonical URLs match the nine public routes and social previews. Preview images resolve to local files and have descriptions. The suite also checks sitemap dates and the office exclusion in robots.txt. | Review the title, description and image together in a shared link. Update dates only for substantive changes. |

The offline validator reads the main navigation in each HTML file. If the menu moves to a different format, update the parser alongside the site. It does not validate external links, rendered layout, runtime behavior or complete accessibility.

**404 review** — The hosted error page uses the website root as the base for navigation and shared assets. Check both a single missing route and a nested path such as `/missing/page` in a preview environment.

## Local preview

No package installation or build step is required for the static pages. From the repository root, start Python’s built-in HTTP server:

~~~powershell
py -m http.server 8000 --bind 127.0.0.1
~~~

Open the public site at `http://localhost:8000/` and the office interface at `http://localhost:8000/office/`.

A static local server does not provide Cloudflare Access, Pages Functions, D1, or the scheduled Worker. The office interface can be reviewed locally, but shared cloud sync, protected photo storage, and reminders require their Cloudflare services. Local browser data remains separate from production data.

PDF editing also needs an internet connection to load the library from jsDelivr.

## Deployment model

Cloudflare Pages is connected to the GitHub repository. A push to `main` can trigger separate builds for:

1. **Public site** — repository root, served at `hariomconstruction.in`.
2. **Office workspace** — `office/` as the Pages project root, served at `tools.hariomconstruction.in`. Pages Functions use the `DB` D1 binding in `office/wrangler.toml`.
3. **Reminder Worker** — deployed separately from `office-reminder-worker/`. Its configuration defines the daily cron and the same D1 database binding.

Before the office API is used in a new environment, configure the D1 binding and apply the migrations in `office/migrations/`. Keep the Cloudflare Access policy aligned with the office identity accepted by the API verifier. The Worker needs provider secrets and enabled recipient preferences before it can send a digest.

The website source is static, so there is no application build command. Cloudflare Pages handles the Pages Functions in the office project.

## Reminder provider configuration

The Worker reads the recipient and enabled channels from workspace preferences. Configure credentials only in the Cloudflare Worker’s secret settings:

| Channel | Required secrets | Notes |
| --- | --- | --- |
| Email | `RESEND_API_KEY`, `REMINDER_FROM_EMAIL` | Verify the sender address with Resend. |
| WhatsApp | `WHATSAPP_API_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_TEMPLATE_NAME` | The approved utility template must accept one body text variable. |
| WhatsApp optional settings | `WHATSAPP_LANGUAGE`, `WHATSAPP_API_VERSION` | Defaults are `en_US` and `v27.0`. |

See [office-reminder-worker/README.md](office-reminder-worker/README.md) for the Worker-specific setup notes.

## Maintenance and contribution notes

- Keep page titles, descriptions, navigation, and sitemap entries aligned when adding or renaming a public route.
- When changing a shared stylesheet or script, update its cache-busting query version in the HTML pages that load it.
- Preserve the dark-by-default theme, mobile navigation behavior, and visible keyboard focus styles.
- Keep gallery credits next to photographs; do not label stock imagery as company project work.
- Add D1 schema changes as a new migration. Do not make production data changes as part of a UI-only change.
- Do not commit client or employee records, workspace exports, tokens, or provider secrets.
- Review the public site and office interface at desktop and mobile widths after layout changes.

The static site has no package-managed build. Follow the offline checks with a browser review of affected pages. Review the office workspace separately using only empty or unsaved examples. Leave real office records untouched.

## Third-party assets and licensing

There is no repository-wide code license. Public visibility on GitHub does not itself grant permission to reuse the site’s code. Third-party assets remain subject to their own licenses. The gallery credits two Pexels photographs to Sergei Starostin and one to Asep Fajar Sasmita. The public site bundles [Manrope](fonts/manrope-OFL.txt), [DM Sans](fonts/dm-sans-OFL.txt) and [Lucide icons](images/web/lucide-LICENSE.txt). The office PDF library is served by jsDelivr.

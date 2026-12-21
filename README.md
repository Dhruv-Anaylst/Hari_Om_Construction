# Hari Om Construction

[Company website](https://hariomconstruction.in/) · [Office workspace](https://tools.hariomconstruction.in/) (sign-in required) · [Reminder setup](./office-reminder-worker/README.md)

I built and maintain two web applications for **Hari Om Construction**, a Delhi-based pipeline contractor. Clients use the public website to discuss new work. Staff use the private workspace to prepare estimates, record site progress and track payments by project.

## What I built

| Area | Workflow |
| --- | --- |
| Public website | Explore pipeline and City Gas Distribution services. Review a prefilled project or job enquiry in WhatsApp before sending it. |
| [Estimating](./office/office.js) | Set a project budget and build an itemised estimate from quantities and rates. Add GST if applicable, then print or save as PDF. |
| Site operations | Log daily progress, attach site photos, record attendance and [track materials](./office/operations.js) received and issued. |
| Procurement and billing | Track suppliers, purchase orders, expenses and invoices. Record payments and export project figures to CSV. |
| PDF Studio | Merge files, extract page ranges, rotate pages and add text stamps directly in the browser. |

## How the monthly report works

The [project cost and cash report](./office/business.js) groups billing by invoice date and collections by payment date. Here’s how a single **₹75,000** invoice issued on 28 March and paid on 4 April appears in the report.

| Reporting month | Amount billed | Cash collected |
| --- | ---: | ---: |
| March | ₹75,000 | ₹0 |
| April | ₹0 | ₹75,000 |

**Outstanding** shows the current total of unpaid invoices across all months. Once the team records the payment, this invoice drops out of that total. The report also lists expenses, estimated wages and purchase orders separately.

## Architecture

I built both front ends with **HTML, CSS and vanilla JavaScript**. Two Cloudflare Pages projects deploy from `main`. The public site uses the repository root. The `hari-om-office-tools` project serves [`office/`](./office/) at `tools.hariomconstruction.in`. `office.hariomconstruction.in` remains reserved for Nextcloud.

| Component | Implementation |
| --- | --- |
| [Public site](./site.js) | Handles mobile navigation and WhatsApp forms. The [theme switcher](./theme.js) remembers the visitor’s preference. |
| [Office sync](./office/sync.js) | Saves changes in browser storage, queues updates by section and retries interrupted syncs. |
| [Office API](./office/functions/api/) | Cloudflare Pages Functions verify the user’s Cloudflare Access identity and store records and site photos in [D1](./office/migrations/0001_office.sql). |
| [PDF Studio](./office/pdf.js) | Loads `pdf-lib` on demand and processes selected PDFs on the device. |
| [Reminder Worker](./office-reminder-worker/worker.js) | Checks deadlines daily at **9:00 am IST** and records successful deliveries in D1 to prevent repeat digests. |

The Worker combines upcoming and overdue tasks, deliveries, invoice payments, equipment servicing and compliance renewals into one digest. Delivery requires at least one item, an enabled channel and the corresponding email or WhatsApp credentials.

## Run locally

Both front ends run without a build step or package installation.

```sh
git clone https://github.com/Dhruv-Anaylst/Hari_Om_Construction.git
cd Hari_Om_Construction
```

- **Website** — Open `index.html` in a browser. Try the mobile menu, switch themes or preview an enquiry in WhatsApp.
- **Office** — Open `office/index.html` directly for a local preview. Create a sample project, add an estimate and check the GST total in print preview.

Local office records stay in the browser. Cloud sync and photo uploads require the office API, Cloudflare Access and the [D1 database binding](./office/wrangler.toml). The reminder Worker requires a separate deployment.

## Credits

Developed and maintained by **[Dhruv Agnihotri](https://github.com/Dhruv-Anaylst)** with **Hari Om Projects**.

The [gallery](./gallery.html) illustrates pipeline work with stock photographs by Sergei Starostin and Asep Fajar Sasmita, licensed through Pexels.

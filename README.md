---
title: E-Commerce Inventory Crisis Agent
emoji: 🛒
colorFrom: red
colorTo: red
sdk: gradio
sdk_version: 5.9.1
app_file: app.py
pinned: false
license: mit
short_description: AI inventory crisis detection and automated purchase orders
python_version: "3.10"
---

# 🛒 E-Commerce Inventory Crisis Agent

An AI-powered inventory monitoring agent that detects stockout crises before they kill your sales — and automatically triggers purchase orders, Slack alerts, and customer waitlist emails.

Built with **n8n** for workflow automation and **GPT-4o-mini** for intelligent crisis scoring.

---

## What It Does

- Monitors Shopify/WooCommerce stock levels every hour
- Detects low inventory on fast-moving SKUs by cross-checking sales velocity and active ad spend
- Auto-drafts purchase orders and emails them directly to suppliers
- Posts restock alerts to Slack (#inventory-ops)
- Emails waitlisted customers the moment a product is back in stock

---

## Crisis Thresholds

| Level | Days Remaining | Action |
|-------|---------------|--------|
| 🚨 CRITICAL | < 1 day | PO drafted + Slack alert + ad pause recommended |
| ⚠️ HIGH | < 3 days | PO drafted + Slack alert |
| 🔶 MEDIUM | < 7 days | Slack alert only |
| ✅ OK | ≥ 7 days | Logged, no action |

---

## n8n Workflow Architecture

```mermaid
flowchart TD
    A[Schedule Trigger - Every 1 Hour] --> B[Fetch Inventory - Shopify API]
    B --> C[Detect Crisis - Code Node]
    C --> D{Crisis Detected?}

    D -- YES --> E[AI Agent - Generate PO and Alerts]
    E --> F[Post Slack Alert]
    F --> G[Email Purchase Order to Supplier]
    G --> H[Email Waitlist Customers]

    D -- NO --> I[Log All Clear]
```

---

## n8n Workflow Link

> 🔗 **[Live n8n Workflow](https://aravind5.app.n8n.cloud/workflow/wJE8jMWMsMCRZ2Ga)**

---

## App Tabs

### 🛒 Tab 1 — Live Demo
Five pre-computed real-world scenarios demonstrating the agent's output with no API key required:

| Product | Stock | Daily Sales | Ad Spend | Crisis Level |
|---------|-------|-------------|----------|--------------|
| Nike Air Max 2024 | 8 units | 45/day | $2,400/day | 🚨 CRITICAL |
| Levi's 501 Jeans (Size 32) | 23 units | 12/day | $800/day | ⚠️ HIGH |
| Sony WH-1000XM5 | 156 units | 8/day | $450/day | ✅ LOW |
| Dyson V15 Vacuum | 3 units | 6/day | $1,200/day | 🚨 CRITICAL |
| Organic Coffee Beans 1kg | 340 units | 22/day | $300/day | ✅ OK |

### 📦 Tab 2 — Analyze Inventory
Enter your own SKU data and OpenAI API key for a live GPT-4o-mini crisis assessment. Returns:
- Crisis level classification
- Days until stockout + estimated stockout date
- Recommended purchase order quantity and cost
- Auto-generated supplier email draft
- Slack alert message
- Waitlist customer email

### ⚙️ Tab 3 — How It Works
Step-by-step explanation of the n8n workflow with the full tech stack.

---

## Setup for Hugging Face Spaces

### Secrets (HF Space Settings → Variables and Secrets)

| Secret Name | Description | Required |
|-------------|-------------|----------|
| `OPENAI_API_KEY` | Your OpenAI API key (sk-...) | Optional — users can enter in UI |

To pre-fill the API key server-side, add this to `app.py`:

```python
import os
api_key = os.getenv("OPENAI_API_KEY", "")
```

Then set the default value of `api_key_input` to `api_key`.

### Local Development

```bash
git clone https://huggingface.co/spaces/Darkweb007/inventory-crisis-agent
cd inventory-crisis-agent
pip install -r requirements.txt
python app.py
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Workflow Automation | n8n Cloud |
| AI Scoring | GPT-4o-mini (OpenAI) |
| E-Commerce Data | Shopify API / WooCommerce REST API |
| Team Alerts | Slack API |
| Email Delivery | Gmail Node / SMTP |
| Ad Spend Data | Google Ads API / Meta Ads API |
| UI Framework | Gradio 5.9.1 |
| Hosting | Hugging Face Spaces |

---

## License

MIT — free to use, modify, and deploy.

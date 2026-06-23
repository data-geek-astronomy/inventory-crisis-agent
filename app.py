import gradio as gr
import json
import os
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# Pre-computed Demo Scenarios (Tab 1 — no API key required)
# ---------------------------------------------------------------------------

SCENARIOS = [
    {
        "product": "Nike Air Max 2024",
        "stock": 8,
        "daily_sales": 45,
        "ad_spend": 2400,
        "days_remaining": round(8 / 45, 2),
        "crisis_level": "CRITICAL",
        "po_qty": 500,
        "po_cost": 7500.00,
        "supplier": "NikeDirect Wholesale",
        "actions": ["Purchase order drafted for 500 units", "Slack alert posted to #inventory-ops", "Ad spend pause recommended"],
        "slack_message": ":rotating_light: *CRITICAL STOCK ALERT* — Nike Air Max 2024 has only 8 units left (~0.17 days of stock). PO for 500 units sent to NikeDirect Wholesale. Consider pausing $2,400/day ad campaign immediately.",
        "waitlist_triggered": False,
    },
    {
        "product": "Levi's 501 Jeans (Size 32)",
        "stock": 23,
        "daily_sales": 12,
        "ad_spend": 800,
        "days_remaining": round(23 / 12, 2),
        "crisis_level": "HIGH",
        "po_qty": 200,
        "po_cost": 3000.00,
        "supplier": "Levi Strauss & Co. B2B",
        "actions": ["Purchase order drafted for 200 units", "Slack alert posted to #inventory-ops"],
        "slack_message": ":warning: *HIGH STOCK ALERT* — Levi's 501 Jeans (Size 32) has 23 units (~1.9 days). PO for 200 units sent to Levi Strauss & Co. B2B.",
        "waitlist_triggered": False,
    },
    {
        "product": "Sony WH-1000XM5 Headphones",
        "stock": 156,
        "daily_sales": 8,
        "ad_spend": 450,
        "days_remaining": round(156 / 8, 2),
        "crisis_level": "LOW",
        "po_qty": 0,
        "po_cost": 0,
        "supplier": "N/A",
        "actions": ["No action needed — stock healthy"],
        "slack_message": ":white_check_mark: Sony WH-1000XM5 Headphones — 156 units (~19.5 days). No action required.",
        "waitlist_triggered": False,
    },
    {
        "product": "Dyson V15 Vacuum",
        "stock": 3,
        "daily_sales": 6,
        "ad_spend": 1200,
        "days_remaining": round(3 / 6, 2),
        "crisis_level": "CRITICAL",
        "po_qty": 150,
        "po_cost": 2250.00,
        "supplier": "Dyson Trade Portal",
        "actions": ["Purchase order drafted for 150 units", "Slack alert posted to #inventory-ops", "Waitlist email triggered for 38 customers"],
        "slack_message": ":rotating_light: *CRITICAL STOCK ALERT* — Dyson V15 Vacuum has only 3 units (~0.5 days). PO for 150 units sent to Dyson Trade Portal. Waitlist email sent to 38 customers.",
        "waitlist_triggered": True,
    },
    {
        "product": "Organic Coffee Beans 1kg",
        "stock": 340,
        "daily_sales": 22,
        "ad_spend": 300,
        "days_remaining": round(340 / 22, 2),
        "crisis_level": "OK",
        "po_qty": 0,
        "po_cost": 0,
        "supplier": "N/A",
        "actions": ["No action needed — stock healthy"],
        "slack_message": ":white_check_mark: Organic Coffee Beans 1kg — 340 units (~15.4 days). No action required.",
        "waitlist_triggered": False,
    },
]

# ---------------------------------------------------------------------------
# Color helpers
# ---------------------------------------------------------------------------

CRISIS_STYLES = {
    "CRITICAL": {
        "bg": "rgba(239,68,68,0.18)",
        "badge_bg": "rgba(239,68,68,0.35)",
        "text": "#fca5a5",
        "border": "rgba(239,68,68,0.5)",
        "label": "🚨 CRITICAL",
    },
    "HIGH": {
        "bg": "rgba(249,115,22,0.15)",
        "badge_bg": "rgba(249,115,22,0.30)",
        "text": "#fdba74",
        "border": "rgba(249,115,22,0.5)",
        "label": "⚠️ HIGH",
    },
    "MEDIUM": {
        "bg": "rgba(234,179,8,0.15)",
        "badge_bg": "rgba(234,179,8,0.28)",
        "text": "#fde047",
        "border": "rgba(234,179,8,0.5)",
        "label": "🔶 MEDIUM",
    },
    "LOW": {
        "bg": "rgba(34,197,94,0.15)",
        "badge_bg": "rgba(34,197,94,0.25)",
        "text": "#86efac",
        "border": "rgba(34,197,94,0.45)",
        "label": "✅ LOW",
    },
    "OK": {
        "bg": "rgba(34,197,94,0.15)",
        "badge_bg": "rgba(34,197,94,0.25)",
        "text": "#86efac",
        "border": "rgba(34,197,94,0.45)",
        "label": "✅ OK",
    },
}


def get_crisis_level(days_remaining: float) -> str:
    if days_remaining < 1:
        return "CRITICAL"
    elif days_remaining < 3:
        return "HIGH"
    elif days_remaining < 7:
        return "MEDIUM"
    else:
        return "OK"


# ---------------------------------------------------------------------------
# render_result() — shared HTML renderer for both tabs
# ---------------------------------------------------------------------------

def render_result(data: dict, product_name: str) -> str:
    crisis_level = data.get("crisis_level", "OK")
    style = CRISIS_STYLES.get(crisis_level, CRISIS_STYLES["OK"])

    days_remaining = data.get("days_remaining", 0)
    po_qty = data.get("recommended_po_qty", 0) or data.get("po_qty", 0)
    po_cost = data.get("estimated_po_cost", 0) or data.get("po_cost", 0)
    supplier = data.get("supplier", data.get("supplier_email_subject", "N/A"))
    stockout_date = data.get("stockout_date", "N/A")
    action_items = data.get("action_items", data.get("actions", []))
    supplier_subject = data.get("supplier_email_subject", "")
    supplier_body = data.get("supplier_email_body", "")
    slack_message = data.get("slack_message", "")
    waitlist_email = data.get("waitlist_email", "")

    # Metrics from raw data (Tab 2 passes them in data too)
    stock = data.get("stock", data.get("current_stock", "—"))
    daily_sales = data.get("daily_sales", data.get("daily_sales_rate", "—"))
    ad_spend = data.get("ad_spend", data.get("ad_spend_per_day", "—"))

    actions_html = "".join(
        f'<li style="color:#e2e8f0;margin:4px 0;padding-left:8px;">• {a}</li>'
        for a in action_items
    )

    po_section = ""
    if po_qty and po_qty > 0:
        po_section = f"""
        <div style="background:rgba(99,102,241,0.15);border:1px solid rgba(99,102,241,0.4);border-radius:10px;padding:16px;margin-top:14px;">
          <div style="color:#a5b4fc;font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:1px;margin-bottom:10px;">📋 Purchase Order Draft</div>
          <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;">
            <div style="background:rgba(99,102,241,0.12);border-radius:8px;padding:10px;text-align:center;">
              <div style="color:#c7d2fe;font-size:11px;margin-bottom:4px;">QTY ORDERED</div>
              <div style="color:#e2e8f0;font-size:20px;font-weight:700;">{po_qty:,}</div>
            </div>
            <div style="background:rgba(99,102,241,0.12);border-radius:8px;padding:10px;text-align:center;">
              <div style="color:#c7d2fe;font-size:11px;margin-bottom:4px;">EST. COST</div>
              <div style="color:#e2e8f0;font-size:20px;font-weight:700;">${po_cost:,.2f}</div>
            </div>
            <div style="background:rgba(99,102,241,0.12);border-radius:8px;padding:10px;text-align:center;">
              <div style="color:#c7d2fe;font-size:11px;margin-bottom:4px;">SUPPLIER</div>
              <div style="color:#e2e8f0;font-size:13px;font-weight:600;">{supplier}</div>
            </div>
          </div>
        </div>
        """

    supplier_email_section = ""
    if supplier_subject and supplier_body:
        supplier_email_section = f"""
        <div style="background:rgba(14,165,233,0.12);border:1px solid rgba(14,165,233,0.35);border-radius:10px;padding:16px;margin-top:14px;">
          <div style="color:#7dd3fc;font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;">📧 Supplier Email Draft</div>
          <div style="color:#bae6fd;font-size:12px;font-weight:600;margin-bottom:4px;">Subject: {supplier_subject}</div>
          <div style="color:#e2e8f0;font-size:13px;line-height:1.6;white-space:pre-wrap;background:rgba(0,0,0,0.2);border-radius:6px;padding:10px;">{supplier_body}</div>
        </div>
        """

    slack_section = ""
    if slack_message:
        slack_section = f"""
        <div style="background:rgba(74,144,226,0.12);border:1px solid rgba(74,144,226,0.35);border-radius:10px;padding:16px;margin-top:14px;">
          <div style="color:#93c5fd;font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;"># Slack Alert Message</div>
          <div style="color:#e2e8f0;font-size:13px;line-height:1.6;background:rgba(0,0,0,0.2);border-radius:6px;padding:10px;font-family:monospace;">{slack_message}</div>
        </div>
        """

    waitlist_section = ""
    if waitlist_email:
        waitlist_section = f"""
        <div style="background:rgba(168,85,247,0.12);border:1px solid rgba(168,85,247,0.35);border-radius:10px;padding:16px;margin-top:14px;">
          <div style="color:#d8b4fe;font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;">📬 Waitlist Customer Email</div>
          <div style="color:#e2e8f0;font-size:13px;line-height:1.6;white-space:pre-wrap;background:rgba(0,0,0,0.2);border-radius:6px;padding:10px;">{waitlist_email}</div>
        </div>
        """

    stockout_display = stockout_date if stockout_date != "N/A" else "—"

    return f"""
    <div style="background:rgba(15,23,42,0.6);border:1px solid {style['border']};border-radius:14px;padding:20px;margin:8px 0;font-family:'Inter',sans-serif;">

      <!-- Header -->
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:16px;flex-wrap:wrap;gap:8px;">
        <div style="color:#f1f5f9;font-size:18px;font-weight:700;">{product_name}</div>
        <div style="background:{style['badge_bg']};color:{style['text']};border:1px solid {style['border']};border-radius:20px;padding:5px 14px;font-size:13px;font-weight:700;letter-spacing:0.5px;">
          {style['label']}
        </div>
      </div>

      <!-- Metrics Grid -->
      <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:14px;">
        <div style="background:rgba(255,255,255,0.06);border-radius:10px;padding:12px;text-align:center;">
          <div style="color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">Current Stock</div>
          <div style="color:#e2e8f0;font-size:22px;font-weight:700;">{stock}</div>
          <div style="color:#64748b;font-size:10px;">units</div>
        </div>
        <div style="background:rgba(255,255,255,0.06);border-radius:10px;padding:12px;text-align:center;">
          <div style="color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">Daily Sales</div>
          <div style="color:#e2e8f0;font-size:22px;font-weight:700;">{daily_sales}</div>
          <div style="color:#64748b;font-size:10px;">units/day</div>
        </div>
        <div style="background:{style['bg']};border:1px solid {style['border']};border-radius:10px;padding:12px;text-align:center;">
          <div style="color:{style['text']};font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">Days Remaining</div>
          <div style="color:{style['text']};font-size:22px;font-weight:700;">{days_remaining}</div>
          <div style="color:{style['text']};font-size:10px;opacity:0.8;">days</div>
        </div>
        <div style="background:rgba(255,255,255,0.06);border-radius:10px;padding:12px;text-align:center;">
          <div style="color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">Ad Spend</div>
          <div style="color:#e2e8f0;font-size:22px;font-weight:700;">${ad_spend if isinstance(ad_spend, str) else f'{ad_spend:,}'}</div>
          <div style="color:#64748b;font-size:10px;">/day</div>
        </div>
      </div>

      <!-- Stockout Date -->
      <div style="background:rgba(255,255,255,0.04);border-radius:8px;padding:10px 14px;margin-bottom:14px;display:flex;align-items:center;gap:8px;">
        <span style="color:#94a3b8;font-size:13px;">📅 Estimated Stockout Date:</span>
        <span style="color:{style['text']};font-weight:700;font-size:13px;">{stockout_display}</span>
      </div>

      <!-- Action Items -->
      <div style="background:rgba(255,255,255,0.05);border-radius:10px;padding:14px;margin-bottom:4px;">
        <div style="color:#cbd5e1;font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;">⚡ Actions Taken</div>
        <ul style="margin:0;padding:0;list-style:none;">
          {actions_html}
        </ul>
      </div>

      {po_section}
      {supplier_email_section}
      {slack_section}
      {waitlist_section}

    </div>
    """


# ---------------------------------------------------------------------------
# Tab 1: Pre-compute all scenario cards
# ---------------------------------------------------------------------------

def build_scenario_card(s: dict) -> str:
    """Build a single scenario card with pre-computed data."""
    data = {
        "crisis_level": s["crisis_level"],
        "days_remaining": s["days_remaining"],
        "po_qty": s["po_qty"],
        "po_cost": s["po_cost"],
        "supplier": s["supplier"],
        "stockout_date": (datetime.today() + timedelta(days=s["days_remaining"])).strftime("%Y-%m-%d"),
        "action_items": s["actions"],
        "slack_message": s["slack_message"],
        "supplier_email_subject": (
            f"Urgent Restock Request — {s['product']} ({s['po_qty']} units)"
            if s["po_qty"] > 0 else ""
        ),
        "supplier_email_body": (
            f"Dear {s['supplier']} Team,\n\nWe require an urgent restock of {s['po_qty']} units of {s['product']}.\n"
            f"Current stock: {s['stock']} units | Daily velocity: {s['daily_sales']} units/day\n"
            f"Estimated days until stockout: {s['days_remaining']}\n\n"
            f"Please confirm availability and earliest ship date.\n\nBest regards,\nInventory Management System"
            if s["po_qty"] > 0 else ""
        ),
        "waitlist_email": (
            f"Subject: Great news — {s['product']} is back in stock!\n\n"
            f"Hi [Customer Name],\n\nYou're on our waitlist for {s['product']}. "
            f"We've just restocked {s['po_qty']} units and your order is ready to ship!\n\n"
            f"Click here to complete your purchase: [SHOP LINK]\n\nThanks for your patience!"
            if s.get("waitlist_triggered") else ""
        ),
        "stock": s["stock"],
        "daily_sales": s["daily_sales"],
        "ad_spend": s["ad_spend"],
        "recommended_po_qty": s["po_qty"],
        "estimated_po_cost": s["po_cost"],
    }
    return render_result(data, s["product"])


ALL_SCENARIO_CARDS = "".join(build_scenario_card(s) for s in SCENARIOS)

DEMO_HTML = f"""
<div style="font-family:'Inter',sans-serif;padding:4px 0;">
  <div style="background:rgba(251,146,60,0.12);border:1px solid rgba(251,146,60,0.35);border-radius:12px;padding:14px 18px;margin-bottom:20px;display:flex;align-items:center;gap:10px;">
    <span style="font-size:20px;">🤖</span>
    <div>
      <div style="color:#fed7aa;font-weight:700;font-size:14px;">Live Agent Simulation — No API Key Required</div>
      <div style="color:#fdba74;font-size:12px;margin-top:2px;">These 5 scenarios are pre-computed, showing exactly what the n8n agent would output in real-time.</div>
    </div>
  </div>
  {ALL_SCENARIO_CARDS}
</div>
"""


# ---------------------------------------------------------------------------
# Tab 2: Live OpenAI Analysis
# ---------------------------------------------------------------------------

def analyze_inventory(
    product_name: str,
    current_stock: float,
    daily_sales_rate: float,
    ad_spend_per_day: float,
    supplier_email: str,
    waitlist_count: int,
    api_key: str,
) -> str:
    if not api_key or not api_key.strip():
        return """
        <div style="background:rgba(239,68,68,0.15);border:1px solid rgba(239,68,68,0.4);border-radius:10px;padding:16px;color:#fca5a5;font-family:'Inter',sans-serif;">
          ⚠️ Please enter your OpenAI API key to use live analysis.
        </div>
        """

    if not product_name or not product_name.strip():
        return """
        <div style="background:rgba(239,68,68,0.15);border:1px solid rgba(239,68,68,0.4);border-radius:10px;padding:16px;color:#fca5a5;font-family:'Inter',sans-serif;">
          ⚠️ Please enter a product name.
        </div>
        """

    try:
        from openai import OpenAI
    except ImportError:
        return """
        <div style="background:rgba(239,68,68,0.15);border:1px solid rgba(239,68,68,0.4);border-radius:10px;padding:16px;color:#fca5a5;font-family:'Inter',sans-serif;">
          ⚠️ openai package not installed. Run: pip install openai
        </div>
        """

    today = datetime.today().strftime("%Y-%m-%d")

    prompt = f"""You are an e-commerce inventory management AI. Analyze this SKU and return ONLY valid JSON:
{{
  "crisis_level": "CRITICAL|HIGH|MEDIUM|OK",
  "days_remaining": <float>,
  "recommended_po_qty": <int>,
  "estimated_po_cost": <float assuming $15 avg unit cost>,
  "stockout_date": "YYYY-MM-DD",
  "action_items": ["action 1", "action 2"],
  "supplier_email_subject": "...",
  "supplier_email_body": "...",
  "slack_message": "...",
  "waitlist_email": "..."
}}

Product: {product_name}
Current Stock: {current_stock} units
Daily Sales Rate: {daily_sales_rate} units/day
Active Ad Spend: ${ad_spend_per_day}/day
Supplier Email: {supplier_email if supplier_email else "supplier@example.com"}
Waitlist Customers: {waitlist_count}
Today's Date: {today}

Crisis thresholds:
- CRITICAL: days_remaining < 1
- HIGH: days_remaining < 3
- MEDIUM: days_remaining < 7
- OK: days_remaining >= 7

Set recommended_po_qty to 0 if crisis_level is OK or LOW.
Return ONLY the JSON object, no markdown fences."""

    try:
        client = OpenAI(api_key=api_key.strip())
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=800,
        )
        raw = response.choices[0].message.content.strip()
        # Strip markdown fences if model ignored instruction
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        data = json.loads(raw)
        # Inject raw inputs for the metrics grid
        data["stock"] = int(current_stock)
        data["daily_sales"] = daily_sales_rate
        data["ad_spend"] = ad_spend_per_day
        return render_result(data, product_name)
    except json.JSONDecodeError as e:
        return f"""
        <div style="background:rgba(239,68,68,0.15);border:1px solid rgba(239,68,68,0.4);border-radius:10px;padding:16px;color:#fca5a5;font-family:'Inter',sans-serif;">
          ⚠️ Failed to parse AI response as JSON: {str(e)}
        </div>
        """
    except Exception as e:
        return f"""
        <div style="background:rgba(239,68,68,0.15);border:1px solid rgba(239,68,68,0.4);border-radius:10px;padding:16px;color:#fca5a5;font-family:'Inter',sans-serif;">
          ⚠️ Error calling OpenAI: {str(e)}
        </div>
        """


# ---------------------------------------------------------------------------
# Tab 3: How It Works — static HTML
# ---------------------------------------------------------------------------

HOW_IT_WORKS_HTML = """
<div style="font-family:'Inter',sans-serif;color:#e2e8f0;padding:4px 0;max-width:860px;">

  <!-- Title -->
  <div style="margin-bottom:24px;">
    <h2 style="color:#fed7aa;font-size:22px;font-weight:800;margin:0 0 6px 0;">⚙️ How the n8n Inventory Crisis Agent Works</h2>
    <p style="color:#94a3b8;font-size:14px;margin:0;">Fully automated, hourly inventory monitoring with AI-powered decision-making.</p>
  </div>

  <!-- Workflow Steps -->
  <div style="display:flex;flex-direction:column;gap:14px;margin-bottom:28px;">

    <div style="background:rgba(251,146,60,0.12);border:1px solid rgba(251,146,60,0.3);border-radius:12px;padding:16px;display:flex;gap:14px;align-items:flex-start;">
      <div style="background:rgba(251,146,60,0.25);border-radius:8px;padding:8px 12px;font-size:20px;flex-shrink:0;">1</div>
      <div>
        <div style="color:#fed7aa;font-weight:700;font-size:14px;margin-bottom:4px;">⏰ Cron Trigger — Every Hour</div>
        <div style="color:#e2e8f0;font-size:13px;line-height:1.6;">n8n Schedule Trigger fires every 60 minutes, kicking off the full inventory scan pipeline automatically.</div>
      </div>
    </div>

    <div style="background:rgba(99,102,241,0.12);border:1px solid rgba(99,102,241,0.3);border-radius:12px;padding:16px;display:flex;gap:14px;align-items:flex-start;">
      <div style="background:rgba(99,102,241,0.25);border-radius:8px;padding:8px 12px;font-size:20px;flex-shrink:0;">2</div>
      <div>
        <div style="color:#a5b4fc;font-weight:700;font-size:14px;margin-bottom:4px;">🛒 Fetch Stock Levels (Shopify/WooCommerce)</div>
        <div style="color:#e2e8f0;font-size:13px;line-height:1.6;">HTTP Request nodes pull current inventory counts, daily sales velocity, and active ad spend from your e-commerce platform API and Google Ads/Meta Ads.</div>
      </div>
    </div>

    <div style="background:rgba(14,165,233,0.12);border:1px solid rgba(14,165,233,0.3);border-radius:12px;padding:16px;display:flex;gap:14px;align-items:flex-start;">
      <div style="background:rgba(14,165,233,0.25);border-radius:8px;padding:8px 12px;font-size:20px;flex-shrink:0;">3</div>
      <div>
        <div style="color:#7dd3fc;font-weight:700;font-size:14px;margin-bottom:4px;">🧠 AI Crisis Assessment (GPT-4o-mini)</div>
        <div style="color:#e2e8f0;font-size:13px;line-height:1.6;">Each SKU is analyzed by GPT-4o-mini to calculate days remaining, classify crisis level (CRITICAL/HIGH/MEDIUM/OK), and generate purchase order quantities with cost estimates.</div>
      </div>
    </div>

    <div style="background:rgba(239,68,68,0.12);border:1px solid rgba(239,68,68,0.3);border-radius:12px;padding:16px;display:flex;gap:14px;align-items:flex-start;">
      <div style="background:rgba(239,68,68,0.25);border-radius:8px;padding:8px 12px;font-size:20px;flex-shrink:0;">4</div>
      <div>
        <div style="color:#fca5a5;font-weight:700;font-size:14px;margin-bottom:4px;">🔀 IF Node — Route by Crisis Level</div>
        <div style="color:#e2e8f0;font-size:13px;line-height:1.6;">An IF node branches workflow execution: CRITICAL/HIGH SKUs trigger purchase orders + Slack alerts. MEDIUM SKUs trigger Slack alerts only. OK SKUs are logged and skipped.</div>
      </div>
    </div>

    <div style="background:rgba(168,85,247,0.12);border:1px solid rgba(168,85,247,0.3);border-radius:12px;padding:16px;display:flex;gap:14px;align-items:flex-start;">
      <div style="background:rgba(168,85,247,0.25);border-radius:8px;padding:8px 12px;font-size:20px;flex-shrink:0;">5</div>
      <div>
        <div style="color:#d8b4fe;font-weight:700;font-size:14px;margin-bottom:4px;">📋 Auto-Draft Purchase Orders → Email Supplier</div>
        <div style="color:#e2e8f0;font-size:13px;line-height:1.6;">Gmail node sends AI-generated purchase order emails directly to suppliers with unit quantities, estimated costs, and urgency context. No human in the loop required.</div>
      </div>
    </div>

    <div style="background:rgba(34,197,94,0.12);border:1px solid rgba(34,197,94,0.3);border-radius:12px;padding:16px;display:flex;gap:14px;align-items:flex-start;">
      <div style="background:rgba(34,197,94,0.25);border-radius:8px;padding:8px 12px;font-size:20px;flex-shrink:0;">6</div>
      <div>
        <div style="color:#86efac;font-weight:700;font-size:14px;margin-bottom:4px;"># Post Slack Restock Alerts</div>
        <div style="color:#e2e8f0;font-size:13px;line-height:1.6;">Slack node posts formatted alerts to #inventory-ops with product name, stock level, days remaining, and PO status. Team is always informed in real time.</div>
      </div>
    </div>

    <div style="background:rgba(245,158,11,0.12);border:1px solid rgba(245,158,11,0.3);border-radius:12px;padding:16px;display:flex;gap:14px;align-items:flex-start;">
      <div style="background:rgba(245,158,11,0.25);border-radius:8px;padding:8px 12px;font-size:20px;flex-shrink:0;">7</div>
      <div>
        <div style="color:#fde047;font-weight:700;font-size:14px;margin-bottom:4px;">📬 Email Waitlist Customers on Restock</div>
        <div style="color:#e2e8f0;font-size:13px;line-height:1.6;">When stock is replenished, the agent detects the change and automatically emails all waitlisted customers with a personalized restock notification and purchase link.</div>
      </div>
    </div>

  </div>

  <!-- n8n Workflow Link -->
  <div style="background:rgba(251,146,60,0.14);border:1px solid rgba(251,146,60,0.4);border-radius:12px;padding:16px;margin-bottom:24px;">
    <div style="color:#fed7aa;font-weight:700;font-size:14px;margin-bottom:6px;">🔗 n8n Workflow</div>
    <div style="color:#e2e8f0;font-size:13px;margin-bottom:8px;">Import or view the live workflow in n8n Cloud:</div>
    <code style="background:rgba(0,0,0,0.3);color:#fdba74;padding:6px 12px;border-radius:6px;font-size:12px;display:block;word-break:break-all;">
      https://aravind5.app.n8n.cloud/workflow/INVENTORY_WORKFLOW_ID
    </code>
  </div>

  <!-- Tech Stack -->
  <div style="background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.1);border-radius:12px;padding:16px;">
    <div style="color:#e2e8f0;font-weight:700;font-size:14px;margin-bottom:12px;">🧱 Tech Stack</div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
      <div style="color:#94a3b8;font-size:13px;">• <span style="color:#e2e8f0;">n8n Cloud</span> — Workflow automation</div>
      <div style="color:#94a3b8;font-size:13px;">• <span style="color:#e2e8f0;">GPT-4o-mini</span> — AI crisis scoring</div>
      <div style="color:#94a3b8;font-size:13px;">• <span style="color:#e2e8f0;">Shopify / WooCommerce API</span> — Stock data</div>
      <div style="color:#94a3b8;font-size:13px;">• <span style="color:#e2e8f0;">Slack API</span> — Team alerts</div>
      <div style="color:#94a3b8;font-size:13px;">• <span style="color:#e2e8f0;">Gmail / SMTP</span> — Supplier + waitlist emails</div>
      <div style="color:#94a3b8;font-size:13px;">• <span style="color:#e2e8f0;">Google Ads / Meta Ads API</span> — Ad spend data</div>
    </div>
  </div>

</div>
"""


# ---------------------------------------------------------------------------
# Gradio UI
# ---------------------------------------------------------------------------

with gr.Blocks(
    theme=gr.themes.Soft(primary_hue="orange", secondary_hue="red"),
    title="E-Commerce Inventory Crisis Agent",
    css="""
    .gradio-container { max-width: 900px !important; margin: 0 auto; }
    .tab-nav button { font-size: 14px !important; font-weight: 600 !important; }
    footer { display: none !important; }
    """,
) as demo:

    gr.HTML("""
    <div style="text-align:center;padding:24px 16px 16px;font-family:'Inter',sans-serif;">
      <div style="font-size:42px;margin-bottom:8px;">🛒</div>
      <h1 style="color:#fed7aa;font-size:26px;font-weight:800;margin:0 0 6px 0;">
        E-Commerce Inventory Crisis Agent
      </h1>
      <p style="color:#94a3b8;font-size:14px;margin:0 0 16px 0;">
        Powered by n8n + GPT-4o-mini · Detects stockouts before they kill your sales
      </p>
      <div style="display:flex;justify-content:center;gap:10px;flex-wrap:wrap;">
        <span style="background:rgba(239,68,68,0.18);color:#fca5a5;border:1px solid rgba(239,68,68,0.4);border-radius:20px;padding:4px 12px;font-size:12px;font-weight:600;">🚨 CRITICAL &lt;1 day</span>
        <span style="background:rgba(249,115,22,0.15);color:#fdba74;border:1px solid rgba(249,115,22,0.4);border-radius:20px;padding:4px 12px;font-size:12px;font-weight:600;">⚠️ HIGH &lt;3 days</span>
        <span style="background:rgba(234,179,8,0.15);color:#fde047;border:1px solid rgba(234,179,8,0.4);border-radius:20px;padding:4px 12px;font-size:12px;font-weight:600;">🔶 MEDIUM &lt;7 days</span>
        <span style="background:rgba(34,197,94,0.15);color:#86efac;border:1px solid rgba(34,197,94,0.4);border-radius:20px;padding:4px 12px;font-size:12px;font-weight:600;">✅ OK ≥7 days</span>
      </div>
    </div>
    """)

    with gr.Tabs():

        # ------------------------------------------------------------------ Tab 1
        with gr.TabItem("🛒 Live Demo"):
            gr.HTML(DEMO_HTML)

        # ------------------------------------------------------------------ Tab 2
        with gr.TabItem("📦 Analyze Inventory"):
            gr.HTML("""
            <div style="background:rgba(99,102,241,0.12);border:1px solid rgba(99,102,241,0.35);border-radius:10px;padding:14px 16px;margin-bottom:16px;font-family:'Inter',sans-serif;">
              <div style="color:#a5b4fc;font-weight:700;font-size:14px;margin-bottom:4px;">📦 Live Inventory Analysis</div>
              <div style="color:#c7d2fe;font-size:13px;">Enter your SKU details and OpenAI API key to get an instant crisis assessment with auto-generated purchase orders.</div>
            </div>
            """)

            with gr.Row():
                with gr.Column(scale=2):
                    product_name_input = gr.Textbox(
                        label="Product Name",
                        placeholder="e.g. Nike Air Max 2024 (Size 10)",
                    )
                with gr.Column(scale=1):
                    stock_input = gr.Number(
                        label="Current Stock (units)",
                        value=50,
                        minimum=0,
                    )

            with gr.Row():
                daily_sales_input = gr.Number(
                    label="Daily Sales Rate (units/day)",
                    value=10,
                    minimum=0,
                )
                ad_spend_input = gr.Number(
                    label="Active Ad Spend ($/day)",
                    value=500,
                    minimum=0,
                )

            with gr.Row():
                supplier_email_input = gr.Textbox(
                    label="Supplier Email",
                    placeholder="supplier@example.com",
                )
                waitlist_input = gr.Number(
                    label="Waitlist Customer Count",
                    value=0,
                    minimum=0,
                )

            api_key_input = gr.Textbox(
                label="OpenAI API Key",
                placeholder="sk-...",
                type="password",
            )

            analyze_btn = gr.Button(
                "🔍 Analyze Inventory",
                variant="primary",
                size="lg",
            )

            analysis_output = gr.HTML(label="Crisis Assessment")

            analyze_btn.click(
                fn=analyze_inventory,
                inputs=[
                    product_name_input,
                    stock_input,
                    daily_sales_input,
                    ad_spend_input,
                    supplier_email_input,
                    waitlist_input,
                    api_key_input,
                ],
                outputs=analysis_output,
            )

        # ------------------------------------------------------------------ Tab 3
        with gr.TabItem("⚙️ How It Works"):
            gr.HTML(HOW_IT_WORKS_HTML)

if __name__ == "__main__":
    demo.launch()

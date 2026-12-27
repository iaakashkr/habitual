"""Plain, information-first styling on VALORANT navy in the spirit of vlr.gg, Liquipedia and Stripe's docs:
system fonts, normal case, compact sizes, thin grey rules, one link-blue accent."""

BG = "#0F1923"
PANEL = "#1A242E"
RULE = "#2C3A47"
TEXT = "#ECE8E1"
MUTED = "#9AA3AB"
BLUE = "#FF4655"
RED = "#FF4655"
MAP_BG = BG

CSS = f"""
<style>
html, body, [data-testid="stAppViewContainer"], .stApp {{ background: {BG}; color: {TEXT}; }}
html, body, p, div, span, label, input, li, td, th, button {{
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
#MainMenu, footer, header, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stSidebar"], [data-testid="collapsedControl"] {{ display: none !important; }}
*, *::before, *::after {{ border-radius: 0 !important; }}
div[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"], input, button, [data-testid="stNumberInputContainer"] {{
  border-radius: 0 !important; box-shadow: none !important; }}
.block-container {{ padding: 1rem 2.5rem 2.5rem; max-width: 1360px; }}

.topbar {{ display: flex; justify-content: space-between; align-items: baseline;
          border-bottom: 1px solid {RULE}; padding-bottom: 10px; margin-bottom: 14px; }}
.brand {{ font-weight: 700; font-size: 17px; color: {TEXT}; }}
.brand b {{ color: {BLUE}; }}
.crumbs {{ font-size: 13px; color: {MUTED}; }}

.herowrap {{ display: flex; justify-content: space-between; align-items: flex-end; margin: 6px 0 10px; }}
.eyebrow {{ font-size: 12px; color: {MUTED}; margin-bottom: 2px; }}
.hero {{ font-size: 24px; font-weight: 600; color: {TEXT}; line-height: 1.25; }}
.hero-sub {{ font-size: 14px; color: {MUTED}; }}
.facts {{ display: flex; gap: 28px; }}
.fact {{ text-align: right; }}
.fact .k {{ font-size: 12px; color: {MUTED}; }}
.fact .v {{ font-size: 18px; font-weight: 600; color: {TEXT}; font-variant-numeric: tabular-nums; }}

[data-baseweb="tag"] {{ background: {RULE} !important; color: {TEXT} !important; }}
[data-baseweb="tag"] span, [data-baseweb="tag"] svg {{ color: {TEXT} !important; fill: {TEXT} !important; }}
[data-testid="stWidgetLabel"] p {{ font-size: 12px !important; color: {MUTED} !important; }}

[data-testid="stTab"] p {{ font-size: 14px !important; color: {MUTED}; }}
[data-testid="stTab"][aria-selected="true"] p {{ color: {TEXT} !important; font-weight: 600; }}
[data-testid="stTab"] {{ margin-right: 18px; }}
.react-aria-SelectionIndicator {{ background: {BLUE} !important; height: 2px !important; }}

.section {{ font-size: 15px; font-weight: 600; color: {TEXT}; border-bottom: 1px solid {RULE};
           padding-bottom: 6px; margin: 18px 0 8px; }}

.row {{ display: grid; grid-template-columns: 1fr auto; gap: 2px 16px; padding: 10px 0; border-bottom: 1px solid {RULE}; }}
.row .what {{ font-size: 14px; font-weight: 600; color: {TEXT}; }}
.row .where {{ font-size: 13px; color: {MUTED}; }}
.row .num {{ font-size: 20px; font-weight: 600; color: {TEXT}; text-align: right; grid-row: span 2;
            font-variant-numeric: tabular-nums; }}
.row .num small {{ display: block; font-size: 11px; color: {MUTED}; font-weight: 400; }}
.row .detail {{ grid-column: 1 / -1; font-size: 12px; color: {MUTED}; }}
.row .counter {{ grid-column: 1 / -1; font-size: 13px; color: {TEXT}; }}
.row .counter span {{ color: {MUTED}; margin-right: 4px; }}
.row .counter span::after {{ content: ":"; }}

.stat {{ background: {PANEL}; border: 1px solid {RULE}; padding: 10px 12px; }}
.stat .k {{ font-size: 12px; color: {MUTED}; }}
.stat .v {{ font-size: 22px; font-weight: 600; color: {TEXT}; font-variant-numeric: tabular-nums; }}
.stat .d {{ font-size: 12px; color: {MUTED}; }}

table.t {{ width: 100%; border-collapse: collapse; font-size: 13px; border: 1px solid {RULE} !important; }}
table.t th, table.t td {{ border-left: none !important; border-right: none !important; border-top: none !important; }}
table.t th {{ text-align: left; font-weight: 600; font-size: 12px; color: {TEXT}; background: {PANEL} !important;
             border-bottom: 1px solid {RULE}; padding: 7px 10px; }}
table.t td {{ border-bottom: 1px solid {RULE}; padding: 7px 10px; color: {TEXT}; background: {BG} !important; }}
table.t td.n, table.t th.n {{ text-align: right; font-variant-numeric: tabular-nums; }}

.note {{ font-size: 12px; color: {MUTED}; line-height: 1.5; }}
.prose {{ font-size: 14px; color: {TEXT}; max-width: 820px; line-height: 1.55; }}
.footer {{ border-top: 1px solid {RULE}; margin-top: 28px; padding-top: 10px; font-size: 11px; color: {MUTED}; }}
</style>
"""

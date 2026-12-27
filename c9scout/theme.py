"""Visual language: dark navy, warm off-white, Cloud9 blue, one red for the opponent's threats.
Condensed uppercase display type, square corners, thin rules, lots of space."""

NAVY = "#0F1923"
PANEL = "#16212C"
RULE = "#263340"
CREAM = "#ECE8E1"
MUTED = "#8B97A2"
BLUE = "#00AEEF"
RED = "#FF4655"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700&family=Inter:wght@400;500;600&display=swap');

html, body, [data-testid="stAppViewContainer"], .stApp {{ background: {NAVY}; color: {CREAM}; }}
html, body, p, div, span, label, input, li, td, th {{ font-family: 'Inter', 'Segoe UI', sans-serif; }}
#MainMenu, footer, header, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stSidebar"], [data-testid="collapsedControl"] {{ display: none !important; }}
.block-container {{ padding: 1.4rem 3rem 3rem; max-width: 1480px; }}

/* top bar */
.topbar {{ display: flex; justify-content: space-between; align-items: center;
          border-bottom: 1px solid {RULE}; padding-bottom: 14px; margin-bottom: 18px; }}
.brand {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 700; font-size: 26px;
         letter-spacing: 0.12em; color: {CREAM}; }}
.brand b {{ color: {BLUE}; font-weight: 700; }}
.crumbs {{ font-size: 12px; letter-spacing: 0.14em; text-transform: uppercase; color: {MUTED}; }}

/* hero */
.eyebrow {{ font-size: 12px; letter-spacing: 0.16em; text-transform: uppercase; color: {BLUE}; margin: 6px 0 2px; }}
.herowrap {{ display: flex; justify-content: space-between; align-items: flex-end; margin: 4px 0 18px; }}
.hero {{ font-family: 'Barlow Condensed', sans-serif !important; font-weight: 700; font-size: 58px; line-height: 0.95;
        text-transform: uppercase; letter-spacing: 0.01em; color: {CREAM}; margin: 0; }}
.hero-sub {{ font-family: 'Barlow Condensed', sans-serif; font-size: 22px; letter-spacing: 0.06em;
            text-transform: uppercase; color: {MUTED}; margin: 4px 0 6px; }}
.facts {{ display: flex; gap: 40px; margin: 0; }}
.fact .k {{ font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; color: {MUTED}; }}
.fact {{ text-align: right; }}
.fact .v {{ font-family: 'Barlow Condensed', sans-serif; font-size: 30px; font-weight: 600; color: {CREAM}; line-height: 1.1; }}

/* widgets */
[data-testid="stWidgetLabel"] p {{ font-size: 11px !important; letter-spacing: 0.14em; text-transform: uppercase; color: {MUTED} !important; }}
div[data-baseweb="select"] > div, .stNumberInput input, div[role="combobox"] {{ border-radius: 0 !important; }}
.stRadio [role="radiogroup"] label p {{ font-size: 14px; }}
[data-baseweb="tag"], [data-testid="stMultiSelect"] span[role="option"] {{ background: {RULE} !important; color: {CREAM} !important; border-radius: 0 !important; }}

/* tabs */
.stTabs [data-baseweb="tab-list"] {{ gap: 32px; border-bottom: 1px solid {RULE}; }}
.stTabs [data-baseweb="tab"] {{ padding: 10px 0; background: transparent; }}
[data-testid="stTab"] p {{ font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 19px !important; letter-spacing: 0.1em; text-transform: uppercase; color: {MUTED}; }}
[data-testid="stTab"][aria-selected="true"] p {{ color: {CREAM} !important; }}
[data-testid="stTab"] {{ margin-right: 28px; }}
.react-aria-SelectionIndicator {{ background: {BLUE} !important; height: 2px !important; }}
.stTabs [data-baseweb="tab-highlight"] {{ background: {BLUE}; height: 2px; }}
.stTabs [data-baseweb="tab-border"] {{ display: none; }}

/* section titles */
.section {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 600; font-size: 20px; letter-spacing: 0.1em;
           text-transform: uppercase; color: {CREAM}; border-bottom: 1px solid {RULE}; padding-bottom: 8px; margin: 28px 0 14px; }}

/* tendency rows */
.row {{ display: grid; grid-template-columns: 1fr auto; gap: 4px 16px; padding: 14px 0 14px 14px;
       border-left: 2px solid {RED}; margin-bottom: 14px; background: linear-gradient(90deg, {PANEL}, transparent 70%); }}
.row .what {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 600; font-size: 21px; letter-spacing: 0.04em;
             text-transform: uppercase; color: {CREAM}; }}
.row .where {{ font-size: 13px; color: {MUTED}; }}
.row .num {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 700; font-size: 40px; line-height: 1; color: {CREAM};
            text-align: right; grid-row: span 2; padding-right: 14px; }}
.row .num small {{ display: block; font-size: 11px; font-family: 'Inter'; letter-spacing: 0.12em; color: {MUTED}; font-weight: 500; }}
.row .detail {{ grid-column: 1 / -1; font-size: 12.5px; color: {MUTED}; padding-right: 14px; }}
.row .counter {{ grid-column: 1 / -1; font-size: 13px; color: {CREAM}; padding-right: 14px; opacity: 0.9; }}
.row .counter span {{ color: {BLUE}; font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; margin-right: 6px; }}
.row.op {{ border-left-color: {BLUE}; }}

/* stats */
.stat {{ border-top: 1px solid {RULE}; padding-top: 10px; }}
.stat .k {{ font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; color: {MUTED}; }}
.stat .v {{ font-family: 'Barlow Condensed', sans-serif; font-weight: 700; font-size: 44px; line-height: 1.05; color: {CREAM}; }}
.stat .d {{ font-size: 12.5px; color: {MUTED}; }}

/* tables */
table.t {{ width: 100%; border-collapse: collapse; font-size: 13.5px; border: none !important; }}
table.t th, table.t td {{ border-left: none !important; border-right: none !important; border-top: none !important; background: transparent !important; }}
table.t th {{ text-align: left; font-weight: 500; font-size: 11px; letter-spacing: 0.12em; text-transform: uppercase;
             color: {MUTED}; border-bottom: 1px solid {RULE}; padding: 8px 10px 8px 0; }}
table.t td {{ border-bottom: 1px solid {RULE}; padding: 9px 10px 9px 0; color: {CREAM}; }}
table.t td.n {{ font-variant-numeric: tabular-nums; text-align: right; }}
table.t th.n {{ text-align: right; }}

.note {{ font-size: 12px; color: {MUTED}; line-height: 1.5; }}
.prose {{ font-size: 15px; color: {CREAM}; max-width: 820px; line-height: 1.6; }}
.footer {{ border-top: 1px solid {RULE}; margin-top: 36px; padding-top: 12px; font-size: 11px; color: {MUTED}; }}
</style>
"""

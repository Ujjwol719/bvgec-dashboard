import html
import streamlit as st

# our colours: "alpine sunrise" (spruce night + solar amber)
AMBER = "#F4B23E"
GREEN = "#5FC9A8"
SKY = "#7AA7F0"
CORAL = "#E87A6A"
TEXT = "#EAF0E6"
MUTED = "#A9B8AE"
CARD = "#16271F"
LINE = "#2A3F35"

# one colour per site, used on every chart
COLORS = {"Baymag": AMBER, "I-Place": GREEN, "RCMUC": SKY, "TBT": CORAL}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;600&display=swap');
html, body, [class*="css"], .stMarkdown, p, li { font-family: 'Inter', sans-serif; }
h1, h2, h3 { font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -0.5px; }
h1 { font-size: 2.6rem !important; }
section[data-testid="stSidebar"] { background: linear-gradient(180deg, #13231C 0%, #0E1A16 100%); border-right: 1px solid #2A3F35; }

.brand { padding: 4px 0 14px 0; border-bottom: 1px solid #2A3F35; margin-bottom: 10px; }
.brand .name { font-family: 'Space Grotesk', sans-serif; font-size: 1.45rem; font-weight: 700; color: #EAF0E6; }
.brand .sun { color: #F4B23E; }
.brand .tag { font-size: 0.92rem; color: #A9B8AE; margin-top: 2px; }

.eyebrow { font-size: 0.85rem; font-weight: 600; letter-spacing: 3px; text-transform: uppercase; color: #F4B23E; margin-bottom: -6px; }
.intro { font-size: 1.12rem; color: #C9D4CC; max-width: 900px; line-height: 1.6; }

.kgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 16px; margin: 10px 0 18px 0; }
.kcard { background: #16271F; border: 1px solid #2A3F35; border-top: 5px solid #F4B23E; border-radius: 14px; padding: 18px 20px; }
.kcard .klabel { font-size: 0.95rem; color: #A9B8AE; font-weight: 600; }
.kcard .kvalue { font-family: 'Space Grotesk', sans-serif; font-size: 2.1rem; font-weight: 700; color: #EAF0E6; line-height: 1.15; margin-top: 6px; word-break: break-word; }
.kcard .ksub { font-size: 0.9rem; color: #A9B8AE; margin-top: 6px; }

.hero { background: radial-gradient(circle at 85% 20%, rgba(244,178,62,0.28), transparent 45%), #16271F; border: 1px solid #2A3F35; border-radius: 18px; padding: 26px 30px; margin: 8px 0 20px 0; }
.hero .big { font-family: 'Space Grotesk', sans-serif; font-size: 1.6rem; font-weight: 700; color: #EAF0E6; }
.hero .small { color: #C9D4CC; font-size: 1.05rem; margin-top: 6px; }

.howto { border-left: 4px solid #5FC9A8; background: rgba(95,201,168,0.08); padding: 10px 14px; border-radius: 8px; color: #C9D4CC; font-size: 0.98rem; margin: -6px 0 22px 0; }
.howto b { color: #5FC9A8; }

.step { background: #16271F; border: 1px solid #2A3F35; border-radius: 14px; padding: 18px; height: 100%; }
.step .num { font-family: 'Space Grotesk', sans-serif; font-size: 1.8rem; font-weight: 700; color: #F4B23E; }
.step .txt { color: #C9D4CC; margin-top: 4px; }
</style>
"""


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


def brand():
    st.sidebar.markdown(
        "<div class='brand'><div class='name'><span class='sun'>☀</span> BVGEC Clean Energy</div>"
        "<div class='tag'>Community solar, measured</div></div>",
        unsafe_allow_html=True)


def page_header(eyebrow, title, intro):
    st.markdown(f"<div class='eyebrow'>{html.escape(eyebrow)}</div>", unsafe_allow_html=True)
    st.title(title)
    st.markdown(f"<div class='intro'>{intro}</div>", unsafe_allow_html=True)
    st.write("")


def card(label, value, sub="", color=AMBER, tip=""):
    # tip shows when you hover the card (used for tonnes)
    t = f" title='{html.escape(tip)}'" if tip else ""
    return (f"<div class='kcard' style='border-top-color:{color}'{t}>"
            f"<div class='klabel'>{label}</div><div class='kvalue'>{value}</div>"
            f"<div class='ksub'>{sub}</div></div>")


def cards(items):
    st.markdown("<div class='kgrid'>" + "".join(items) + "</div>", unsafe_allow_html=True)


def how_to_read(text):
    st.markdown(f"<div class='howto'><b>How to read this:</b> {text}</div>", unsafe_allow_html=True)


def style_fig(fig, height=430):
    # make plotly charts match the dashboard theme
    fig.update_layout(
        template="plotly_dark", height=height,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=15, color=TEXT),
        legend=dict(title_text="", orientation="h", yanchor="bottom", y=1.02, x=0),
        margin=dict(l=10, r=10, t=40, b=10),
        hoverlabel=dict(font_size=14),
    )
    fig.update_xaxes(gridcolor=LINE, zeroline=False)
    fig.update_yaxes(gridcolor=LINE, zeroline=False)
    return fig


def short(v):
    # 12345 -> 12.3k, 1234567 -> 1.2M so labels fit on the bars
    if abs(v) >= 1e6:
        return f"{v / 1e6:.1f}M"
    if abs(v) >= 1e3:
        return f"{v / 1e3:.1f}k"
    return f"{v:.0f}"


def add_totals(fig, data, x, y, max_bars=24):
    # write the total on top of each (stacked) bar. too many bars = labels overlap, so skip then
    t = data.groupby(x, as_index=False)[y].sum()
    if len(t) == 0 or len(t) > max_bars:
        return fig
    fig.add_scatter(x=t[x], y=t[y], text=[short(v) for v in t[y]], mode="text", textposition="top center",
                    textfont=dict(size=13, color=TEXT), showlegend=False, hoverinfo="skip")
    fig.update_yaxes(range=[0, t[y].max() * 1.15])   # room for the labels
    return fig

import io
import re
from datetime import date
import pandas as pd
import matplotlib
matplotlib.use("Agg")   # no screen on the server
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether
from calc import headline, yearly, forecast, model_check, SOLAR

# one-click summary report for members and funders (PDF).
# charts are made with matplotlib here because plotly needs extra tools to save images on the server

SITE_COLORS = {"Baymag": "#F4B23E", "I-Place": "#5FC9A8", "RCMUC": "#7AA7F0", "TBT": "#E87A6A"}
CO2 = "CO<sub>2</sub>"


def fig_to_image(fig, width=6.5):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    w, h = fig.get_size_inches()
    return Image(buf, width=width * inch, height=width * inch * h / w)


def short(v):
    if abs(v) >= 1e6:
        return f"{v / 1e6:.1f}M"
    if abs(v) >= 1e3:
        return f"{v / 1e3:.1f}k"
    return f"{v:.0f}"


def clean_axes(ax):
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: short(v) if abs(v) >= 1000 else f"{v:g}"))   # 30k, 2.5M instead of 1e7
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)


def stacked_bars(table, ylabel, title, label_totals=True):
    # table: rows = x labels, columns = sites
    fig, ax = plt.subplots(figsize=(8, 3.6))
    bottom = None
    for site in table.columns:
        ax.bar(table.index.astype(str), table[site], bottom=bottom, label=site, color=SITE_COLORS.get(site, "#999999"))
        bottom = table[site] if bottom is None else bottom + table[site]
    if label_totals:
        for x, v in zip(table.index.astype(str), table.sum(axis=1)):
            ax.text(x, v, short(v), ha="center", va="bottom", fontsize=8)
    if len(table) > 8:
        ax.tick_params(axis="x", labelrotation=45, labelsize=7.5)   # 12 month labels don't fit flat
    ax.set_title(title, fontsize=11, loc="left")
    ax.set_ylabel(ylabel)
    ax.legend(frameon=False, fontsize=8, ncol=4, loc="upper left", bbox_to_anchor=(0, -0.2 if len(table) > 8 else -0.12))
    clean_axes(ax)
    return fig


def build_pdf(df, raw=None):
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Title"], fontSize=20, leading=24, alignment=0, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=14, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=10, leading=14)
    small = ParagraphStyle("small", parent=body, fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"))

    h = headline(df)
    start, end = df["date"].min(), df["date"].max()
    last12 = df[df["date"] > end - pd.DateOffset(months=12)]
    f = forecast(df, 12, raw)
    story = []

    # ---------- cover / key numbers ----------
    story.append(Paragraph(f"BVGEC Solar Generation &amp; {CO2} Savings Report", h1))
    story.append(Paragraph(f"Bow Valley Green Energy Cooperative · data from {start:%B %Y} to {end:%B %Y} · "
                           f"made {date.today():%B %d, %Y}", small))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        f"BVGEC's {h['sites']} rooftop solar sites made <b>{h['kwh']:,.0f} kWh</b> of clean electricity, saving about "
        f"<b>{h['co2_t']:,.1f} tonnes of {CO2}</b> compared with Alberta's power grid.", body))
    story.append(Spacer(1, 8))

    rows = [["<font color='white'><b>Key number</b></font>", "<font color='white'><b>Value</b></font>"],
            ["Clean energy made (all months in file)", f"{h['kwh']:,.0f} kWh"],
            ["CO2 saved vs Alberta's grid", f"{h['co2_t']:,.1f} tonnes"],
            [f"Last 12 months ({last12['date'].min():%b %Y} – {end:%b %Y})", f"{last12['kwh'].sum():,.0f} kWh"]]
    if len(f) > 0:
        rows.append([f"Next 12 months, estimate ({f['date'].min():%b %Y} – {f['date'].max():%b %Y})",
                     f"{f['kwh'].sum():,.0f} kWh"])
        rows.append(["CO2 saved next 12 months, estimate", f"{f['co2_g'].sum() / 1e6:,.1f} tonnes"])
    m = model_check(df)
    if m:
        rows.append(["Prediction accuracy", f"off by {m['model_off']:,.0f} kWh/site/month, "
                                            f"{m['better_pct']:.0f}% better than a simple guess"])
    rows = [[Paragraph(a, body), Paragraph(b, body)] for a, b in rows]   # so long text wraps
    t = Table(rows, colWidths=[3.4 * inch, 3.3 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A2B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F2F5F2"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t)

    # ---------- energy each year ----------
    y = yearly(df).pivot_table(index="year", columns="site_name", values="kwh", aggfunc="sum").fillna(0)
    story.append(KeepTogether([Paragraph("Electricity made each year", h2),
                               fig_to_image(stacked_bars(y, "kWh", "kWh per year, by site")),
                               Paragraph("Sites joined at different times, and the newest year may not be finished.", small)]))

    # ---------- now vs next 12 months ----------
    if len(f) > 0:
        real = last12.groupby("date")["kwh"].sum()
        est = f.groupby("date")["kwh"].sum()
        fig, ax = plt.subplots(figsize=(8, 3.4))
        ax.bar(real.index.strftime("%b %y"), real.values, color="#5FC9A8", label="Real")
        ax.bar(est.index.strftime("%b %y"), est.values, color="#7AA7F0", label="Estimate")
        ax.set_title("Monthly kWh: last 12 months (real) and next 12 months (estimate)", fontsize=11, loc="left")
        ax.tick_params(axis="x", labelrotation=60, labelsize=7)
        ax.legend(frameon=False, fontsize=8)
        clean_axes(ax)
        story.append(KeepTogether([Paragraph("Now and the next 12 months", h2), fig_to_image(fig),
                                   Paragraph("The estimate uses the average of the same month in earlier years and "
                                             "assumes normal weather. Sites that stopped reporting are left out.", small)]))

    # ---------- CO2 ----------
    story.append(Paragraph(f"{CO2} saved", h2))
    grid_now = df.loc[df["date"] == end, "grid"].iloc[0]
    story.append(Paragraph(
        f"Solar isn't zero-emission: making the panels releases about {SOLAR} g of {CO2} per kWh over their life. "
        f"Alberta's grid releases about {grid_now:.0f} g, so every kWh from a BVGEC roof saves about "
        f"<b>{grid_now - SOLAR:.0f} g of {CO2}</b>.", body))
    fig, ax = plt.subplots(figsize=(8, 2.6))
    names = ["Coal power plant", "Natural gas power plant", "Alberta grid", "BVGEC solar (rooftop)"]
    vals = [820, 490, grid_now, SOLAR]
    ax.barh(names, vals, color=["#6E7F75", "#A9B8AE", "#E87A6A", "#5FC9A8"])
    for i, v in enumerate(vals):
        ax.text(v + 10, i, f"{v:.0f} g", va="center", fontsize=9)
    ax.set_title("Grams of CO₂ per kWh", fontsize=11, loc="left")
    ax.set_xlim(0, 950)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    story.append(fig_to_image(fig))
    co2y = yearly(df).pivot_table(index="year", columns="site_name", values="co2_g", aggfunc="sum").fillna(0) / 1e6
    story.append(fig_to_image(stacked_bars(co2y, "tonnes of CO₂", "CO₂ saved each year (tonnes), by site")))

    # ---------- price ----------
    if "rate_per_kwh" in df.columns and "pool_price_kwh" in df.columns:
        yb = df.groupby("year")["rate_per_kwh"].mean() * 100
        mk = df.groupby("date")["pool_price_kwh"].first().dropna() * 100
        ym = mk.groupby(mk.index.year).mean()
        yrs = sorted(set(yb.index) | set(ym.index))
        fig, ax = plt.subplots(figsize=(8, 3.2))
        xs = range(len(yrs))
        ax.bar([x - 0.2 for x in xs], [yb.get(v, 0) for v in yrs], width=0.4, color="#F4B23E", label="BVGEC (fixed)")
        ax.bar([x + 0.2 for x in xs], [ym.get(v, 0) for v in yrs], width=0.4, color="#E87A6A", label="Market (average)")
        for x, v in zip(xs, yrs):
            ax.text(x - 0.2, yb.get(v, 0), f"{yb.get(v, 0):.1f}¢", ha="center", va="bottom", fontsize=8)
            ax.text(x + 0.2, ym.get(v, 0), f"{ym.get(v, 0):.1f}¢", ha="center", va="bottom", fontsize=8)
        ax.set_xticks(list(xs), [str(v) for v in yrs])
        ax.set_ylabel("¢ per kWh")
        ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper left", bbox_to_anchor=(0, -0.08))
        clean_axes(ax)
        story.append(KeepTogether([Paragraph("BVGEC's price vs the market", h2), fig_to_image(fig),
                                   Paragraph("The market price is Alberta's wholesale price (AESO); real bills add "
                                             "delivery fees on top. BVGEC's price is fixed at each site.", small)]))

    # ---------- accuracy ----------
    if m:
        r = m["rows"].groupby("date")[["kwh", "pred"]].sum().tail(12)
        fig, ax = plt.subplots(figsize=(8, 3.2))
        xs = range(len(r))
        ax.bar([x - 0.2 for x in xs], r["kwh"], width=0.4, color="#5FC9A8", label="Real")
        ax.bar([x + 0.2 for x in xs], r["pred"], width=0.4, color="#F4B23E", label="Our prediction")
        ax.set_xticks(list(xs), r.index.strftime("%b %y"), fontsize=8)
        ax.set_ylabel("kWh")
        ax.legend(frameon=False, fontsize=8)
        clean_axes(ax)
        story.append(KeepTogether([Paragraph("How close our predictions are", h2), fig_to_image(fig)]))

    # ---------- method + sources ----------
    story.append(Paragraph("How the numbers are worked out", h2))
    for line in [
        f"{CO2} saved (g) = kWh × (Alberta grid g/kWh − {SOLAR} g/kWh for solar).",
        "Alberta grid: Government of Alberta, from Canada's National Inventory Report (2022: 459, 2023: 420, "
        "2024: 335 g/kWh; later years reuse 2024).",
        "Solar, natural gas and coal: IPCC (2014), Annex III, life-cycle median values.",
        "Electricity and prices: BVGEC meter data (shared under a non-disclosure agreement) and AESO.",
        "Estimates are not measured values and assume normal weather.",
    ]:
        story.append(Paragraph("• " + line, body))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Made with the BVGEC Clean Energy Dashboard (Team Yellow, CMPT 3835). "
                           "Contains BVGEC data; share only as BVGEC allows.", small))

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=0.8 * inch, rightMargin=0.8 * inch,
                            topMargin=0.7 * inch, bottomMargin=0.7 * inch,
                            title="BVGEC Solar Generation and CO2 Savings Report", author="BVGEC Clean Energy Dashboard")
    doc.build(story)
    return buf.getvalue()


def month_pdf(site, when, facts, same, note=""):
    # one-page pdf for the month picked on the Prediction page
    # facts: list of (label, value, sub); same: that calendar month in every year (year, kwh, bar)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Title"], fontSize=18, leading=22, alignment=0, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=13, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=10, leading=14)
    small = ParagraphStyle("small", parent=body, fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"))

    story = [Paragraph(f"Month check: {site}, {when:%B %Y}", h1),
             Paragraph(f"Bow Valley Green Energy Cooperative · made {date.today():%B %d, %Y}", small),
             Spacer(1, 10)]

    rows = [[Paragraph("<font color='white'><b>What</b></font>", body),
             Paragraph("<font color='white'><b>Value</b></font>", body),
             Paragraph("<font color='white'><b>Note</b></font>", body)]]
    def plain(text):
        # pdf fonts can't draw emoji, so drop them (keep CO2 as CO<sub>2</sub>)
        return re.sub(r"[^\x00-\u024F]", "", text.replace("CO₂", "CO2")).strip().replace("CO2", CO2)

    for label, value, sub in facts:
        rows.append([Paragraph(plain(label), body), Paragraph(f"<b>{plain(value)}</b>", body),
                     Paragraph(plain(sub), body)])
    t = Table(rows, colWidths=[1.6 * inch, 2.0 * inch, 3.1 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A2B")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F2F5F2"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t)
    if note:
        story.append(Spacer(1, 6))
        story.append(Paragraph(f"<b>BVGEC's note for this month:</b> {note}", body))

    # same month in every year, picked one highlighted
    fig, ax = plt.subplots(figsize=(8, 3.2))
    xs = [str(y) for y in same["year"]]
    cols = ["#F4B23E" if b != "Real" else "#9AA59F" for b in same["bar"]]
    ax.bar(xs, same["kwh"], color=cols)
    for x, v in zip(xs, same["kwh"]):
        ax.text(x, v, short(v), ha="center", va="bottom", fontsize=9)
    ax.set_title(f"{when:%B} at {site}, every year (orange = this month)", fontsize=11, loc="left")
    ax.set_ylabel("kWh")
    clean_axes(ax)
    story.append(KeepTogether([Paragraph(f"{when:%B} in other years", h2), fig_to_image(fig)]))

    story.append(Paragraph("How to read this", h2))
    for line in [
        "On track = within 10% of the prediction. Much lower = more than 25% below, worth checking for snow, "
        "shade or a fault.",
        "Prediction = our model if the file has it, otherwise the average of the same month in earlier years.",
        f"{CO2} saved = kWh × (Alberta grid g/kWh − {SOLAR} g/kWh for solar).",
        "Future months are estimates, not measured values, and assume normal weather.",
    ]:
        story.append(Paragraph("• " + line, body))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Made with the BVGEC Clean Energy Dashboard. Contains BVGEC data; share only as BVGEC allows.",
                           small))

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=letter, leftMargin=0.8 * inch, rightMargin=0.8 * inch, topMargin=0.7 * inch,
                      bottomMargin=0.7 * inch, title=f"BVGEC month check {site} {when:%B %Y}").build(story)
    return buf.getvalue()


def draw_spec(spec, title):
    # redraw a chat chart with matplotlib from its plain data (spec comes from charts.py)
    kind = spec["kind"]
    if kind == "hbar":
        fig, ax = plt.subplots(figsize=(8, 2.6))
        names, vals = spec["names"][::-1], spec["values"][::-1]
        ax.barh(names, vals, color=spec["colors"][::-1])
        for i, v in enumerate(vals):
            ax.text(v + max(vals) * 0.01, i, spec["fmt"].format(v), va="center", fontsize=9)
        ax.set_xlim(0, max(vals) * 1.15)
        ax.set_xlabel(spec["ylabel"])
        for side in ["top", "right"]:
            ax.spines[side].set_visible(False)
        ax.set_title(title, fontsize=11, loc="left")
        return fig

    t = spec["data"].pivot_table(index=spec["x"], columns=spec["color"], values=spec["y"], aggfunc="sum").fillna(0)
    t = t.reindex([o for o in spec["order"] if o in t.index])
    if kind == "stacked":
        return stacked_bars(t, spec["ylabel"], title, label_totals=len(t) <= 24)

    # grouped bars, side by side
    fmt = spec.get("fmt")
    fig, ax = plt.subplots(figsize=(8, 3.4))
    n = len(t.columns)
    w = 0.8 / n
    xs = range(len(t))
    for i, col in enumerate(t.columns):
        pos = [x - 0.4 + w / 2 + i * w for x in xs]
        ax.bar(pos, t[col], width=w, label=col, color=spec.get("colors", {}).get(col, "#999999"))
        if len(t) <= 12:
            for x, v in zip(pos, t[col]):
                ax.text(x, v, fmt.format(v) if fmt else short(v), ha="center", va="bottom", fontsize=7)
    ax.set_xticks(list(xs), [str(v) for v in t.index], fontsize=8, rotation=45 if len(t) > 8 else 0)
    ax.set_ylabel(spec["ylabel"])
    ax.set_title(title, fontsize=11, loc="left")
    ax.legend(frameon=False, fontsize=8, ncol=n, loc="upper left", bbox_to_anchor=(0, -0.2 if len(t) > 8 else -0.08))
    clean_axes(ax)
    return fig


def chat_pdf(chat, df):
    # pdf built from the chat: each question, the answer, its chart and the facts the bot read
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Title"], fontSize=18, leading=22, alignment=0, spaceAfter=4)
    q_style = ParagraphStyle("q", parent=styles["Heading3"], fontSize=12, spaceBefore=12, spaceAfter=3,
                             textColor=colors.HexColor("#1E3A2B"))
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=10.5, leading=14)
    small = ParagraphStyle("small", parent=body, fontSize=8, leading=10.5, textColor=colors.HexColor("#666666"))
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=13, spaceBefore=12, spaceAfter=4)

    def safe(text):
        # escape for reportlab, drop emoji, and show CO2 nicely
        text = str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        text = re.sub(r"[^\x00-ɏ]", "", text.replace("CO₂", "CO2"))
        return text.replace("CO2", CO2).replace("\n", "<br/>")

    # pair each question with the answer after it
    pairs = []
    for i, m in enumerate(chat):
        if m["role"] == "user":
            a = chat[i + 1] if i + 1 < len(chat) and chat[i + 1]["role"] == "assistant" else {}
            pairs.append((m["text"], a))

    story = [Paragraph("BVGEC Chat Report", h1),
             Paragraph(f"Bow Valley Green Energy Cooperative · {len(pairs)} question{'s' if len(pairs) != 1 else ''} · "
                       f"data from {df['date'].min():%B %Y} to {df['date'].max():%B %Y} · made {date.today():%B %d, %Y}",
                       small),
             Spacer(1, 6)]

    for n, (q, a) in enumerate(pairs, 1):
        block = [Paragraph(f"Q{n}. {safe(q)}", q_style), Paragraph(safe(a.get("text", "(no answer)")), body)]
        if a.get("spec") is not None:
            try:
                block.append(Spacer(1, 4))
                block.append(fig_to_image(draw_spec(a["spec"], a.get("title", "")), width=6.2))
            except Exception:
                pass   # a chart that can't be redrawn shouldn't stop the whole report
            if a.get("note"):
                block.append(Paragraph(safe(a["note"]), small))
        story.append(KeepTogether(block))
        if a.get("context"):
            story.append(Spacer(1, 3))
            story.append(Paragraph("<b>What the bot read:</b> " + safe(a["context"]), small))

    story.append(Paragraph("Sources and method", h2))
    for line in [
        "Answers come only from the uploaded BVGEC file. The numbers and charts are worked out by code; the AI "
        "(a small free model running inside the app) only puts them into words, so check important numbers.",
        f"{CO2} saved = kWh × (Alberta grid g/kWh − {SOLAR} g/kWh for solar). Grid: Government of Alberta "
        "(National Inventory Report). Solar, gas and coal: IPCC (2014), life-cycle values.",
        "Future months are estimates, not measured values, and assume normal weather.",
    ]:
        story.append(Paragraph("• " + line, body))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Made with the BVGEC Clean Energy Dashboard. Contains BVGEC data; share only as BVGEC allows.",
                           small))

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=letter, leftMargin=0.8 * inch, rightMargin=0.8 * inch, topMargin=0.7 * inch,
                      bottomMargin=0.7 * inch, title="BVGEC chat report").build(story)
    return buf.getvalue()


def explain_pdf(site, when, steps, sentence):
    # one-page pdf of the XAI month explanation (step chart + plain sentence)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Title"], fontSize=18, leading=22, alignment=0, spaceAfter=4)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=10.5, leading=15)
    small = ParagraphStyle("small", parent=body, fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"))
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=13, spaceBefore=10, spaceAfter=4)

    # step (waterfall) chart: totals start at 0, steps float from the running total
    fig, ax = plt.subplots(figsize=(8, 3.6))
    run = 0
    for i, (label, v, kind) in enumerate(steps):
        if kind in ("absolute", "total"):
            bottom, height, col = 0, v, "#F4B23E" if kind == "total" else "#9AA59F"
            if label == "Real":
                col = "#5FC9A8"
            run = v
        else:
            bottom, height = (run, v) if v >= 0 else (run + v, -v)
            col = "#7AA7F0" if v >= 0 else "#E87A6A"
            run += v
        ax.bar(i, height, bottom=bottom, color=col, width=0.6)
        txt = short(v) if kind != "relative" else ("+" if v >= 0 else "−") + short(abs(v))
        ax.text(i, bottom + height, txt, ha="center", va="bottom", fontsize=8)
    ax.set_xticks(range(len(steps)), [s[0] for s in steps], fontsize=7.5, rotation=20, ha="right")
    ax.set_ylabel("kWh")
    ax.set_title(f"Why {site}, {when:%B %Y} came out this way", fontsize=11, loc="left")
    clean_axes(ax)

    story = [Paragraph(f"Why this month? {site}, {when:%B %Y}", h1),
             Paragraph(f"Bow Valley Green Energy Cooperative · made {date.today():%B %d, %Y}", small),
             Spacer(1, 8),
             Paragraph(re.sub(r"[^\x00-ɏ]", "", sentence), body),
             Spacer(1, 6),
             fig_to_image(fig),
             Paragraph("How to read this", h2)]
    for line in [
        "Grey = a normal month at this site. Blue steps push the number up, red steps pull it down.",
        "Orange = the prediction (or the estimate for a future month). Green = what the roof really made.",
        "Sunshine & weather only shows when the file has our model's predictions. Everything left over "
        "(snow, shade, faults) is the gap between the prediction and the real number.",
    ]:
        story.append(Paragraph("• " + line, body))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Made with the BVGEC Clean Energy Dashboard. Contains BVGEC data; share only as BVGEC allows.",
                           small))
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=letter, leftMargin=0.8 * inch, rightMargin=0.8 * inch, topMargin=0.7 * inch,
                      bottomMargin=0.7 * inch, title=f"BVGEC why this month {site} {when:%B %Y}").build(story)
    return buf.getvalue()

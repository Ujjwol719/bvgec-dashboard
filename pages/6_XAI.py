import pandas as pd
import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, AMBER, GREEN, SKY, CORAL

page_header("XAI · Explainable AI", "What drives our predictions?",
            "XAI means explaining <b>why</b> a model gives the answer it does. We tested each factor by mixing "
            "up its values and seeing how much worse the predictions got. The bigger the drop, the more that "
            "factor matters.")

# shares from our notebook (shuffle test on the 2025 test year), they add up to 100%
with_weather = pd.DataFrame({"factor": ["Sunlight", "Time of year", "Site", "Past production"],
                             "share": [100, 0, 0, 0]})
no_weather = pd.DataFrame({"factor": ["Time of year", "Past production", "Site"],
                           "share": [95, 5, 0]})
colors = {"Sunlight": AMBER, "Time of year": SKY, "Past production": GREEN, "Site": CORAL}

cards([
    card("When we know the weather", "Sunlight ≈ 100%", "explains almost every prediction", AMBER),
    card("When we don't (forecast)", "Time of year 95%", "the calendar is the best clue", SKY),
    card("In one line", "Sun = power", "more sun on the panels, more electricity", GREEN),
])


def bar(d):
    fig = px.bar(d, x="share", y="factor", orientation="h", text="share", color="factor",
                 color_discrete_map=colors, labels={"share": "% of what drives the prediction", "factor": ""})
    fig.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
    fig.update_layout(showlegend=False)
    fig.update_xaxes(range=[0, 130])   # room for the % label
    fig.update_yaxes(categoryorder="total ascending")
    return style_fig(fig, 320)


c1, c2 = st.columns(2)
with c1:
    st.markdown("**Checking a month (we know the sunlight)**")
    st.plotly_chart(bar(with_weather))
with c2:
    st.markdown("**Forecasting next month (no weather yet)**")
    st.plotly_chart(bar(no_weather))
how_to_read("each bar shows how much that factor drives the prediction; each chart adds up to 100%. "
            "Left: our best model, used to check if a site made what it should. Right: our forecast model, "
            "used to plan ahead before the weather is known.")

st.subheader("What each factor means")
st.markdown("""
- **Sunlight**: more sun on the panels means more electricity. Once we know how sunny a month was, that's almost all the model needs.
- **Time of year**: summer days are long and winter days are short. Before the weather is known, the calendar is the best clue.
- **Past production**: what a site made last month and last year helps a little, mostly to fine-tune the forecast.
- **Site**: each site is predicted compared with its own normal month, so a big site and a small site are treated the same way.
""")

st.subheader("What this means for BVGEC")
st.markdown("""
- If a month was **sunny but a site made much less than predicted**, something is likely wrong (snow on the panels, a fault, an outage). That's worth a check.
- For **planning ahead**, expect output to follow the seasons: high in summer, low in winter.
""")
st.caption("Numbers come from our modeling notebook (tested on 2025 data). Small factors under 1% show as 0%.")

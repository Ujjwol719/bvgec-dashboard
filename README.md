☀️ BVGEC Clean Energy Dashboard

Community solar, measured. A Streamlit dashboard and machine learning project for Bow Valley Green Energy Cooperative (BVGEC), a volunteer-run solar co-op in Alberta, Canada.

Built by Team Yellow for CMPT 3835 – ML Work Integrated Project II (NorQuest College), predicting monthly solar generation and the CO₂ it saves compared with Alberta's grid (also supports UN SDG 7).

🔗 Live app: https://bvgec-dashboard-u5muesduaquljpytyhpmmu.streamlit.app/

What this project does

BVGEC puts solar panels on community buildings in Canmore, Exshaw and Calgary, and each host building pays a fixed price for the power. This project answers three questions:

How much clean energy does each site make? Monthly kWh for 4 sites: Baymag, I-Place, RCMUC and TBT.
How much CO₂ does it save vs Alberta's grid? CO₂ saved = kWh × (grid − 41 g solar).
Can we predict a month's production? Machine learning models compared against a simple baseline.
Dashboard pages
Page	What you'll find
🏠 Home	Clean energy impact: total kWh, CO₂ saved vs grid (grams, tonnes on hover), CO₂ in the latest full year, and a guide to every page
⚡ Production	Monthly kWh per site, a typical year, summer vs winter, best month, snow months
💲 Affordability	BVGEC's fixed price next to Alberta's wholesale market price (AESO)
🌍 CO₂ Saved	Grams of CO₂ saved per year next to kWh, and how Alberta's grid is getting cleaner
🔮 Check & Forecast	Check any month (site cards, verdict, month PDF), how close a simple estimate gets, our model vs the simple estimate (if the file has predictions), and expected kWh and CO₂ saved for the next 3, 6 or 12 months
💬 Ask the Data	A RAG chatbot: ask questions in plain words and get answers built from your uploaded file
🧠 XAI: What drives it	Which factors drive the predictions (sunlight ≈ 100% when weather is known; time of year 95% for forecasts), in plain words

Every chart has a short "How to read this" note, and each site keeps the same colour on every chart.

Privacy first: no data in this repo

BVGEC's data is under a non-disclosure agreement. The public app uses an approved
public-data secret, the private real dataset, or a synthetic sample:

You upload a CSV in the sidebar. It's used only while the browser tab is open.
Nothing is saved, and no data files are stored in this repository (.gitignore blocks *.csv).
Click Remove my file to clear it.

For public demos, the app uses `data/bvgec_public_sample.csv`, which has the same columns
but made-up numbers.

### Public QR and session-data behavior

- QR visitors see approved public data from Streamlit Secrets, then a local private dataset
  `data/streamlit_dashboard_data.csv`, and otherwise the synthetic 3-site sample.
- The QR code is in the sidebar under "Your data"; the main-page QR has been removed.
- `session_state.data` holds the active file (upload, approved public secret, private real dataset or sample), while `session_state.user_data` holds only the upload.
- Rows with a note are skipped in forecasts, so the sample notes are blank.
- Switching between the sample and an uploaded file starts a fresh Ask the Data chat.
- After uploading the files, reboot the app once from Manage app so the new modules load.

### Showing approved real data to public visitors

The app code can stay public while the approved real CSV stays in Streamlit Secrets:

1. In Streamlit Community Cloud, open **Manage app → Settings → Secrets**.
2. Add a `dashboard_passcode` string and a `public_data_csv` multiline string containing
   the approved CSV.
3. Reboot the app.

The secret is server-side and is not committed to GitHub. `.streamlit/secrets.toml` is ignored by Git.
If `public_data_csv` is absent or invalid, the app checks the local private dataset at
`data/streamlit_dashboard_data.csv`, then loads the synthetic 3-site sample. The private
dataset is ignored by Git and will not be uploaded to GitHub.

The secret must use the same required columns as an upload:

```toml
public_data_csv = """
site_name,year,month,actual_generation_kwh,note
Approved Site,2024,1,1000,
"""

dashboard_passcode = "choose-a-private-passcode"
```

Visitors must enter `dashboard_passcode` before the dashboard runs. The passcode is
stored only in Streamlit Secrets and is not committed to GitHub.

Only put real BVGEC data in this secret after BVGEC has approved it for public display.

CSV format

Required columns

Column	Example	Meaning
site_name	RCMUC	Site name
year	2024	Year
month	7	Month number (1–12)
actual_generation_kwh	1787	Electricity made that month (kWh)

Optional columns (more pages fill in when they're present)

Column	Used for
rate_per_kwh	BVGEC's fixed price ($/kWh), Affordability page
pool_price_kwh	Alberta's monthly wholesale price ($/kWh), Affordability page
note	BVGEC's comment on odd months (partial, fault, estimated)
grid_g_co2_per_kwh, co2_avoided_kg	CO₂ (worked out automatically if missing)
snow_cover_flag	1 if snow covered the panels
predicted_kwh_with_weather	Our model's predictions, Check & Forecast page and chatbot
forecast_kwh	Model forecasts for future months (leave actual_generation_kwh empty on those rows); used instead of the same-month average

A blank template can be downloaded from the sidebar ("What should my CSV look like?").

CO₂ formula: CO₂ saved (g) = kWh × (grid − solar) g CO₂/kWh. Grid factors (generation intensity) from the Government of Alberta, based on Canada's 2026 National Inventory Report: 459 (2022), 420 (2023), 335 (2024); 2025–2026 reuse 335 until a newer value is published. Solar = 41 g/kWh, the IPCC (2014) lifecycle median for rooftop PV (all 4 BVGEC sites are rooftop).

The RAG chatbot (Ask the Data)

The chatbot uses Retrieval-Augmented Generation:

Facts: rag.py turns the uploaded CSV into short text facts: totals, each year, each site, every month, odd months, prices, the model check and a labelled estimate for the next 12 months (total, by year and by site). All maths is done in code, so the language model only reads numbers and never calculates them.
Retrieval: questions and facts are embedded with all-MiniLM-L6-v2 (sentence-transformers); the 3 closest facts are found with cosine similarity.
Generation: google/flan-t5-base writes the answer using only those facts. If the answer isn't there, it says it doesn't know.
Transparency: every answer has a "What the bot read" box showing the facts it used.

Future questions (for example, "How much energy will be generated in the next 12 months?") get an estimate, not a measured value. If the CSV has forecast_kwh rows, those are used; otherwise each month is the average of the same month in earlier years, leaving out odd months. It assumes normal weather and no new sites, and leaves out sites that stopped reporting. Future CO₂ uses the latest grid value (335 − 41 g/kWh).

If the app runs out of memory on Streamlit Cloud, change LLM_MODEL in rag.py to google/flan-t5-small.

The machine learning behind it

The analysis was done in three Colab notebooks (kept private because of the NDA):

Step	What we did
EDA	Cleaned 3 datasets (BVGEC meters, NASA POWER weather, AESO prices) into 160 site-months; found sunlight drives production (correlation 0.95) and July makes about 10× December
Feature engineering	Lags (lag_1, lag_12), same-month average, month as sin/cos, monthly sunlight (sun_month, correlation 0.97), site columns; flagged months kept out of training and lags
Modelling	Baseline (same month in earlier years) vs Ridge, Random Forest, XGBoost and SARIMA; trained before 2025 (94 rows), tested on 2025 (36 rows); tuned with GridSearchCV + TimeSeriesSplit, best model picked by cross-validation

Results on the 2025 test year (all models on the same 36 rows)

Experiment	Best model	Test MAE	vs baseline (1,035 kWh)
A: next-month forecast (no weather)	Ridge (tuned)	955 kWh	7.8% better
B: expected vs actual (with real sunlight)	Ridge (tuned)	551 kWh	46.8% better ✔ (goal: 10%)

CO₂ saved vs grid in 2025: 106.6 t actual, 103.7 t predicted (experiment B).

Project structure
bvgec_dashboard/
├── app.py                  # router: theme, sidebar, upload box, page menu (st.navigation)
├── calc.py                 # all calculations (totals, CO₂, seasons, estimates, model check)
├── rag.py                  # chatbot facts, next-year estimate and prompt
├── style.py                # colours, CSS, metric cards, chart styling
├── utils.py                # upload box, site filter, CSV template
├── pages/
│   ├── 0_Home.py
│   ├── 1_Production.py
│   ├── 2_Affordability.py
│   ├── 3_CO2_Avoided.py
│   ├── 4_Prediction.py
│   ├── 5_Ask_the_Data.py   # RAG chatbot
│   └── 6_XAI.py            # what drives the predictions
├── .streamlit/config.toml  # dark "alpine sunrise" theme
├── requirements.txt
└── .gitignore              # blocks all data files
Run it locally
bash
git clone <your-repo-url>
cd bvgec-dashboard
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py

Then open the link Streamlit prints (usually http://localhost:8501) and upload a CSV in the sidebar. The first visit to Ask the Data downloads the AI models (about 1 GB), so it takes a minute.

Deploy on Streamlit Community Cloud
Push this folder to GitHub (no data files).
Go to share.streamlit.io → Create app, pick the repo, branch main and main file app.py.
Deploy. After any change on GitHub, the app redeploys by itself. Use ⋯ → Reboot app if it doesn't.
Limits
Only about 160 site-months of monthly data. Daily data would help.
No snow data yet. Snow is the likely reason for many low winter months.
2025–2026 CO₂ uses the 2024 grid factor until a newer one is published.
I-Place's data stops in January 2025, so its estimates are weak.
The chatbot uses small models and can make mistakes, so check important numbers on the other pages.
Next steps
Add NASA snow data to the model.
Ask BVGEC for daily data and cost data (for payback, ROI and LCOE).
Re-test the model on 2026 months once NASA's weather covers them.
Show live model predictions directly in the dashboard.
Data sources
BVGEC: monthly site performance data (private, used with permission)
NASA POWER: monthly sunlight, temperature and precipitation
AESO: Alberta pool price (hourly, averaged to monthly)
Government of Alberta: grid emission factors (g CO₂/kWh)
Team

Team Yellow, CMPT 3835 ML Work Integrated Project II

Name	Role
<name>	<role>
<name>	<role>
<name>	<role>
<name>	<role>

Client: Bow Valley Green Energy Cooperative · Built with Python, pandas, scikit-learn, Plotly, Streamlit, sentence-transformers and FLAN-T5.

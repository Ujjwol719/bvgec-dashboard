# BVGEC Clean Energy Dashboard

Streamlit dashboard for Bow Valley Green Energy Cooperative (CMPT 3835 WIL 2, Team Yellow).

Pages: Home, Production, Affordability, CO2 Avoided, Prediction, Ask the Data (RAG chatbot: all-MiniLM-L6-v2 retrieval + google/flan-t5-base answers, built from the uploaded file). Theme: dark "alpine sunrise" (.streamlit/config.toml + style.py). app.py is the router (st.navigation).

No data is stored in this repo. Upload a CSV in the sidebar to see the dashboard;
it stays in your browser session only.

CSV must have: site_name, year, month, actual_generation_kwh
Nice to have: rate_per_kwh, pool_price_kwh, snow_cover_flag, note, grid_g_co2_per_kwh, co2_avoided_kg,
predicted_kwh_with_weather (shows the model check on the Prediction page)

Run locally:
    pip install -r requirements.txt
    streamlit run app.py

Do not commit real BVGEC data to this repo (NDA).

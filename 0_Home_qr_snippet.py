import streamlit as st
from qr_component import render_public_qr

# Replace the URL below with your hosted dashboard or GitHub Pages analysis link
PUBLIC_ANALYSIS_URL = "https://your-public-link.example.com/#analysis-section"

st.subheader("Public Visitor Access")
st.write("Scan the QR code to open the public analysis directly on a phone.")
render_public_qr(
    url=PUBLIC_ANALYSIS_URL,
    caption="Scan to view public analysis",
    width=190,
    in_sidebar=False,
)

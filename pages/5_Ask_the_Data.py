import streamlit as st
from style import page_header, how_to_read, card, cards, AMBER, GREEN, SKY
from utils import need_data, chat_pdf_button
from charts import chart_for, direct_answer
from rag import build_docs, make_prompt, EMBED_MODEL, LLM_MODEL

page_header("Ask the data", "Chat with your solar data",
            "Ask a question in plain words. The bot first <b>finds</b> the most relevant facts from your uploaded "
            "file (retrieval), then a small language model <b>writes</b> the answer from only those facts "
            "(generation). That's RAG: retrieval-augmented generation.")
df = need_data()


# ---------- load the two models once (they're big, so cache them) ----------
@st.cache_resource(show_spinner="Loading the AI models (first time takes a minute)...")
def load_models():
    from sentence_transformers import SentenceTransformer
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    embedder = SentenceTransformer(EMBED_MODEL)
    tok = AutoTokenizer.from_pretrained(LLM_MODEL)
    llm = AutoModelForSeq2SeqLM.from_pretrained(LLM_MODEL)
    return embedder, (tok, llm)


try:
    embedder, generator = load_models()
except Exception as e:
    st.error("The AI models couldn't load here. Check that requirements.txt has sentence-transformers, "
             "transformers and torch. Details: " + str(e))
    st.stop()

# ---------- documents from the uploaded file + their embeddings ----------
docs = build_docs(df, st.session_state.get("data"))
cards([
    card("Facts the bot can search", f"{len(docs)}", "built from your file", AMBER),
    card("Data covers", f"{df['date'].min():%b %Y} – {df['date'].max():%b %Y}", f"{df['site_name'].nunique()} sites", GREEN),
    card("Can also answer", "Next 12 months", "estimated energy and CO₂", SKY),
])
key = tuple(sorted(docs.items()))          # changes when the file or site filter changes
if st.session_state.get("rag_key") != key:
    st.session_state.rag_key = key
    st.session_state.rag_ids = list(docs.keys())
    st.session_state.rag_emb = embedder.encode(list(docs.values()), convert_to_tensor=True)


def retrieve_context(query, top_k=3):
    # cosine similarity between the question and every document, keep the best few
    from sentence_transformers import util
    q = embedder.encode(query, convert_to_tensor=True)
    scores = util.cos_sim(q, st.session_state.rag_emb)[0]
    best = scores.argsort(descending=True)[:top_k].tolist()
    ids = [st.session_state.rag_ids[i] for i in best]
    return ids, "\n\n".join(docs[i] for i in ids)


def rag_chatbot(query):
    ids, context = retrieve_context(query)
    # same as the sample's FLAN-T5 step, but greedy (no random sampling) so answers stay the same
    tok, llm = generator
    inputs = tok(make_prompt(query, context), return_tensors="pt", truncation=True, max_length=512)
    out = llm.generate(**inputs, max_new_tokens=150, do_sample=False)
    return tok.decode(out[0], skip_special_tokens=True).strip(), ids, context


# ---------- chat ----------
if "chat" not in st.session_state:
    st.session_state.chat = []

st.caption(f"Searching {len(docs)} facts built from your file · models: {EMBED_MODEL} + {LLM_MODEL}")

examples = ["How much clean energy did all sites make in total?",
            "How much CO2 was saved in 2024?",
            "How much energy will be generated in the next 12 months?",
            "Show me BVGEC's price vs the market",
            "How much did RCMUC make in July 2024?"]
cols = st.columns(len(examples))
clicked = None
for c, ex in zip(cols, examples):
    if c.button(ex):
        clicked = ex

for i, m in enumerate(st.session_state.chat):
    with st.chat_message(m["role"]):
        st.write(m["text"])
        if m.get("fig") is not None:
            st.markdown(f"**{m.get('title', '')}**")
            st.plotly_chart(m["fig"], key=f"chat_fig_{i}")
            st.caption(m.get("note", ""))
        if m.get("context"):
            with st.expander("What the bot read"):
                st.text(m["context"])

question = st.chat_input("Ask about production, CO₂, prices, a site or the next 12 months...") or clicked
if question:
    st.session_state.chat.append({"role": "user", "text": question})
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        with st.spinner("Finding facts and writing an answer..."):
            answer, ids, context = rag_chatbot(question)
            # key number questions: use the code's answer so the number is always right
            exact = direct_answer(question, df, st.session_state.get("data"))
            if exact:
                answer = exact
        st.write(answer)
        # matching chart drawn by code (not the AI), so the numbers are always right
        found = chart_for(question, df, st.session_state.get("data"))
        fig, note, title, spec = found if found else (None, "", "", None)
        if fig is not None:
            st.markdown(f"**{title}**")
            st.plotly_chart(fig, key=f"chat_fig_{len(st.session_state.chat)}")
            st.caption(note)
        with st.expander("What the bot read"):
            st.text(context)
    st.session_state.chat.append({"role": "assistant", "text": answer, "context": context, "fig": fig, "note": note, "title": title,
                                  "spec": spec})
    st.rerun()   # so the sidebar chat PDF includes this answer too

chat_pdf_button(df, key="chat_pdf_bottom")
if st.session_state.chat and st.button("Clear chat"):
    st.session_state.chat = []
    st.rerun()

how_to_read("answers come only from your uploaded file, and a matching chart shows under the answer. Open "
            "<b>What the bot read</b> to check the facts "
            "behind each answer. Small models can still make mistakes, so check important numbers on the "
            "other pages.")

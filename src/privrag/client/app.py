"""Streamlit demo (milestone S6). Run: ``streamlit run src/privrag/client/app.py``.

Target screen: "what the client sees" (query, top-k, answer) next to
"what the server sees" (ciphertext sizes and opaque bytes only).
"""

import streamlit as st

st.set_page_config(page_title="PrivRAG", layout="wide")
st.title("PrivRAG - private retrieval for RAG")
st.info(
    "Demo under construction (milestone S6). The encrypted pipeline already works "
    "from Python: see scripts/check_install.py and tests/test_server.py."
)
left, right = st.columns(2)
left.subheader("Client view")
left.text_input("Your question", placeholder="e.g. Does vitamin D reduce fracture risk?")
right.subheader("Server view")
right.caption("Only the public context and CKKS ciphertexts arrive here.")

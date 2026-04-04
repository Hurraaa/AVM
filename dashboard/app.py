"""AVM Gelir Optimizasyonu - Ana Dashboard."""

import streamlit as st

st.set_page_config(
    page_title="AVM Gelir Optimizasyonu",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("AVM Gelir Optimizasyonu - AI Platform")
st.markdown("""
Sol menuden sayfalari secebilirsiniz:

1. **Genel Bakis** - Yonetici ozet sayfasi
2. **Ciro Tahmin** - Yapay zeka ile ciro tahmini
3. **Kiraci Risk** - Riskli kiraci erken uyari sistemi
4. **Kira Optimizasyon** - Sabit kira vs ciro payi optimizasyonu
5. **Yaya Trafigi** - Ziyaretci trafik analizi
6. **Benchmark** - Pazar karsilastirmasi
""")

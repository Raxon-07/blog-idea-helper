# streamlit_app.py
# Minimal Google Trends → Blog topic & outline helper

import streamlit as st
import pandas as pd
from pytrends.request import TrendReq
from datetime import datetime
from itertools import islice

st.set_page_config(page_title="Blog Idea Helper", page_icon="🧠", layout="wide")
st.title("🧠 Google Trends → Blog Topic & Outline Helper")
st.caption("Enter a seed keyword, pick country & timeframe, get trending ideas and auto-generated outlines.")

# --- Sidebar controls ---
with st.sidebar:
    st.header("Settings")
    seed = st.text_input("Seed keyword", value="turkish lawyer")
    geo = st.text_input("Country code (ISO)", value="TR", help="Use 'TR' for Türkiye, 'US' for USA, empty for Worldwide")
    timeframe = st.selectbox(
        "Timeframe",
        ["now 7-d", "today 1-m", "today 3-m", "today 12-m", "today 5-y"],
        index=3,
    )
    lang = st.selectbox("Language for suggestions", ["en-US", "tr-TR"], index=1)
    gen_lang = st.selectbox("Language for generated titles/outlines", ["Turkish", "English"], index=0)
    max_titles = st.slider("How many ideas?", 5, 30, 12)
    run = st.button("Run 🔎", type="primary")

@st.cache_data(ttl=3600)
def _client(lang):
    # hl controls language for results; tz taken from local
    return TrendReq(hl=lang, tz=180)  # tz=180 → UTC+3 (Türkiye)

@st.cache_data(ttl=900)
def fetch_trends(seed: str, geo: str, timeframe: str, lang: str):
    pt = _client(lang)

    # 1) Seed-related suggestions (autocomplete-like)
    suggestions = pt.suggestions(keyword=seed) or []

    # 2) Build payload for related queries + interest
    pt.build_payload([seed], geo=geo, timeframe=timeframe)

    rel = pt.related_queries() or {}
    rq = rel.get(seed, {})
    top = rq.get("top") if rq else None
    rising = rq.get("rising") if rq else None

    # 3) Interest over time & by region
    iot = pt.interest_over_time()  # may be empty
    ibr = pt.interest_by_region(resolution='region')  # may be empty

    return {
        "suggestions": suggestions,
        "top": top,
        "rising": rising,
        "iot": iot,
        "ibr": ibr,
    }

# --- Helpers to generate titles/outlines ---

def _norm(s: str) -> str:
    return s.strip().rstrip("? ")

def make_title_variations(seed: str, rel_df: pd.DataFrame, lang: str, limit: int = 10):
    ideas = []
    terms = []

    if isinstance(rel_df, pd.DataFrame) and not rel_df.empty:
        # prefer queries with highest value (rising has 'value' as score; top has absolute)
        for row in islice(rel_df.sort_values(by="value", ascending=False).itertuples(), 0, limit):
            q = getattr(row, "query", "");  terms.append(_norm(q))

    # basic templates
    if lang == "Turkish":
        for t in terms:
            ideas.append(f"{t} 2025: Güncel Kurallar, Ücretler ve Adımlar")
            ideas.append(f"{t} Hakkında Bilmeniz Gerekenler (2025 Rehberi)")
            ideas.append(f"{t} Nasıl Yapılır? Adım Adım Uygulama Rehberi")
            ideas.append(f"{t} Sık Yapılan Hatalar ve Doğruları")
            ideas.append(f"{t} Maliyet Hesabı: Ücretler, Süreler, İpuçları")
        if not terms:
            ideas.append(f"{seed} 2025: Güncel Kılavuz")
    else:
        for t in terms:
            ideas.append(f"{t} in 2025: Rules, Costs & Step‑by‑Step Guide")
            ideas.append(f"Everything You Need to Know About {t} (2025)")
            ideas.append(f"How to Do {t}: A Practical Checklist")
            ideas.append(f"{t} Mistakes to Avoid (+Pro Tips)")
            ideas.append(f"{t} Cost Breakdown: Fees, Timelines, FAQs")
        if not terms:
            ideas.append(f"{seed} in 2025: Complete Guide")

    # keep unique & trimmed to requested count
    seen = set(); out = []
    for i in ideas:
        j = i.strip()
        if j.lower() not in seen:
            seen.add(j.lower()); out.append(j)
    return out[:limit]


def make_outline(title: str, seed: str, rising_df: pd.DataFrame, lang: str):
    # Pull 3-5 FAQs from rising queries
    faqs = []
    if isinstance(rising_df, pd.DataFrame) and not rising_df.empty:
        for row in islice(rising_df.sort_values(by="value", ascending=False).itertuples(), 0, 5):
            q = getattr(row, "query", ""); faqs.append(_norm(q))

    if lang == "Turkish":
        sections = [
            ("Overview", f"Kısa Özet: {seed} konusu 2025'te neden önemli?"),
            ("Regulations", "Güncel mevzuat / resmi kaynakların özeti"),
            ("Steps", "Adım adım süreç (kontrol listesi)"),
            ("Costs", "Ücretler, süreler ve gizli maliyetler"),
            ("Tips", "Sık yapılan hatalar ve pratik öneriler"),
            ("Cities/Regions", "Büyük şehirlerde durum (İstanbul, Antalya, Ankara vb.)"),
            ("FAQ", "Sık sorulan sorular"),
        ]
        outline = [f"## {title}", "", "### 1) Kısa Özet", sections[0][1],
                   "", "### 2) Güncel Mevzuat", sections[1][1],
                   "", "### 3) Adım Adım Süreç", "- Adım 1\n- Adım 2\n- Adım 3",
                   "", "### 4) Ücretler & Süreler", sections[3][1],
                   "", "### 5) Sık Hatalar & İpuçları", sections[4][1],
                   "", "### 6) Şehirlere Göre Notlar", sections[5][1],
                   "", "### 7) SSS",
                  ]
        for f in faqs: outline.append(f"- {f}?")
    else:
        sections = [
            ("Overview", f"Quick intro: why {seed} matters in 2025"),
            ("Regulations", "Latest rules / official sources"),
            ("Steps", "Step-by-step checklist"),
            ("Costs", "Fees, timelines, hidden costs"),
            ("Tips", "Common mistakes & pro tips"),
            ("Cities/Regions", "Notes for major cities (Istanbul, Antalya, Ankara)"),
            ("FAQ", "Frequently Asked Questions"),
        ]
        outline = [f"## {title}", "", "### 1) Overview", sections[0][1],
                   "", "### 2) Latest Regulations", sections[1][1],
                   "", "### 3) Step-by-Step", "- Step 1\n- Step 2\n- Step 3",
                   "", "### 4) Costs & Timelines", sections[3][1],
                   "", "### 5) Mistakes & Tips", sections[4][1],
                   "", "### 6) City Notes", sections[5][1],
                   "", "### 7) FAQ",
                  ]
        for f in faqs: outline.append(f"- {f}?")

    return "\n".join(outline)


if run and seed.strip():
    data = fetch_trends(seed.strip(), geo.strip(), timeframe, lang)

    # Suggestions
    sugg_df = pd.DataFrame(data.get("suggestions", []))

    # Related queries
    top_df = data.get("top")
    rising_df = data.get("rising")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("🔍 Suggestions (autocomplete)")
        if sugg_df is not None and not sugg_df.empty:
            st.dataframe(sugg_df[["title", "type"]])
        else:
            st.info("No suggestions returned.")

        st.subheader("🔥 Rising Queries")
        if isinstance(rising_df, pd.DataFrame) and not rising_df.empty:
            st.dataframe(rising_df)
            st.download_button(
                "Download rising.csv",
                rising_df.to_csv(index=False).encode("utf-8"),
                file_name="rising.csv",
                mime="text/csv",
            )
        else:
            st.info("No rising queries.")

    with c2:
        st.subheader("🏆 Top Queries")
        if isinstance(top_df, pd.DataFrame) and not top_df.empty:
            st.dataframe(top_df)
            st.download_button(
                "Download top.csv",
                top_df.to_csv(index=False).encode("utf-8"),
                file_name="top.csv",
                mime="text/csv",
            )
        else:
            st.info("No top queries.")

    # Titles
    st.subheader("📝 Generated Blog Title Ideas")
    titles_from_rising = make_title_variations(seed, rising_df, gen_lang, limit=max_titles)
    titles_from_top = make_title_variations(seed, top_df, gen_lang, limit=max_titles)

    # merge unique
    unique_titles = []
    seen = set()
    for t in titles_from_rising + titles_from_top:
        if t.lower() not in seen:
            seen.add(t.lower()); unique_titles.append(t)
    unique_titles = unique_titles[:max_titles]

    if unique_titles:
        st.write("\n".join([f"- {t}" for t in unique_titles]))
        # pick one to outline
        picked = st.selectbox("Create outline for:", unique_titles)
        if picked:
            outline_md = make_outline(picked, seed, rising_df, gen_lang)
            st.subheader("📄 Outline")
            st.markdown(outline_md)
            st.download_button(
                "Download outline.md",
                outline_md.encode("utf-8"),
                file_name="outline.md",
                mime="text/markdown",
            )
    else:
        st.info("No titles generated. Try a broader seed or different timeframe.")

    # Interest charts (optional, simple tables here to keep dependencies minimal)
    st.subheader("📈 Interest Over Time (table)")
    iot = data.get("iot")
    if isinstance(iot, pd.DataFrame) and not iot.empty:
        st.dataframe(iot.drop(columns=["isPartial"]) if "isPartial" in iot.columns else iot)
    else:
        st.info("No time series data.")

    st.subheader("🗺️ Interest By Region (table)")
    ibr = data.get("ibr")
    if isinstance(ibr, pd.DataFrame) and not ibr.empty:
        st.dataframe(ibr.sort_values(by=seed, ascending=False))
    else:
        st.info("No regional data.")

else:
    st.info("Enter a seed keyword and click Run.")

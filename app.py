import streamlit as st
import pandas as pd
import html
from io import BytesIO
import json
from pathlib import Path
import re
import unicodedata

import altair as alt


# ============================================================
# NASTAVENIE STRÁNKY
# ============================================================

st.set_page_config(
    page_title="Výdavky obce Rastislavice",
    page_icon="€",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# ============================================================
# FARBY
# ============================================================

BACKGROUND = "#E4EBDD"
GREEN = "#2F5D50"
CREAM = "#F7FAF4"
CREAM_DARK = "#EDF3E9"
BORDER = "#B8C9B4"
TEXT = "#2E4038"
MUTED = "#65746C"


# ============================================================
# POMOCNÉ FUNKCIE
# ============================================================

def format_eur(value):

    if pd.isna(value):
        return "—"

    formatted = f"{float(value):,.2f}"

    formatted = (
        formatted
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", " ")
    )

    return f"{formatted} €"


def format_number(value):

    if pd.isna(value):
        return "—"

    return f"{int(value):,}".replace(",", " ")


def clean_invoice_number(value):

    if pd.isna(value):
        return ""

    try:
        return str(int(float(value)))

    except Exception:
        return str(value)


# ============================================================
# NAČÍTANIE DÁT
# ============================================================

@st.cache_data
def load_data(workbook_bytes):

    df = pd.read_excel(BytesIO(workbook_bytes))

    required_columns = [
        "Dátum zverejnenia",
        "Číslo faktúry",
        "Popis plnenia",
        "Cena (EUR)",
        "Dodávateľ",
        "Kategória",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:

        raise ValueError(
            "V Exceli chýbajú stĺpce: "
            + ", ".join(missing_columns)
        )

    df["Dátum zverejnenia"] = pd.to_datetime(
        df["Dátum zverejnenia"],
        dayfirst=True,
        errors="coerce"
    )

    df["Cena (EUR)"] = pd.to_numeric(
        df["Cena (EUR)"],
        errors="coerce"
    )

    df["Číslo faktúry"] = (
        df["Číslo faktúry"]
        .apply(clean_invoice_number)
    )

    df["Kategória"] = (
        df["Kategória"]
        .fillna("Bez kategórie")
        .astype(str)
        .str.strip()
    )

    df["Dodávateľ"] = (
        df["Dodávateľ"]
        .fillna("Neuvedený dodávateľ")
        .astype(str)
        .str.strip()
    )

    df["Popis plnenia"] = (
        df["Popis plnenia"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    df["Mesiac"] = (
        df["Dátum zverejnenia"]
        .dt.month
    )

    return df


try:

    workbook_bytes = Path(__file__).with_name("Faktury 2026.xlsx").read_bytes()
    df = load_data(workbook_bytes)

except Exception as error:

    st.error(
        "Nepodarilo sa načítať súbor Faktury 2026.xlsx."
    )

    st.exception(error)

    st.stop()


# ============================================================
# VZHĽAD
# ============================================================

st.markdown(
    f"""
    <style>

    .stApp {{
        background:
            linear-gradient(
                180deg,
                #EDF3E9 0%,
                {BACKGROUND} 38%,
                {BACKGROUND} 100%
            );
        color: {TEXT};
    }}

    .block-container {{
        max-width: 1160px;
        padding-top: 3.5rem;
        padding-bottom: 4rem;
    }}

    h1, h2, h3 {{
        color: {GREEN} !important;
    }}

    .finance-icon {{
        width: 88px;
        height: 88px;
        border: 4px solid {GREEN};
        border-radius: 50%;
        display: flex;
        justify-content: center;
        align-items: center;
        margin: 0.2rem auto 0.7rem auto;
        color: {GREEN};
        font-size: 3.3rem;
        font-weight: 800;
        line-height: 1;
        font-family: Arial, sans-serif;
        box-sizing: border-box;
    }}

    .main-title {{
        text-align: center;
        color: {GREEN};
        font-weight: 800;
        font-size: clamp(2rem, 5vw, 3rem);
        line-height: 1.1;
        letter-spacing: -0.035em;
        margin-top: 0.2rem;
        margin-bottom: 0.4rem;
    }}

    .main-subtitle {{
        max-width: 720px;
        margin: 0 auto 1.2rem auto;
        text-align: center;
        color: {MUTED};
        font-size: 1rem;
        line-height: 1.6;
    }}

    .section-title {{
        color: {GREEN};
        font-size: 1.55rem;
        font-weight: 800;
        margin-top: 1rem;
        margin-bottom: 0.2rem;
    }}

    .section-description {{
        color: {MUTED};
        font-size: 0.95rem;
        line-height: 1.5;
        margin-bottom: 1rem;
    }}

    [data-testid="stMetric"] {{
        background:
            linear-gradient(
                145deg,
                #FBFDF9,
                {CREAM_DARK}
            );
        border: 1px solid {BORDER};
        border-radius: 18px;
        padding: 1rem 1.15rem;
        min-height: 115px;
        box-shadow:
            0 8px 22px rgba(47, 93, 80, 0.08),
            inset 0 1px 0 rgba(255,255,255,0.9);
    }}

    [data-testid="stMetricLabel"] {{
        color: {MUTED};
        font-weight: 600;
    }}

    [data-testid="stMetricValue"] {{
        color: {GREEN};
        font-weight: 800;
    }}

    div[data-baseweb="select"] > div {{
        background-color: {CREAM} !important;
        border-color: {BORDER} !important;
        border-radius: 12px !important;
    }}

    div[data-baseweb="input"] > div {{
        background-color: {CREAM} !important;
        border-color: {BORDER} !important;
        border-radius: 12px !important;
    }}

    input {{
        color: {TEXT} !important;
    }}

    [data-testid="stExpander"] {{
        background-color: rgba(247,250,244,0.96);
        border: 1px solid {BORDER};
        border-radius: 14px;
        margin-bottom: 0.55rem;
        box-shadow:
            0 3px 10px rgba(47,93,80,0.05);
    }}

    [data-testid="stExpander"] summary {{
        color: {TEXT};
        font-weight: 600;
    }}

    .invoice-title {{
        margin: 0;
        font-size: 1.12rem;
        font-weight: 720;
        color: {GREEN};
        overflow-wrap: anywhere;
    }}
    .invoice-amount {{
        font-weight: 750;
        color: {GREEN};
        white-space: nowrap;
    }}

    .category-badge {{
        display: inline-block;
        background-color: {CREAM_DARK};
        color: {GREEN};
        border: 1px solid {BORDER};
        border-radius: 999px;
        padding: 0.27rem 0.7rem;
        margin-top: 0.4rem;
        font-size: 0.82rem;
        font-weight: 700;
    }}

    .footer {{
        text-align: center;
        color: {MUTED};
        font-size: 0.82rem;
        margin-top: 2.5rem;
        padding-top: 1rem;
        border-top:
            1px solid
            rgba(47,93,80,0.16);
    }}

    hr {{
        border-color:
            rgba(47,93,80,0.15);
    }}

    @media (max-width: 700px) {{

        .block-container {{
            padding-left: 1rem;
            padding-right: 1rem;
            padding-top: 2.5rem;
        }}

        .finance-icon {{
            width: 72px;
            height: 72px;
            font-size: 2.7rem;
            border-width: 3px;
        }}

        .main-title {{
            font-size: 2rem;
        }}

        .main-subtitle {{
            font-size: 0.92rem;
        }}

        .section-title {{
            font-size: 1.35rem;
        }}

    }}

    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# IKONA FINANCIÍ
# ============================================================

st.markdown(
    '<div class="finance-icon">€</div>',
    unsafe_allow_html=True
)


# ============================================================
# HLAVIČKA
# ============================================================

st.markdown(
    '<div class="main-title">Výdavky obce Rastislavice</div>',
    unsafe_allow_html=True
)


PUBLIC_INVOICES = (
    "https://www.obecrastislavice.sk/urad/povinne-zverejnovanie/"
    "zmluvy-faktury/faktury.html"
)
DETAIL_LINK = re.compile(
    r"https://www\.obecrastislavice\.sk/urad/povinne-zverejnovanie/"
    r"zmluvy-faktury/faktura-[^/?#]+-\d+\.html"
)
PAGE_SIZE = 20
MONTHS = (
    "Všetky mesiace", "Január", "Február", "Marec", "Apríl", "Máj", "Jún",
    "Júl", "August", "September", "Október", "November", "December",
)


def format_date(value):
    return f"{value.day}. {value.month}. {value.year}" if pd.notna(value) else "Neuvedený"


def search_key(text):
    return "".join(
        c for c in unicodedata.normalize("NFKD", str(text).casefold())
        if not unicodedata.combining(c)
    )


def invoice_description(value):
    # Expand the municipal abbreviation without reclassifying the invoice.
    return re.sub(
        r"^vývoz KO\b", "Vývoz komunálneho odpadu", value, flags=re.IGNORECASE
    )


@st.cache_data
def load_invoice_sources():
    try:
        raw = json.loads(Path(__file__).with_name("invoice_sources.json").read_text(
            encoding="utf-8"
        ))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    return {
        number: url for number, url in raw.items()
        if isinstance(url, str) and DETAIL_LINK.fullmatch(url)
    }


def reset_page():
    st.session_state.invoice_page = 1


def choose_page(step):
    st.session_state.invoice_page += step


with st.expander(
    "O údajoch v aplikácii",
    icon=":material/info:"
):

    st.markdown(
        """
        **Zdroj údajov:** faktúry zverejnené obcou Rastislavice.

        Aplikácia slúži na jednoduchšie vyhľadávanie
        a zobrazenie verejne dostupných údajov.

        **Hodnota zverejnených faktúr nepredstavuje
        automaticky aktuálne čerpanie rozpočtu obce.**

        **Kategórie boli doplnené pre jednoduchšiu orientáciu občanov.
        Nejde o oficiálnu ekonomickú klasifikáciu obce.
        Zaradenie jednotlivých faktúr bolo vytvorené manuálne
        a napriek snahe o čo najväčšiu presnosť sa môže vyskytnúť chyba.**

        **Poznámka:** Faktúry s číslom začínajúcim
        na rok 2025 boli zverejnené v roku 2026.
        """
    )

st.markdown("Sumy sú hodnoty zverejnených faktúr, nie potvrdené úhrady.")
st.download_button(
    "Stiahnuť všetky faktúry (Excel)",
    data=workbook_bytes,
    file_name="Faktury 2026.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    icon=":material/download:",
    on_click="ignore",
)


query = st.text_input(
    "Vyhľadať faktúru",
    placeholder="Napr. Brantner, vývoz odpadu alebo číslo faktúry",
    icon=":material/search:",
    on_change=reset_page,
)
month_col, category_col, supplier_col = st.columns(3)
with month_col:
    month = st.selectbox("Mesiac zverejnenia", MONTHS, on_change=reset_page)
with category_col:
    category = st.selectbox(
        "Kategória", [None, *sorted(df["Kategória"].unique())],
        format_func=lambda value: value if value is not None else "Všetky kategórie",
        on_change=reset_page,
    )
with supplier_col:
    supplier = st.selectbox(
        "Dodávateľ", [None, *sorted(df["Dodávateľ"].unique())],
        format_func=lambda value: value if value is not None else "Všetci dodávatelia",
        on_change=reset_page,
    )

filtered = df
if month != MONTHS[0]:
    filtered = filtered[filtered["Mesiac"] == MONTHS.index(month)]
if category is not None:
    filtered = filtered[filtered["Kategória"] == category]
if supplier is not None:
    filtered = filtered[filtered["Dodávateľ"] == supplier]
terms = search_key(query).split()
if terms and not filtered.empty:
    fields = filtered[["Popis plnenia", "Dodávateľ", "Číslo faktúry", "Kategória"]]
    normalized = fields.agg(" ".join, axis=1).map(search_key)
    expanded = filtered["Popis plnenia"].map(invoice_description).map(search_key)
    available_text = normalized + " " + expanded
    filtered = filtered[available_text.map(lambda text: all(term in text for term in terms))]

count = len(filtered)
st.caption(f"Mesiac zverejnenia: {month.lower()}. Súhrn, grafy a zoznam používajú rovnaký výber.")
total_col, count_col, suppliers_col = st.columns(3)
total_col.metric("Hodnota vybraných faktúr", format_eur(filtered["Cena (EUR)"].sum(min_count=1)) if count else "0,00 €")
count_col.metric("Počet faktúr", format_number(count))
suppliers_col.metric("Počet dodávateľov", format_number(filtered["Dodávateľ"].nunique()))

invoices_tab, charts_tab = st.tabs(["Faktúry", "Grafy"])

with invoices_tab:
    if filtered.empty:
        st.info("Pre zvolené podmienky sa nenašla žiadna faktúra. Skúste upraviť filtre.")
    else:
        filtered = filtered.sort_values(
            ["Dátum zverejnenia", "Číslo faktúry"],
            ascending=False, kind="stable",
        )
        links = load_invoice_sources()
        page_count = (count + PAGE_SIZE - 1) // PAGE_SIZE
        page = min(max(st.session_state.get("invoice_page", 1), 1), page_count)
        st.session_state.invoice_page = page
        start = (page - 1) * PAGE_SIZE
        stop = min(start + PAGE_SIZE, count)
        st.caption(
            f"Zobrazené faktúry {start + 1} až {stop} z {format_number(count)} "
            f"(strana {page} z {page_count})"
        )

        for _, row in filtered.iloc[start:stop].iterrows():
            number = row["Číslo faktúry"]
            description = invoice_description(row["Popis plnenia"]) or "Bez popisu"
            with st.container(border=True):
                st.markdown(
                    f'<h3 class="invoice-title">{html.escape(description)}</h3>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'{html.escape(row["Dodávateľ"])} · '
                    f'<span class="invoice-amount">{html.escape(format_eur(row["Cena (EUR)"]))}</span>',
                    unsafe_allow_html=True,
                )
                st.caption(
                    f'Zverejnené: {format_date(row["Dátum zverejnenia"])} · '
                    f'Faktúra č. {number or "neuvedené"} · {row["Kategória"]}'
                )
                detail_url = links.get(number)
                if detail_url:
                    st.link_button("Overiť na webe obce", detail_url)
                else:
                    st.link_button("Vyhľadať v zozname obce", PUBLIC_INVOICES)

        if page_count > 1:
            prev_col, next_col = st.columns(2)
            prev_col.button(
                "Predchádzajúcich 20", disabled=page <= 1,
                on_click=choose_page, args=(-1,), width="stretch",
            )
            next_col.button(
                "Ďalších 20", disabled=page >= page_count,
                on_click=choose_page, args=(1,), width="stretch",
            )


def show_chart(group, title, *, limit=None):
    value_label = "Hodnota faktúr"
    summary = (
        filtered.groupby(group)["Cena (EUR)"].sum(min_count=1)
        .dropna().sort_values(ascending=False).rename(value_label).reset_index()
    )
    if limit is not None:
        summary = summary.head(limit)
    st.subheader(title)
    if summary.empty:
        st.info("Pre tento výber nie sú k dispozícii číselné sumy.")
        return
    summary["Suma v EUR"] = summary[value_label].map(format_eur)
    chart = alt.Chart(summary).mark_bar(color=GREEN).encode(
        x=alt.X(f"{value_label}:Q", title="Hodnota faktúr (€)"),
        y=alt.Y(f"{group}:N", sort=summary[group].tolist(), title=None),
        tooltip=[alt.Tooltip(f"{group}:N"), alt.Tooltip("Suma v EUR:N")],
    ).properties(height=max(90, 22 * len(summary)))
    st.altair_chart(chart, width="stretch")
    with st.expander("Zobraziť hodnoty v tabuľke"):
        st.dataframe(
            summary[[group, value_label]], hide_index=True, width="stretch",
            column_config={value_label: st.column_config.NumberColumn(format="%.2f €")},
        )


with charts_tab:
    if not count:
        st.info("Po úprave filtrov sa tu zobrazia prehľady k nájdeným faktúram.")
    else:
        show_chart("Kategória", "Hodnota faktúr podľa kategórií")
        show_chart("Dodávateľ", "Dodávatelia s najvyššou hodnotou faktúr", limit=10)

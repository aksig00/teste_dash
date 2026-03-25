import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="Dashboard Ações e FIIs", layout="wide")

# ── Estilo global ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
[data-testid="stMetricValue"] { font-size: 1.4rem; font-weight: 600; }
[data-testid="stMetricLabel"] { font-size: 0.8rem; color: #888; }
</style>
""", unsafe_allow_html=True)


# ── Carregamento de dados ──────────────────────────────────────────────────────
@st.cache_data
def carregar_base():
    base_path = Path(__file__).parent / "base_dashboard.xlsx"

    df_acao = pd.read_excel(base_path, sheet_name="acoes")
    df_fii  = pd.read_excel(base_path, sheet_name="fiis")

    if "Valor Bruto" in df_acao.columns and "Notional" not in df_acao.columns:
        df_acao = df_acao.rename(columns={"Valor Bruto": "Notional"})

    if "Valor Bruto" in df_fii.columns and "Notional" not in df_fii.columns:
        df_fii = df_fii.rename(columns={"Valor Bruto": "Notional"})

    for col in ["Quantidade", "Preço Mercado", "Preço Médio", "Notional"]:
        if col in df_acao.columns:
            df_acao[col] = pd.to_numeric(df_acao[col], errors="coerce")

    for col in ["Quantidade", "Preço Mercado", "Preço Médio", "Notional"]:
        if col in df_fii.columns:
            df_fii[col] = pd.to_numeric(df_fii[col], errors="coerce")

    return df_acao, df_fii


df_acao, df_fii = carregar_base()


# ── Helpers ────────────────────────────────────────────────────────────────────
def fmt_moeda(valor):
    try:
        return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return "R$ 0,00"


def filtros_sidebar(df, key, col_categoria):
    st.sidebar.divider()
    st.sidebar.subheader(f"Filtros — {key}")

    produtos = ["Todos"] + sorted(df["Produto"].dropna().astype(str).unique().tolist())
    prod_sel = st.sidebar.selectbox(f"Produto ({key})", produtos, key=f"prod_{key}")

    cats = ["Todos"] + sorted(df[col_categoria].dropna().astype(str).unique().tolist())
    cat_sel = st.sidebar.selectbox(f"{col_categoria} ({key})", cats, key=f"cat_{key}")

    if "Indústria" in df.columns:
        industrias = ["Todos"] + sorted(df["Indústria"].dropna().astype(str).unique().tolist())
        ind_sel = st.sidebar.selectbox(f"Indústria ({key})", industrias, key=f"ind_{key}")
    else:
        ind_sel = "Todos"

    contas = sorted(df["Conta"].dropna().astype(str).unique().tolist())
    contas_sel = st.sidebar.multiselect(f"Conta ({key})", contas, key=f"conta_{key}")

    nomes = sorted(df["Nome"].dropna().astype(str).unique().tolist())
    nomes_sel = st.sidebar.multiselect(f"Nome ({key})", nomes, key=f"nome_{key}")

    df_f = df.copy()

    if prod_sel != "Todos":
        df_f = df_f[df_f["Produto"].astype(str) == prod_sel]

    if cat_sel != "Todos":
        df_f = df_f[df_f[col_categoria].astype(str) == cat_sel]

    if "Indústria" in df_f.columns and ind_sel != "Todos":
        df_f = df_f[df_f["Indústria"].astype(str) == ind_sel]

    if contas_sel:
        df_f = df_f[df_f["Conta"].astype(str).isin(contas_sel)]

    if nomes_sel:
        df_f = df_f[df_f["Nome"].astype(str).isin(nomes_sel)]

    return df_f


CORES = px.colors.qualitative.Set2


# ── Aba Ações ──────────────────────────────────────────────────────────────────
def aba_acoes(df):
    df_f = filtros_sidebar(df, "Ações", "Setor")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Posições", len(df_f))
    c2.metric("Contas", df_f["Conta"].nunique())
    c3.metric("Pessoas", df_f["Nome"].nunique())
    c4.metric("Qtd Total", f"{df_f['Quantidade'].fillna(0).sum():,.0f}")
    c5.metric("Notional Total", fmt_moeda(df_f["Notional"].fillna(0).sum()))

    st.divider()

    col1, col2 = st.columns(2)

    by_prod = (
        df_f.groupby("Produto", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
        .head(20)
    )
    fig1 = px.bar(
        by_prod,
        x="Produto",
        y="Notional",
        title="Valor bruto por produto",
        color="Produto",
        color_discrete_sequence=CORES,
        labels={"Notional": "R$"}
    )
    fig1.update_layout(showlegend=False, xaxis_tickangle=-40)
    col1.plotly_chart(fig1, use_container_width=True)

    by_setor = (
        df_f.groupby("Setor", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
        .head(15)
    )
    fig2 = px.bar(
        by_setor,
        x="Setor",
        y="Notional",
        title="Valor bruto por setor",
        color="Setor",
        color_discrete_sequence=CORES,
        labels={"Notional": "R$"}
    )
    fig2.update_layout(showlegend=False, xaxis_tickangle=-40)
    col2.plotly_chart(fig2, use_container_width=True)

    col3, col4 = st.columns(2)

    by_nome = (
        df_f.groupby("Nome", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
    )
    fig3 = px.pie(
        by_nome,
        names="Nome",
        values="Notional",
        title="Distribuição por pessoa",
        color_discrete_sequence=CORES,
        hole=0.4
    )
    col3.plotly_chart(fig3, use_container_width=True)

    by_conta = (
        df_f.groupby("Conta", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
    )
    by_conta["Conta"] = by_conta["Conta"].astype(str)
    fig4 = px.bar(
        by_conta,
        x="Conta",
        y="Notional",
        title="Valor bruto por conta",
        color="Conta",
        color_discrete_sequence=CORES,
        labels={"Notional": "R$"}
    )
    fig4.update_layout(showlegend=False)
    col4.plotly_chart(fig4, use_container_width=True)

    st.subheader("Dados filtrados — Ações")
    st.dataframe(
        df_f.style.format({
            "Notional": "R$ {:,.2f}",
            "Preço Mercado": "R$ {:,.2f}",
            "Preço Médio": "R$ {:,.2f}",
        }),
        use_container_width=True
    )

    csv = df_f.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "⬇ Baixar CSV — Ações",
        data=csv,
        file_name="acoes_filtradas.csv",
        mime="text/csv"
    )


# ── Aba FIIs ───────────────────────────────────────────────────────────────────
def aba_fiis(df):
    df_f = filtros_sidebar(df, "FIIs", "Segmento")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Posições", len(df_f))
    c2.metric("Contas", df_f["Conta"].nunique())
    c3.metric("Pessoas", df_f["Nome"].nunique())
    c4.metric("Qtd Total", f"{df_f['Quantidade'].fillna(0).sum():,.0f}")
    c5.metric("Notional Total", fmt_moeda(df_f["Notional"].fillna(0).sum()))

    st.divider()

    col1, col2 = st.columns(2)

    by_prod = (
        df_f.groupby("Produto", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
        .head(20)
    )
    fig1 = px.bar(
        by_prod,
        x="Produto",
        y="Notional",
        title="Notional por produto",
        color="Produto",
        color_discrete_sequence=CORES,
        labels={"Notional": "R$"}
    )
    fig1.update_layout(showlegend=False, xaxis_tickangle=-40)
    col1.plotly_chart(fig1, use_container_width=True)

    by_seg = (
        df_f.groupby("Segmento", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
    )
    fig2 = px.bar(
        by_seg,
        x="Segmento",
        y="Notional",
        title="Notional por segmento",
        color="Segmento",
        color_discrete_sequence=CORES,
        labels={"Notional": "R$"}
    )
    fig2.update_layout(showlegend=False, xaxis_tickangle=-40)
    col2.plotly_chart(fig2, use_container_width=True)

    col3, col4 = st.columns(2)

    by_nome = (
        df_f.groupby("Nome", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
    )
    fig3 = px.pie(
        by_nome,
        names="Nome",
        values="Notional",
        title="Distribuição por pessoa",
        color_discrete_sequence=CORES,
        hole=0.4
    )
    col3.plotly_chart(fig3, use_container_width=True)

    by_conta = (
        df_f.groupby("Conta", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
    )
    by_conta["Conta"] = by_conta["Conta"].astype(str)
    fig4 = px.bar(
        by_conta,
        x="Conta",
        y="Notional",
        title="Notional por conta",
        color="Conta",
        color_discrete_sequence=CORES,
        labels={"Notional": "R$"}
    )
    fig4.update_layout(showlegend=False)
    col4.plotly_chart(fig4, use_container_width=True)

    st.subheader("Dados filtrados — FIIs")
    st.dataframe(
        df_f.style.format({
            "Notional": "R$ {:,.2f}",
            "Preço Mercado": "R$ {:,.2f}",
            "Preço Médio": "R$ {:,.2f}",
        }),
        use_container_width=True
    )

    csv = df_f.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "⬇ Baixar CSV — FIIs",
        data=csv,
        file_name="fiis_filtrados.csv",
        mime="text/csv"
    )


# ── App principal ──────────────────────────────────────────────────────────────
st.title("Dashboard de Ações e FIIs")

aba1, aba2 = st.tabs(["📈 Ações", "🏢 FIIs"])

with aba1:
    aba_acoes(df_acao)

with aba2:
    aba_fiis(df_fii)
    aba_acoes(df_acao)

with aba2:
    aba_fiis(df_fii)

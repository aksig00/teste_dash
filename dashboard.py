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

    # criar Notional se não existir
    if "Valor Bruto" in df_acao.columns and "Notional" not in df_acao.columns:
        df_acao["Notional"] = pd.to_numeric(df_acao["Valor Bruto"], errors="coerce")

    if "Valor Bruto" in df_fii.columns and "Notional" not in df_fii.columns:
        df_fii["Notional"] = pd.to_numeric(df_fii["Valor Bruto"], errors="coerce")

    # garantir numéricos
    for col in ["Quantidade", "Preço Mercado", "Preço Médio", "Notional"]:
        if col in df_acao.columns:
            df_acao[col] = pd.to_numeric(df_acao[col], errors="coerce")

        if col in df_fii.columns:
            df_fii[col] = pd.to_numeric(df_fii[col], errors="coerce")

    return df_acao, df_fii


def estilizar_fig(fig):
    fig.update_layout(
        template="plotly_white",
        title_x=0.02,
        margin=dict(l=20, r=20, t=60, b=20),
        height=420
    )
    fig.update_yaxes(tickprefix="R$ ", separatethousands=True)
    return fig




# ── Helpers ────────────────────────────────────────────────────────────────────
def fmt_moeda(valor):
    try:
        return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except:
        return "R$ 0,00"

def filtros_sidebar(df, nome_aba, coluna_categoria):
    st.sidebar.header(f"Filtros — {nome_aba}")

    df_f = df.copy()

    # =========================
    # PRODUTO
    # =========================
    if "Produto" in df_f.columns:
        produtos = sorted(df_f["Produto"].dropna().astype(str).unique())
        sel_prod = st.sidebar.multiselect(
            "Produto",
            produtos
        )
        if sel_prod:
            df_f = df_f[df_f["Produto"].astype(str).isin(sel_prod)]

    # =========================
    # CATEGORIA (Setor / Segmento)
    # =========================
    if coluna_categoria in df_f.columns:
        categorias = sorted(df_f[coluna_categoria].dropna().astype(str).unique())
        sel_cat = st.sidebar.multiselect(
            coluna_categoria,
            categorias
        )
        if sel_cat:
            df_f = df_f[df_f[coluna_categoria].astype(str).isin(sel_cat)]

    # =========================
    # INDÚSTRIA
    # =========================
    if "Indústria" in df_f.columns:
        industrias = sorted(df_f["Indústria"].dropna().astype(str).unique())
        sel_ind = st.sidebar.multiselect(
            "Indústria",
            industrias
        )
        if sel_ind:
            df_f = df_f[df_f["Indústria"].astype(str).isin(sel_ind)]

    # =========================
    # CONTA
    # =========================
    if "Conta" in df_f.columns:
        contas = sorted(df_f["Conta"].dropna().astype(str).unique())
        sel_conta = st.sidebar.multiselect(
            "Conta",
            contas
        )
        if sel_conta:
            df_f = df_f[df_f["Conta"].astype(str).isin(sel_conta)]

    # =========================
    # CLIENTE
    # =========================
    if "Nome" in df_f.columns:
        nomes = sorted(df_f["Nome"].dropna().astype(str).unique())
        sel_nome = st.sidebar.multiselect(
            "Cliente",
            nomes
        )
        if sel_nome:
            df_f = df_f[df_f["Nome"].astype(str).isin(sel_nome)]

    return df_f

CORES = px.colors.qualitative.Set2


# ── Aba Ações ──────────────────────────────────────────────────────────────────
def aba_acoes(df):
    df_f = filtros_sidebar(df, "Ações", "Setor").copy()

    # KPIs
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Posições", len(df_f))
    c2.metric("Contas", df_f["Conta"].nunique())
    c3.metric("Clientes", df_f["Nome"].nunique())
    c4.metric("Qtd Total", f"{df_f['Quantidade'].fillna(0).sum():,.0f}")
    c5.metric("Notional Total", fmt_moeda(df_f["Notional"].fillna(0).sum()))

    st.divider()

    # =========================
    # GRÁFICOS
    # =========================

    col1, col2 = st.columns(2)

    # TOP PRODUTOS
    top_prod = (
        df_f.groupby("Produto", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
        .head(15)
    )

    fig1 = px.bar(
        top_prod,
        x="Produto",
        y="Notional",
        text_auto=".2s",
        title="Top 15 ações por notional"
    )
    fig1 = estilizar_fig(fig1)
    fig1.update_xaxes(tickangle=-35)
    col1.plotly_chart(fig1, use_container_width=True)

    # SETORES
    top_setor = (
        df_f.groupby("Setor", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
        .head(10)
    )

    fig2 = px.bar(
        top_setor,
        x="Setor",
        y="Notional",
        text_auto=".2s",
        title="Top setores por notional"
    )
    fig2 = estilizar_fig(fig2)
    fig2.update_xaxes(tickangle=-30)
    col2.plotly_chart(fig2, use_container_width=True)

    col3, col4 = st.columns(2)

    # CLIENTES
    top_nome = (
        df_f.groupby("Nome", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
        .head(15)
    )

    fig3 = px.bar(
        top_nome,
        x="Nome",
        y="Notional",
        text_auto=".2s",
        title="Top 15 clientes por notional"
    )
    fig3 = estilizar_fig(fig3)
    fig3.update_xaxes(tickangle=-35)
    col3.plotly_chart(fig3, use_container_width=True)

    # PREÇO MÉDIO vs MERCADO
    comp_preco = (
        df_f.groupby("Produto", as_index=False)[["Preço Mercado", "Preço Médio"]]
        .mean()
        .sort_values("Preço Mercado", ascending=False)
        .head(15)
    )

    comp_preco_melt = comp_preco.melt(
        id_vars="Produto",
        value_vars=["Preço Mercado", "Preço Médio"],
        var_name="Tipo",
        value_name="Preço"
    )

    fig4 = px.bar(
        comp_preco_melt,
        x="Produto",
        y="Preço",
        color="Tipo",
        barmode="group",
        text_auto=".2f",
        title="Preço Mercado vs Preço Médio"
    )

    fig4.update_layout(template="plotly_white", height=420)
    fig4.update_yaxes(tickprefix="R$ ")
    fig4.update_xaxes(tickangle=-35)

    col4.plotly_chart(fig4, use_container_width=True)

    # =========================
    # TABELA
    # =========================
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
    df_f = filtros_sidebar(df, "FIIs", "Segmento").copy()

    # KPIs
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Posições", len(df_f))
    c2.metric("Contas", df_f["Conta"].nunique())
    c3.metric("Clientes", df_f["Nome"].nunique())
    c4.metric("Qtd Total", f"{df_f['Quantidade'].fillna(0).sum():,.0f}")
    c5.metric("Notional Total", fmt_moeda(df_f["Notional"].fillna(0).sum()))

    st.divider()

    col1, col2 = st.columns(2)

    # TOP FIIs
    top_prod = (
        df_f.groupby("Produto", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
        .head(15)
    )

    fig1 = px.bar(
        top_prod,
        x="Produto",
        y="Notional",
        text_auto=".2s",
        title="Top 15 FIIs por notional"
    )
    fig1 = estilizar_fig(fig1)
    fig1.update_xaxes(tickangle=-35)
    col1.plotly_chart(fig1, use_container_width=True)

    # SEGMENTO
    top_segmento = (
        df_f.groupby("Segmento", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
    )

    fig2 = px.bar(
        top_segmento,
        x="Segmento",
        y="Notional",
        text_auto=".2s",
        title="Segmentos por notional"
    )
    fig2 = estilizar_fig(fig2)
    fig2.update_xaxes(tickangle=-30)
    col2.plotly_chart(fig2, use_container_width=True)

    col3, col4 = st.columns(2)

    # CLIENTES
    top_nome = (
        df_f.groupby("Nome", as_index=False)["Notional"]
        .sum()
        .sort_values("Notional", ascending=False)
        .head(15)
    )

    fig3 = px.bar(
        top_nome,
        x="Nome",
        y="Notional",
        text_auto=".2s",
        title="Top 15 clientes por notional"
    )
    fig3 = estilizar_fig(fig3)
    fig3.update_xaxes(tickangle=-35)
    col3.plotly_chart(fig3, use_container_width=True)

    # PREÇO MÉDIO vs MERCADO
    comp_preco = (
        df_f.groupby("Produto", as_index=False)[["Preço Mercado", "Preço Médio"]]
        .mean()
        .sort_values("Preço Mercado", ascending=False)
        .head(15)
    )

    comp_preco_melt = comp_preco.melt(
        id_vars="Produto",
        value_vars=["Preço Mercado", "Preço Médio"],
        var_name="Tipo",
        value_name="Preço"
    )

    fig4 = px.bar(
        comp_preco_melt,
        x="Produto",
        y="Preço",
        color="Tipo",
        barmode="group",
        text_auto=".2f",
        title="Preço Mercado vs Preço Médio"
    )

    fig4.update_layout(template="plotly_white", height=420)
    fig4.update_yaxes(tickprefix="R$ ")
    fig4.update_xaxes(tickangle=-35)

    col4.plotly_chart(fig4, use_container_width=True)

    # =========================
    # TABELA
    # =========================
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


# =========================
# MAIN
# =========================

df_acao, df_fii = carregar_base()

tab1, tab2 = st.tabs(["📈 Ações", "🏢 FIIs"])

with tab1:
    aba_acoes(df_acao)

with tab2:
    aba_fiis(df_fii)


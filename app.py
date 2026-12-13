import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
import random

from database import init_db, carregar_dados
from scraper import sincronizar_base, BICHOS, DIAS_SEMANA, opcoes_horario_pdv_por_data, horarios_por_dia_semana
from analytics import (
    gerar_matriz_dezenas,
    top_dezenas_horario_dia,
    calcular_duques_dezena,
    top5_bichos_por_dia_semana,
    gerar_palpites_do_dia,
    gerar_palpites_cruz_dia,
    gerar_palpites_4_dezenas_por_dia_semana
)
from pdf_receipt import gerar_comprovante_pdf

st.set_page_config(page_title="PT Rio Analytics & PDV - RJ", layout="wide", page_icon="🎯")

st.markdown("""
<style>
.cupom-fiscal {
    background-color: #FFFDF0;
    color: #1A1A1A;
    font-family: 'Courier New', Courier, monospace;
    padding: 18px;
    border: 1px dashed #888;
    border-radius: 4px;
    box-shadow: 2px 4px 10px rgba(0,0,0,0.15);
    max-width: 360px;
    margin: auto;
    font-size: 13px;
    line-height: 1.4;
}
.cupom-header { text-align: center; font-weight: bold; border-bottom: 1px dashed #333; padding-bottom: 8px; margin-bottom: 8px; }
.cupom-footer { text-align: center; font-size: 11px; border-top: 1px dashed #333; padding-top: 8px; margin-top: 10px; }
.card-palpite {
    background: linear-gradient(135deg, #064e3b 0%, #022c22 100%);
    color: #f8fafc;
    padding: 16px;
    border-radius: 10px;
    border-left: 5px solid #fbbf24;
    margin-bottom: 12px;
}
.card-dia-semana {
    background: #0f172a;
    color: #f8fafc;
    padding: 12px 14px;
    border-radius: 8px;
    border-top: 4px solid #10b981;
    margin-bottom: 10px;
}
.badge-dez {
    display: inline-block;
    background: #065f46;
    color: #ecfdf5;
    border: 1px solid #34d399;
    padding: 3px 9px;
    border-radius: 6px;
    font-weight: bold;
    font-size: 15px;
    margin-right: 6px;
    margin-top: 4px;
}
</style>
""", unsafe_allow_html=True)

init_db()
if "sincronizado" not in st.session_state:
    with st.spinner("Sincronizando sorteios do PT Rio (RJ) desde 01/08/2026..."):
        barra = st.progress(0)
        def atualizar_ui(pct, data_txt):
            barra.progress(min(pct, 1.0), text=f"Verificando extração PT Rio: {data_txt}")
        novos = sincronizar_base(atualizar_ui)
        barra.empty()
        st.session_state["sincronizado"] = True
        if novos > 0:
            st.toast(f"{novos} novos registros do PT Rio importados!", icon="✅")

# --- MENU LATERAL ---
st.sidebar.title("🎯 PT Rio Control (RJ)")
st.sidebar.caption("Extrações tradicionais do Rio de Janeiro (1º ao 5º / 7º prêmio)")
menu = st.sidebar.radio(
    "Navegação",
    [
        "🔥 Mapa Quente de Dezenas",
        "🦁 Top 5 Bichos por Dia da Semana",
        "🔮 Palpites Diários (5 Bichos)",
        "🎯 Palpites de 4 Dezenas por Dia da Semana & Conferência (1º ao 5º Prêmio)",
        "👯 Análise de Duques de Dezena",
        "⏰ Horários & Dias da Semana",
        "🧾 Maquininha de Apostas (PDV)",
        "📋 Histórico de Resultados"
    ]
)

st.sidebar.markdown("---")
st.sidebar.subheader("📅 Filtro de Período")
data_min = date(2026, 8, 1)
data_max = date.today()

periodo = st.sidebar.date_input(
    "Selecione o intervalo",
    value=(data_min, data_max),
    min_value=data_min,
    max_value=data_max
)

if st.sidebar.button("🔄 Forçar Atualização Agora"):
    st.session_state.pop("sincronizado", None)
    st.rerun()

if isinstance(periodo, tuple) and len(periodo) == 2:
    dt_ini, dt_fim = periodo[0].strftime("%Y-%m-%d"), periodo[1].strftime("%Y-%m-%d")
else:
    dt_ini = dt_fim = periodo[0].strftime("%Y-%m-%d")

df = carregar_dados(dt_ini, dt_fim)

# ==========================================
# TELA 1: MAPA QUENTE DE DEZENAS
# ==========================================
if menu == "🔥 Mapa Quente de Dezenas":
    st.title("🔥 Mapa Quente de Dezenas PT Rio (00 a 99)")

    if df.empty:
        st.warning("Nenhum sorteio do PT Rio encontrado no período selecionado.")
    else:
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            filtro_premio = st.selectbox("Filtrar Prêmios", ["Todos (1º ao 7º)", "Apenas Cabeça (1º Prêmio)", "1º ao 5º Prêmio"])
        with col_f2:
            horarios_disp = ["Todos"] + sorted(df["horario"].unique().tolist())
            filtro_hora = st.selectbox("Filtrar Horário", horarios_disp)
        with col_f3:
            ordem_dias = ["Todos", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
            dias_disp = [d for d in ordem_dias if d == "Todos" or d in df["dia_semana"].unique()]
            filtro_dia = st.selectbox("Filtrar Dia da Semana", dias_disp)

        df_filtrado = df.copy()
        if filtro_premio == "Apenas Cabeça (1º Prêmio)":
            df_filtrado = df_filtrado[df_filtrado["premio"] == 1]
        elif filtro_premio == "1º ao 5º Prêmio":
            df_filtrado = df_filtrado[df_filtrado["premio"] <= 5]

        if filtro_hora != "Todos":
            df_filtrado = df_filtrado[df_filtrado["horario"] == filtro_hora]

        if filtro_dia != "Todos":
            df_filtrado = df_filtrado[df_filtrado["dia_semana"] == filtro_dia]

        matriz, annot, hover_info = gerar_matriz_dezenas(df_filtrado)

        fig = go.Figure(data=go.Heatmap(
            z=matriz,
            text=annot,
            texttemplate="%{text}",
            customdata=hover_info,
            hovertemplate="%{customdata}<extra></extra>",
            colorscale="YlOrRd",
            showscale=True
        ))
        fig.update_layout(
            title="Frequência das Dezenas PT Rio e Dia da Semana de Pico",
            xaxis=dict(showticklabels=False),
            yaxis=dict(showticklabels=False, autorange="reversed"),
            height=580
        )
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("🏆 Top Dezenas + Horário e Dia de Maior Saída")
        df_top = top_dezenas_horario_dia(df_filtrado, top_n=15)
        st.dataframe(df_top, use_container_width=True, hide_index=True)

# ==========================================
# TELA 2: TOP 5 BICHOS POR DIA DA SEMANA
# ==========================================
elif menu == "🦁 Top 5 Bichos por Dia da Semana":
    st.title("🦁 Top 5 Bichos e Dezena Principal por Dia da Semana (PT Rio)")
    st.caption("Ranking dos 5 bichos (grupos) que mais saíram em cada dia da semana e sua dezena mais frequente.")

    if df.empty:
        st.warning("Nenhum sorteio encontrado no período selecionado.")
    else:
        escopo_bicho = st.radio(
            "Escopo dos prêmios:",
            ["Todos os prêmios (1º ao 7º)", "Apenas 1º ao 5º Prêmio"],
            horizontal=True
        )
        apenas_5 = escopo_bicho == "Apenas 1º ao 5º Prêmio"
        ranking_dias = top5_bichos_por_dia_semana(df, apenas_1_ao_5=apenas_5)

        cols = st.columns(2)
        for idx, dia in enumerate(DIAS_SEMANA):
            with cols[idx % 2]:
                st.subheader(f"📅 {dia}-feira" if dia not in ["Sábado", "Domingo"] else f"📅 {dia}")
                df_dia = ranking_dias.get(dia, pd.DataFrame())
                if df_dia.empty:
                    st.info(f"Sem registros para {dia} no período filtrado.")
                else:
                    st.dataframe(df_dia, use_container_width=True, hide_index=True)

# ==========================================
# TELA 3: PALPITES DIÁRIOS (5 BICHOS)
# ==========================================
elif menu == "🔮 Palpites Diários (5 Bichos)":
    st.title(f"🔮 Gerador de Palpites PT Rio (Análise Geral & CRUZ)")

    modo_palpite = st.radio(
        "Escolha o modo de geração de palpite:",
        ["📊 Análise Geral (Top 5 Bichos)", "✖️ CRUZ (Baseada no Dia do Mês)"],
        horizontal=True
    )

    if modo_palpite.startswith("📊 Análise Geral"):
        hoje_dt = datetime.now()
        dia_semana_atual = DIAS_SEMANA[hoje_dt.weekday()]
        st.markdown(
            f"**Data de Referência:** `{hoje_dt.strftime('%d/%m/%Y')}` (**{dia_semana_atual}**) | "
            f"**Critério Estatístico:** Força histórica na {dia_semana_atual} (45%) + Ciclo de atraso (30%) + Tendência geral do período (25%)."
        )

        if df.empty:
            st.warning("Sem dados suficientes no período para gerar palpites.")
        else:
            df_palpites, dia_ref = gerar_palpites_do_dia(df, hoje_dt)

            st.subheader(f"🎯 Os 5 Bichos Mais Prováveis para Hoje ({dia_ref}) - PT Rio")

            cols_cards = st.columns(5)
            for i, row in df_palpites.iterrows():
                with cols_cards[i]:
                    html_card = (
                        f'<div class="card-palpite">'
                        f'<div style="font-size:12px; color:#fbbf24; font-weight:bold;">{row["Rank"].upper()}</div>'
                        f'<div style="font-size:20px; font-weight:bold; margin:4px 0;">{row["Grupo"]} - {row["Bicho"]}</div>'
                        f'<div style="font-size:14px;">Dezena: <b style="color:#34d399;">{row["Dezena Forte"]}</b></div>'
                        f'<div style="font-size:13px;">Centena: <b>{row["Centena"]}</b></div>'
                        f'<div style="font-size:13px;">Milhar: <b>{row["Milhar"]}</b></div>'
                        f'<hr style="border-color:#065f46; margin:8px 0;">'
                        f'<div style="font-size:11px; color:#d1fae5;">Horário alvo: <b>{row["Horário Alvo"]}</b></div>'
                        f'<div style="font-size:11px; color:#d1fae5;">Atraso: <b>{row["Atraso (dias)"]} dias</b></div>'
                        f'</div>'
                    )
                    st.markdown(html_card, unsafe_allow_html=True)

            st.markdown("### 📊 Detalhamento Estatístico dos Palpites")
            st.dataframe(df_palpites, use_container_width=True, hide_index=True)

            st.markdown("---")
            c_sel, c_btn = st.columns([2, 1])
            with c_sel:
                bicho_escolhido_pdv = st.selectbox(
                    "Enviar palpite direto para o pré-preenchimento da Maquininha PDV:",
                    [f"{r['Grupo']} - {r['Bicho']} (Dezena {r['Dezena Forte']})" for _, r in df_palpites.iterrows()]
                )
            with c_btn:
                st.write("")
                st.write("")
                if st.button("📲 Carregar na Maquininha PDV", use_container_width=True):
                    st.session_state["palpite_importado_pdv"] = bicho_escolhido_pdv.split(" (")[0]
                    st.success(f"Grupo **{st.session_state['palpite_importado_pdv']}** pronto! Abra a aba **Maquininha de Apostas (PDV)** no menu lateral.")

    else:
        st.subheader("✖️ Método CRUZ — Combinação Completa de Milhares Únicas")
        st.caption(
            "Pega o dia da data selecionada, soma +3 quatro vezes seguidas, extrai o último dígito de cada soma "
            "e monta a combinação completa de milhares eliminando dezenas repetidas."
        )

        c_dt_cruz, c_res_cruz = st.columns([1, 2.2])
        with c_dt_cruz:
            data_cruz = st.date_input(
                "Data base para cálculo da CRUZ:",
                value=date.today(),
                key="data_base_cruz"
            )

        df_cruz, meta_cruz = gerar_palpites_cruz_dia(data_cruz)
        passos_txt = " ➔ ".join(f"{meta_cruz['dia_ref'] if i == 0 else meta_cruz['passos'][i-1]} + 3 = <b>{p}</b>" for i, p in enumerate(meta_cruz["passos"]))

        with c_res_cruz:
            st.info(
                f"**Data:** `{data_cruz.strftime('%d/%m/%Y')}` | **Dia:** `{meta_cruz['dia_ref']:02d}`\n\n"
                f"**Sequência (+3):** {passos_txt}\n\n"
                f"**Dígitos finais (CRUZ):** `<span style='font-size:17px; letter-spacing:2px;'><b>{meta_cruz['chave_cruz']}</b></span>` "
                f"(`{' - '.join(meta_cruz['digitos_finais'])}`)",
            )

        m1, m2, m3 = st.columns(3)
        m1.metric("Milhares Únicas Geradas", meta_cruz["total_unicas"])
        m2.metric("Combinações Totais (4 dígitos)", meta_cruz["total_brutas"])
        m3.metric("Descartadas (Dezena Repetida)", meta_cruz["descartadas_repetidas"])

        st.markdown("### 📋 Milhares Únicas Formadas (Sem Dezenas Repetidas)")
        st.dataframe(df_cruz, use_container_width=True, hide_index=True, height=460)

        if not df_cruz.empty:
            st.markdown("---")
            c_sel_c, c_btn_c = st.columns([2, 1])
            with c_sel_c:
                linha_cruz_sel = st.selectbox(
                    "Enviar grupo/bicho de uma milhar da CRUZ para a Maquininha PDV:",
                    [f"{r['Grupo']} - {r['Bicho']} (Milhar {r['Milhar']} | Dezena {r['Dezena']})" for _, r in df_cruz.iterrows()]
                )
            with c_btn_c:
                st.write("")
                st.write("")
                if st.button("📲 Carregar na Maquininha PDV", key="btn_cruz_pdv", use_container_width=True):
                    st.session_state["palpite_importado_pdv"] = linha_cruz_sel.split(" (Milhar")[0]
                    st.success(f"Grupo **{st.session_state['palpite_importado_pdv']}** pronto! Abra a aba **Maquininha de Apostas (PDV)** no menu lateral.")

# ==========================================
# TELA 4: PALPITE 4 DEZENAS & CONFERÊNCIA POR EXTRAÇÃO
# ==========================================
elif menu == "🎯 Palpites de 4 Dezenas por Dia da Semana & Conferência (1º ao 5º Prêmio)":
    st.title("🎯 Palpites de 4 Dezenas por Dia da Semana & Conferência (1º ao 5º Prêmio)")
    st.caption(
        "Gera 4 dezenas estatísticas para cada dia da semana com base em todo o período analisado e "
        "confere automaticamente em todas as extrações do dia selecionado se saíram do 1º ao 5º prêmio."
    )

    if df.empty:
        st.warning("Nenhum sorteio encontrado no período selecionado.")
    else:
        c_data_conf, c_info_conf = st.columns([1, 2])
        with c_data_conf:
            data_conf = st.date_input(
                "📅 Data para conferir todas as extrações do dia:",
                value=date.today(),
                min_value=date(2026, 8, 1),
                max_value=date.today()
            )
        dia_conf_nome = DIAS_SEMANA[data_conf.weekday()]
        horarios_dia_conf = horarios_por_dia_semana(data_conf.weekday())
        with c_info_conf:
            st.info(
                f"**Dia selecionado:** {data_conf.strftime('%d/%m/%Y')} (**{dia_conf_nome}**) | "
                f"**Extrações do dia:** {', '.join(horarios_dia_conf)}"
            )

        palpites_semana, df_resumo_conf, df_extracoes_marcadas = gerar_palpites_4_dezenas_por_dia_semana(df, data_conf)

        st.subheader(f"🔍 Conferência do Palpite de {dia_conf_nome} ({data_conf.strftime('%d/%m/%Y')}) — 1º ao 5º Prêmio")
        st.dataframe(df_resumo_conf, use_container_width=True, hide_index=True)

        st.subheader(f"📋 Todas as Extrações de {data_conf.strftime('%d/%m/%Y')} (Linhas Sorteadas Marcadas)")

        def destacar_acerto(row):
            if "🎯 ACERTOU" in str(row["Conferência Palpite"]):
                return ["background-color: #065f46; color: #ffffff; font-weight: bold;"] * len(row)
            return [""] * len(row)

        st.dataframe(
            df_extracoes_marcadas.style.apply(destacar_acerto, axis=1),
            use_container_width=True,
            hide_index=True,
            height=min(680, 42 * (len(df_extracoes_marcadas) + 1))
        )

        st.markdown("---")
        st.subheader("🗓️ Palpites de 4 Dezenas Gerados para Cada Dia da Semana (Análise Completa do Período)")
        cols_sem = st.columns(2)
        for idx, dia in enumerate(DIAS_SEMANA):
            with cols_sem[idx % 2]:
                df_d = palpites_semana[dia]
                badges_html = "".join(
                    [f'<span class="badge-dez">{r["Dezena"]} ({r["Bicho"]})</span>' for _, r in df_d.iterrows()]
                )
                destaque_hoje = " ⭐ (Dia em Conferência)" if dia == dia_conf_nome else ""
                st.markdown(
                    f'<div class="card-dia-semana">'
                    f'<div style="font-weight:bold; font-size:15px; color:#34d399;">📅 {dia}{destaque_hoje}</div>'
                    f'<div style="margin-top:6px;">{badges_html}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )
                with st.expander(f"Ver detalhes estatísticos das 4 dezenas de {dia}"):
                    st.dataframe(
                        df_d[["Dezena", "Grupo", "Bicho", "Saídas no Dia (1º-5º)", "Saídas Período (1º-5º)", "Atraso (dias)", "Score (%)"]],
                        use_container_width=True,
                        hide_index=True
                    )

# ==========================================
# TELA 5: DUQUES DE DEZENAS
# ==========================================
elif menu == "👯 Análise de Duques de Dezena":
    st.title("👯 Duques de Dezena Mais Sorteados (PT Rio)")
    st.caption("Pares de dezenas que saíram simultaneamente dentro da mesma extração.")

    if df.empty:
        st.warning("Sem dados para o período.")
    else:
        escopo = st.radio("Considerar prêmios:", ["1º ao 5º Prêmio (Padrão Banca)", "1º ao 7º Prêmio"], horizontal=True)
        apenas_5 = escopo.startswith("1º ao 5º")

        df_duques = calcular_duques_dezena(df, apenas_1_ao_5=apenas_5, top_n=20)

        if not df_duques.empty:
            col1, col2 = st.columns([1.2, 1])
            with col1:
                fig_duq = px.bar(
                    df_duques.head(12),
                    x="Ocorrências",
                    y="Duque",
                    orientation="h",
                    color="Ocorrências",
                    color_continuous_scale="Greens",
                    title="Top 12 Duques de Dezena PT Rio"
                )
                fig_duq.update_layout(yaxis=dict(autorange="reversed"))
                st.plotly_chart(fig_duq, use_container_width=True)
            with col2:
                st.dataframe(df_duques, use_container_width=True, hide_index=True, height=450)

# ==========================================
# TELA 6: HORÁRIOS E DIAS DA SEMANA
# ==========================================
elif menu == "⏰ Horários & Dias da Semana":
    st.title("⏰ Cruzamento PT Rio: Dezena x Horário x Dia da Semana")

    if df.empty:
        st.warning("Sem dados para o período.")
    else:
        dez_escolhida = st.selectbox("Selecione uma Dezena para radiografia completa:", [f"{i:02d}" for i in range(100)])
        sub_dez = df[df["dezena"] == dez_escolhida]

        st.metric(f"Total de aparições da Dezena {dez_escolhida}", len(sub_dez))

        if not sub_dez.empty:
            c1, c2 = st.columns(2)
            with c1:
                fig_h = px.histogram(sub_dez, x="horario", title=f"Dezena {dez_escolhida} por Horário (PT Rio)", color_discrete_sequence=["#10B981"])
                st.plotly_chart(fig_h, use_container_width=True)
            with c2:
                fig_d = px.histogram(sub_dez, x="dia_semana", title=f"Dezena {dez_escolhida} por Dia da Semana", color_discrete_sequence=["#059669"])
                st.plotly_chart(fig_d, use_container_width=True)

# ==========================================
# TELA 7: MAQUININHA DE APOSTAS (PDV)
# ==========================================
elif menu == "🧾 Maquininha de Apostas (PDV)":
    st.title("🧾 Terminal de Apostas PT Rio - RJ")

    if "carrinho_apostas_pt_rio" not in st.session_state:
        st.session_state["carrinho_apostas_pt_rio"] = []

    COTACOES = {
        "Grupo": 18.0,
        "Dezena": 60.0,
        "Centena": 600.0,
        "Milhar": 4000.0,
        "Duque de Dezena": 300.0,
        "Terno de Dezena": 3000.0
    }
    
    col_form, col_cupom = st.columns([1.25, 1])
    
    with col_form:
        st.subheader("1️⃣ Montar Jogos na Mesma Pule")
        c_dt, c_hr = st.columns(2)
        with c_dt:
            data_aposta = st.date_input("Data da Aposta", value=date.today(), min_value=date.today())
        with c_hr:
            horarios_dia_aposta = opcoes_horario_pdv_por_data(data_aposta)
            horario_aposta = st.selectbox(
                "Horário / Extração PT Rio",
                horarios_dia_aposta
            )
            
        tipo_jogo = st.selectbox("Tipo de Jogo", list(COTACOES.keys()))
        colocacao = st.selectbox("Colocação", ["1º Prêmio (Cabeça)", "1º ao 5º Prêmio"])
        
        palpites_str = ""
        valido = True
        
        if tipo_jogo == "Grupo":
            opcoes_grupo = [f"{k:02d} - {v}" for k, v in BICHOS.items()]
            idx_padrao = 0
            if "palpite_importado_pdv" in st.session_state and st.session_state["palpite_importado_pdv"] in opcoes_grupo:
                idx_padrao = opcoes_grupo.index(st.session_state["palpite_importado_pdv"])
            escolha = st.selectbox("Escolha o Bicho (Grupo)", opcoes_grupo, index=idx_padrao)
            palpites_str = escolha
            
        elif tipo_jogo == "Dezena":
            dez = st.text_input(
                "Digite a(s) Dezena(s) (00 a 99 — separe por vírgula ou espaço para jogar várias)",
                placeholder="Ex: 45 ou 12, 34, 56, 88"
            )
            partes = [p.strip() for p in dez.replace(";", ",").replace(" ", ",").split(",") if p.strip()]
            valido = len(partes) >= 1 and all(p.isdigit() and len(p) == 2 for p in partes)
            palpites_str = ", ".join(partes)
            
        elif tipo_jogo == "Centena":
            cent = st.text_input(
                "Digite a(s) Centena(s) (000 a 999 — separe por vírgula ou espaço para jogar várias)",
                placeholder="Ex: 745 ou 123, 456, 789"
            )
            partes = [p.strip() for p in cent.replace(";", ",").replace(" ", ",").split(",") if p.strip()]
            valido = len(partes) >= 1 and all(p.isdigit() and len(p) == 3 for p in partes)
            palpites_str = ", ".join(partes)
            
        elif tipo_jogo == "Milhar":
            mil = st.text_input(
                "Digite a(s) Milhar(es) (0000 a 9999 — separe por vírgula ou espaço para jogar várias)",
                placeholder="Ex: 1745 ou 1234, 5678"
            )
            partes = [p.strip() for p in mil.replace(";", ",").replace(" ", ",").split(",") if p.strip()]
            valido = len(partes) >= 1 and all(p.isdigit() and len(p) == 4 for p in partes)
            palpites_str = ", ".join(partes)
            
        elif tipo_jogo == "Duque de Dezena":
            d1, d2 = st.columns(2)
            dez1 = d1.text_input("1ª Dezena", max_chars=2, placeholder="Ex: 12")
            dez2 = d2.text_input("2ª Dezena", max_chars=2, placeholder="Ex: 88")
            valido = dez1.isdigit() and len(dez1) == 2 and dez2.isdigit() and len(dez2) == 2 and dez1 != dez2
            palpites_str = f"{dez1} - {dez2}"
            
        elif tipo_jogo == "Terno de Dezena":
            t1, t2, t3 = st.columns(3)
            dez1 = t1.text_input("1ª Dezena", max_chars=2, placeholder="05")
            dez2 = t2.text_input("2ª Dezena", max_chars=2, placeholder="34")
            dez3 = t3.text_input("3ª Dezena", max_chars=2, placeholder="91")
            dezs = [dez1, dez2, dez3]
            valido = all(d.isdigit() and len(d) == 2 for d in dezs) and len(set(dezs)) == 3
            palpites_str = f"{dez1} - {dez2} - {dez3}"

        valor_aposta = st.number_input(
            "Valor por Palpite (R$)",
            min_value=0.10,
            max_value=10.00,
            value=1.00,
            step=0.10,
            format="%.2f"
        )

        divisor = 5.0 if (colocacao == "1º ao 5º Prêmio" and tipo_jogo in ["Grupo", "Dezena", "Centena", "Milhar"]) else 1.0
        cotacao_efetiva = COTACOES[tipo_jogo] / divisor
        retorno_estimado = valor_aposta * cotacao_efetiva

        if tipo_jogo in ["Dezena", "Centena", "Milhar"] and valido:
            lista_palpites_lancamento = [p.strip() for p in palpites_str.split(",") if p.strip()]
        else:
            lista_palpites_lancamento = [palpites_str]

        qtd_lote = len(lista_palpites_lancamento) if valido else 1
        st.info(
            f"💰 **Retorno por palpite:** R$ {retorno_estimado:,.2f} (Cotação: {cotacao_efetiva:.1f}x) | "
            f"**Subtotal deste lançamento ({qtd_lote} jogo(s)):** R$ {valor_aposta * qtd_lote:,.2f}"
        )

        if st.button("➕ Adicionar Jogo(s) à Pule Atual", use_container_width=True):
            if not valido:
                st.error("Preencha corretamente os números conforme a quantidade de dígitos exigida para o jogo.")
            else:
                for p_item in lista_palpites_lancamento:
                    st.session_state["carrinho_apostas_pt_rio"].append({
                        "modalidade": tipo_jogo,
                        "colocacao": colocacao,
                        "palpites": p_item,
                        "valor": float(valor_aposta),
                        "cotacao": float(cotacao_efetiva),
                        "retorno": float(retorno_estimado)
                    })
                st.success(f"✅ {len(lista_palpites_lancamento)} jogo(s) adicionado(s) à pule!")

        if st.session_state["carrinho_apostas_pt_rio"]:
            st.markdown("### 🛒 Jogos na Pule Atual")
            df_cart = pd.DataFrame(st.session_state["carrinho_apostas_pt_rio"])
            df_cart_show = df_cart.copy()
            df_cart_show.insert(0, "#", range(1, len(df_cart_show) + 1))
            df_cart_show.columns = ["#", "Modalidade", "Colocação", "Palpite", "Valor (R$)", "Cotação", "Prêmio Prev. (R$)"]
            st.dataframe(df_cart_show, use_container_width=True, hide_index=True)

            total_cart_valor = sum(x["valor"] for x in st.session_state["carrinho_apostas_pt_rio"])
            total_cart_premio = sum(x["retorno"] for x in st.session_state["carrinho_apostas_pt_rio"])
            st.markdown(
                f"**Resumo da Pule:** `{len(st.session_state['carrinho_apostas_pt_rio'])}` jogo(s) | "
                f"**Total a Pagar:** `R$ {total_cart_valor:.2f}` | "
                f"**Prêmio Máximo Previsto:** `R$ {total_cart_premio:.2f}`"
            )

            c_rem, c_clr = st.columns([1.4, 1])
            with c_rem:
                idx_remover = st.selectbox(
                    "Remover jogo específico:",
                    [f"#{i+1} - {it['modalidade']} ({it['palpites']})" for i, it in enumerate(st.session_state["carrinho_apostas_pt_rio"])],
                    label_visibility="collapsed"
                )
            with c_clr:
                b_rem1, b_rem2 = st.columns(2)
                if b_rem1.button("❌ Remover", use_container_width=True):
                    pos = int(idx_remover.split(" - ")[0].replace("#", "")) - 1
                    st.session_state["carrinho_apostas_pt_rio"].pop(pos)
                    st.rerun()
                if b_rem2.button("🗑️ Limpar", use_container_width=True):
                    st.session_state["carrinho_apostas_pt_rio"] = []
                    st.rerun()

        st.markdown("---")
        if st.button("🖨️ Finalizar Pule & Gerar Cupom PDF", type="primary", use_container_width=True):
            itens_finais = list(st.session_state["carrinho_apostas_pt_rio"])
            if not itens_finais:
                if not valido:
                    st.error("Adicione pelo menos um jogo válido à pule ou preencha o palpite corretamente.")
                else:
                    for p_item in lista_palpites_lancamento:
                        itens_finais.append({
                            "modalidade": tipo_jogo,
                            "colocacao": colocacao,
                            "palpites": p_item,
                            "valor": float(valor_aposta),
                            "cotacao": float(cotacao_efetiva),
                            "retorno": float(retorno_estimado)
                        })

            if itens_finais:
                pule_base = f"{random.randint(100000,999999)}-{random.randint(10,99)}"
                st.session_state["ultimo_bilhete"] = {
                    "pule": pule_base,
                    "emissao": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                    "data_jogo": data_aposta.strftime("%d/%m/%Y"),
                    "horario": horario_aposta,
                    "modalidade": itens_finais[0]["modalidade"] if len(itens_finais) == 1 else f"MÚLTIPLA ({len(itens_finais)} JOGOS)",
                    "colocacao": itens_finais[0]["colocacao"] if len(itens_finais) == 1 else "Diversas",
                    "palpites": itens_finais[0]["palpites"] if len(itens_finais) == 1 else " | ".join(x["palpites"] for x in itens_finais),
                    "valor": sum(x["valor"] for x in itens_finais),
                    "cotacao": itens_finais[0]["cotacao"] if len(itens_finais) == 1 else 0.0,
                    "retorno": sum(x["retorno"] for x in itens_finais),
                    "itens": itens_finais
                }
                st.session_state["carrinho_apostas_pt_rio"] = []
                st.success(f"✅ Pule **{pule_base}** emitida com **{len(itens_finais)} jogo(s)**!")

    with col_cupom:
        st.subheader("2️⃣ Impressora Fiscal (Pré-visualização)")
        if "ultimo_bilhete" in st.session_state:
            b = st.session_state["ultimo_bilhete"]
            itens_cupom = b.get("itens") or [{
                "modalidade": b["modalidade"],
                "colocacao": b["colocacao"],
                "palpites": b["palpites"],
                "valor": float(b["valor"]),
                "cotacao": float(b["cotacao"]),
                "retorno": float(b["retorno"])
            }]

            blocos_itens_html = ""
            for idx, it in enumerate(itens_cupom, start=1):
                blocos_itens_html += (
                    f'<b>#{idx:02d} {it["modalidade"].upper()}</b> ({it["colocacao"]})<br>'
                    f'<span style="font-size:15px;"><b>&nbsp;&nbsp;&nbsp;PALPITE: {it["palpites"]}</b></span><br>'
                    f'&nbsp;&nbsp;&nbsp;Valor: R$ {float(it["valor"]):.2f} | Cot: {float(it["cotacao"]):.1f}x | Prev: R$ {float(it["retorno"]):.2f}<br>'
                )

            cupom_html = (
                f'<div class="cupom-fiscal">'
                f'<div class="cupom-header">BANCA PT RIO DIGITAL - RJ<br>TERMINAL POS: #RJ-0241<br>CUPOM NAO FISCAL - SIMULADOR</div>'
                f'<b>PULE / DOC:</b> {b["pule"]}<br>'
                f'<b>EMISSAO   :</b> {b["emissao"]}<br>'
                f'<b>DATA JOGO :</b> {b["data_jogo"]}<br>'
                f'<b>EXTRACAO  :</b> {b["horario"]}<br>'
                f'--------------------------------------<br>'
                f'<b>JOGOS DA PULE ({len(itens_cupom)}):</b><br>'
                f'{blocos_itens_html}'
                f'--------------------------------------<br>'
                f'<b>TOTAL APOSTADO :</b> R$ {float(b["valor"]):.2f}<br>'
                f'<span style="font-size:15px;"><b>PREMIO MAX PREV: R$ {float(b["retorno"]):.2f}</b></span>'
                f'<div class="cupom-footer">CONFERIR RESULTADO OFICIAL PT RIO<br>BOA SORTE!</div>'
                f'</div>'
            )
            st.markdown(cupom_html, unsafe_allow_html=True)
            
            st.write("")
            pdf_bytes = gerar_comprovante_pdf(b)
            st.download_button(
                label="📄 Baixar / Imprimir Pule em PDF",
                data=pdf_bytes,
                file_name=f"bilhete_pt_rio_{b['pule']}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True
            )
        else:
            st.caption("Adicione um ou mais jogos ao lado e clique em **Finalizar Pule & Gerar Cupom PDF** para emitir o bilhete.")

# ==========================================
# TELA 8: HISTÓRICO COMPLETO
# ==========================================
elif menu == "📋 Histórico de Resultados":
    st.title("📋 Base de Sorteios Extraídos (PT Rio)")
    st.dataframe(df, use_container_width=True, hide_index=True)

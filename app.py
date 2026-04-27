import streamlit as st
import sqlite3
import json
import os
import importlib.util
from datetime import datetime
import pandas as pd

st.set_page_config(page_title="Rastreabilidade de Placas", page_icon="🔍", layout="wide", initial_sidebar_state="expanded")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(BASE_DIR, fname))
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

db_mod = _load('db_mod', 'database.py')
db_mod.init_db()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=IBM+Plex+Sans:wght@300;400;500;600&display=swap');
html, body, [class*="css"] { font-family: 'IBM Plex Sans', sans-serif; }
.metric-card { background: #0f172a; border: 1px solid #1e293b; border-radius: 12px; padding: 20px 24px; text-align: center; }
.metric-card .label { font-size: 11px; letter-spacing: 2px; text-transform: uppercase; color: #64748b; margin-bottom: 8px; }
.metric-card .value { font-family: 'Space Mono', monospace; font-size: 36px; font-weight: 700; line-height: 1; }
.metric-card .value.pass { color: #22d3ee; }
.metric-card .value.fail { color: #f87171; }
.metric-card .value.neutral { color: #e2e8f0; }
.metric-card .value.yield-val { color: #a78bfa; }
.placa-row { background: #0f172a; border: 1px solid #1e293b; border-radius: 8px; padding: 14px 18px; margin-bottom: 8px; display: flex; align-items: center; gap: 16px; }
.badge { font-family: 'Space Mono', monospace; font-size: 11px; padding: 3px 10px; border-radius: 4px; font-weight: 700; }
.badge-pass { background: #064e3b; color: #34d399; }
.badge-fail { background: #450a0a; color: #f87171; }
[data-testid="stSidebar"] { background: #020817; }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🔬 Rastreabilidade ATE")
    st.markdown("---")
    page = st.radio("Navegação", ["📊 Dashboard", "🔍 Buscar Placa", "📋 Todas as Placas"])
    st.markdown("---")
    stats = db_mod.get_stats()
    total = stats['total']
    if total > 0:
        yld = round(stats['passed'] / total * 100, 1)
        st.metric("Total no banco", total)
        st.metric("Yield geral", f"{yld}%")
    st.markdown("---")
    if st.button("🔄 Atualizar dados"):
        st.rerun()
    st.caption("Os dados atualizam conforme novos logs chegam na pasta.")

if page == "📊 Dashboard":
    st.title("📊 Dashboard de Produção")
    stats = db_mod.get_stats()
    total = stats['total']
    if total == 0:
        st.info("⏳ Aguardando logs... O vigia está monitorando a pasta automaticamente.")
    else:
        passed = stats['passed']
        failed = stats['failed']
        yld = round(passed / total * 100, 1) if total else 0
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f'<div class="metric-card"><div class="label">Total testado</div><div class="value neutral">{total}</div></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="metric-card"><div class="label">Aprovadas</div><div class="value pass">{passed}</div></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="metric-card"><div class="label">Reprovadas</div><div class="value fail">{failed}</div></div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="metric-card"><div class="label">Yield geral</div><div class="value yield-val">{yld}%</div></div>', unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        col_left, col_right = st.columns(2)
        with col_left:
            st.subheader("🔧 Yield por Jig")
            if stats['jigs']:
                jig_df = pd.DataFrame(stats['jigs'])
                jig_df.columns = ['Jig', 'Total', 'Aprovadas', 'Yield (%)']
                st.dataframe(jig_df, use_container_width=True, hide_index=True)
        with col_right:
            st.subheader("❌ Top Itens com Falha")
            if stats['top_fails']:
                fail_df = pd.DataFrame(stats['top_fails'])
                fail_df.columns = ['Item de Falha', 'Ocorrências']
                st.dataframe(fail_df, use_container_width=True, hide_index=True)
            else:
                st.success("Nenhuma falha registrada!")
        st.subheader("🕐 Últimas Placas Testadas")
        for p in db_mod.get_all_placas()[:20]:
            badge = f'<span class="badge badge-{"pass" if p["result"]=="PASS" else "fail"}">{p["result"]}</span>'
            sn = p['sn_board'] or p['filename']
            st.markdown(f'<div class="placa-row">{badge}<span style="font-family:monospace;font-size:13px;color:#94a3b8">{sn}</span><span style="color:#64748b;font-size:12px">JIG: {p["jig"] or "—"}</span><span style="color:#64748b;font-size:12px">⏱ {p["duration_s"]}s</span><span style="color:#64748b;font-size:12px;margin-left:auto">{p["test_time"] or "—"}</span></div>', unsafe_allow_html=True)

elif page == "🔍 Buscar Placa":
    st.title("🔍 Buscar Placa")
    query = st.text_input("Digite o número de série, BT MAC ou parte do nome do arquivo", placeholder="Ex: VEN1010000024017...")
    if query and len(query) >= 3:
        resultados = db_mod.search_placa(query)
        if not resultados:
            st.warning("Nenhuma placa encontrada.")
        else:
            st.success(f"{len(resultados)} placa(s) encontrada(s)")
            for p in resultados:
                with st.expander(f"{'✅' if p['result']=='PASS' else '❌'} {p['sn_board'] or p['filename']}  —  {p['test_time']}", expanded=len(resultados)==1):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**📋 Informações Gerais**")
                        for k, v in {"SN da placa": p['sn_board'], "BT MAC": p['btmac'], "Resultado": p['result'], "Horário": p['test_time'], "Duração": f"{p['duration_s']}s", "Jig": p['jig'], "Linha": p['line'], "Estação": p['station']}.items():
                            if v: st.markdown(f"**{k}:** `{v}`")
                    with col2:
                        st.markdown("**🏭 Projeto / Lote**")
                        for k, v in {"Projeto": p['project'], "Lote": p['batch'], "Material": p['material'], "Operador": p['operator']}.items():
                            if v: st.markdown(f"**{k}:** `{v}`")
                        if p['result'] == 'FAIL' and p['fail_item']:
                            st.error(f"❌ **Item de falha:** {p['fail_item']}")
                    steps = json.loads(p['steps_json']) if p['steps_json'] else []
                    if steps:
                        st.markdown("---")
                        passed_s = sum(1 for s in steps if s['status'] == 'PASS')
                        st.markdown(f"**🔬 Passos:** `{passed_s}/{len(steps)}` OK — Yield: **{round(passed_s/len(steps)*100,1)}%**")
                        st.dataframe(pd.DataFrame([{'Status': s['status'], 'Nome': s['name'], 'Valor': s['value'], 'Limite sup.': s['upper'], 'Limite inf.': s['lower'], 'Duração': s['duration']} for s in steps]), use_container_width=True, hide_index=True)

elif page == "📋 Todas as Placas":
    st.title("📋 Todas as Placas")
    placas = db_mod.get_all_placas()
    if not placas:
        st.info("Nenhuma placa no banco ainda.")
    else:
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1: filtro_result = st.selectbox("Resultado", ["Todos", "PASS", "FAIL"])
        with col_f2:
            jigs_disponiveis = list(set(p['jig'] for p in placas if p['jig']))
            filtro_jig = st.selectbox("Jig", ["Todos"] + sorted(jigs_disponiveis))
        with col_f3: busca = st.text_input("Busca rápida", "")
        filtered = placas
        if filtro_result != "Todos": filtered = [p for p in filtered if p['result'] == filtro_result]
        if filtro_jig != "Todos": filtered = [p for p in filtered if p['jig'] == filtro_jig]
        if busca: filtered = [p for p in filtered if busca.lower() in (p['sn_board'] or '').lower() or busca.lower() in (p['filename'] or '').lower()]
        st.markdown(f"**{len(filtered)} placa(s)**")
        df = pd.DataFrame([{'Resultado': p['result'], 'SN': p['sn_board'] or p['filename'], 'BT MAC': p['btmac'], 'Jig': p['jig'], 'Linha': p['line'], 'Horário': p['test_time'], 'Duração (s)': p['duration_s'], 'Passos OK': f"{p['passed_steps']}/{p['total_steps']}", 'Item de falha': p['fail_item']} for p in filtered])
        st.dataframe(df, use_container_width=True, hide_index=True)
        csv = df.to_csv(index=False).encode('utf-8-sig')
        st.download_button("⬇️ Exportar CSV", data=csv, file_name=f"placas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv", mime='text/csv')

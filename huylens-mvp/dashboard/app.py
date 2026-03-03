"""
Huylens MVP — Dashboard Streamlit

Vista 1: Plantel completo (semaforo)
Vista 2: Jugador individual (detalle + graficos)
"""

import os
import sys
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Setup paths
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core.merge import load_and_merge
from core.features import compute_features, compute_fatigue_intra_match
from core.stress_score import compute_stress_scores

# --- Page Config ---
st.set_page_config(
    page_title="Huylens — Stress Score",
    page_icon="⚽",
    layout="wide",
)

# --- Data Loading ---
@st.cache_data
def load_data():
    static_path = os.path.join(ROOT, "..", "static")
    gps_df, merged, rpe_df = load_and_merge(static_path)
    featured = compute_features(merged)
    scored = compute_stress_scores(featured)
    fatigue = compute_fatigue_intra_match(gps_df)
    return scored, rpe_df, fatigue, gps_df


scored_df, rpe_df, fatigue_df, gps_df = load_data()

# --- Color helpers ---
COLOR_MAP = {"Verde": "#2ecc71", "Amarillo": "#f39c12", "Rojo": "#e74c3c"}
EMOJI_MAP = {"Verde": "🟢", "Amarillo": "🟡", "Rojo": "🔴"}


def score_color(score):
    if score < 40:
        return COLOR_MAP["Verde"]
    elif score < 70:
        return COLOR_MAP["Amarillo"]
    return COLOR_MAP["Rojo"]


# --- Header ---
st.title("⚽ Huylens — Stress Score v0.2")
st.caption("Sistema de Analisis de Carga y Estres Fisiologico | Club Atletico Progreso")

# --- Navigation ---
tab0, tab1, tab2 = st.tabs(["🏠 Inicio", "📋 Vista Plantel", "🏃 Jugador Individual"])

# ============================================================
# TAB 0: LANDING
# ============================================================
with tab0:
    st.markdown("")

    # --- Hero ---
    col_hero1, col_hero2 = st.columns([3, 2])
    with col_hero1:
        st.markdown(
            """
            ### Datos GPS + RPE → Semaforo inteligente

            Huylens toma los datos que el club **ya recolecta** en cada sesion
            (GPS + percepcion del jugador) y los convierte automaticamente en un
            **indice de estres por jugador (0-100)** con alertas explicables.

            > *El profe ve un semaforo. No una planilla.*
            """
        )
    with col_hero2:
        st.markdown(
            """
            <div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
                        border-radius: 16px; padding: 28px 24px; text-align: center;">
                <div style="font-size: 48px; margin-bottom: 8px;">📡 + 💬</div>
                <div style="font-size: 18px; color: #8892b0; margin-bottom: 16px;">GPS &nbsp;&nbsp;&nbsp; RPE</div>
                <div style="font-size: 28px; margin-bottom: 8px;">⬇</div>
                <div style="font-size: 48px; margin-bottom: 8px;">🧠</div>
                <div style="font-size: 18px; color: #8892b0; margin-bottom: 16px;">Stress Score</div>
                <div style="font-size: 28px; margin-bottom: 8px;">⬇</div>
                <div style="font-size: 40px;">🟢 🟡 🔴</div>
                <div style="font-size: 14px; color: #8892b0; margin-top: 8px;">Semaforo por jugador</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()

    # --- Datos utilizados ---
    st.subheader("Datos utilizados en este prototipo")

    n_jugadores = scored_df["jugador"].nunique()
    n_sesiones = scored_df["fecha"].nunique()
    n_matches = scored_df[scored_df["tipo_sesion"] == "match"]["fecha"].nunique()
    n_trainings = scored_df[scored_df["tipo_sesion"] == "training"]["fecha"].nunique()
    fecha_min = scored_df["fecha"].min()
    fecha_max = scored_df["fecha"].max()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Jugadores", n_jugadores)
    c2.metric("Sesiones", n_sesiones)
    c3.metric("Entrenamientos", n_trainings)
    c4.metric("Partidos", n_matches)

    st.caption(f"Periodo: {fecha_min} → {fecha_max} | Fuente GPS: GPExe (20 Hz) | Fuente RPE: Borg CR10 (0-10)")

    st.divider()

    # --- Que mide el Stress Score ---
    st.subheader("Que mide el Stress Score")

    col_s1, col_s2 = st.columns(2)

    with col_s1:
        st.markdown(
            """
            <div style="background: #0e1117; border: 1px solid #262730; border-radius: 12px; padding: 20px;">
                <div style="font-size: 16px; font-weight: bold; margin-bottom: 12px;">📡 Carga Externa (GPS) — 80%</div>
                <div style="color: #8892b0; font-size: 14px; line-height: 1.8;">
                    ▸ Ratio agudo/cronico (ACWR) — 35%<br>
                    ▸ Incremento semanal — 20%<br>
                    ▸ Densidad explosiva (sprints + acel) — 15%<br>
                    ▸ Densidad metabolica — 10%
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_s2:
        st.markdown(
            """
            <div style="background: #0e1117; border: 1px solid #262730; border-radius: 12px; padding: 20px;">
                <div style="font-size: 16px; font-weight: bold; margin-bottom: 12px;">💬 Carga Interna (RPE) — 20%</div>
                <div style="color: #8892b0; font-size: 14px; line-height: 1.8;">
                    ▸ Percepcion subjetiva del esfuerzo<br>
                    ▸ Escala Borg CR10 (0-10)<br>
                    ▸ Captura fatiga que el GPS no ve<br>
                    ▸ Alerta de disonancia GPS ↔ RPE
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("")

    # --- Semaforo explicacion ---
    st.markdown(
        """
        <div style="display: flex; gap: 16px; justify-content: center; margin: 16px 0;">
            <div style="background: #0e1117; border-left: 4px solid #2ecc71; border-radius: 8px; padding: 14px 20px; flex: 1; text-align: center;">
                <div style="font-size: 28px;">🟢</div>
                <div style="font-weight: bold;">0 — 39</div>
                <div style="color: #8892b0; font-size: 13px;">Carga normal</div>
            </div>
            <div style="background: #0e1117; border-left: 4px solid #f39c12; border-radius: 8px; padding: 14px 20px; flex: 1; text-align: center;">
                <div style="font-size: 28px;">🟡</div>
                <div style="font-weight: bold;">40 — 69</div>
                <div style="color: #8892b0; font-size: 13px;">Atencion</div>
            </div>
            <div style="background: #0e1117; border-left: 4px solid #e74c3c; border-radius: 8px; padding: 14px 20px; flex: 1; text-align: center;">
                <div style="font-size: 28px;">🔴</div>
                <div style="font-weight: bold;">70 — 100</div>
                <div style="color: #8892b0; font-size: 13px;">Sobrecarga</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("")
    st.info("👈 Navega a **Vista Plantel** para ver el semaforo completo, o a **Jugador Individual** para explorar en detalle.")

# ============================================================
# TAB 1: PLANTEL COMPLETO
# ============================================================
with tab1:
    st.header("Semaforo del Plantel")

    # Filtros
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        fechas_disponibles = sorted(scored_df["fecha"].unique())
        fecha_sel = st.selectbox(
            "Fecha de sesion",
            fechas_disponibles,
            index=len(fechas_disponibles) - 1,
            format_func=lambda x: str(x),
        )
    with col_f2:
        tipo_sel = st.selectbox(
            "Tipo de sesion",
            ["Todos", "training", "match"],
        )

    # Filtrar datos
    df_filtered = scored_df[scored_df["fecha"] == fecha_sel]
    if tipo_sel != "Todos":
        df_filtered = df_filtered[df_filtered["tipo_sesion"] == tipo_sel]

    df_display = df_filtered.sort_values("stress_score", ascending=False)

    if df_display.empty:
        st.warning("No hay datos para los filtros seleccionados.")
    else:
        # Metricas resumen
        col1, col2, col3, col4 = st.columns(4)
        n_rojo = (df_display["clasificacion"] == "Rojo").sum()
        n_amarillo = (df_display["clasificacion"] == "Amarillo").sum()
        n_verde = (df_display["clasificacion"] == "Verde").sum()
        col1.metric("Jugadores", len(df_display))
        col2.metric("🔴 Rojo", n_rojo)
        col3.metric("🟡 Amarillo", n_amarillo)
        col4.metric("🟢 Verde", n_verde)

        st.divider()

        # Tabla principal
        for _, row in df_display.iterrows():
            clasif = str(row["clasificacion"])
            emoji = EMOJI_MAP.get(clasif, "⚪")
            color = COLOR_MAP.get(clasif, "#95a5a6")
            score = row["stress_score"]
            rpe_val = f"{row['rpe']:.1f}" if pd.notna(row["rpe"]) else "—"

            with st.container():
                c1, c2, c3, c4, c5 = st.columns([0.5, 2, 1.5, 1, 6])
                c1.markdown(f"### {emoji}")
                c2.markdown(f"**{row['jugador']}**")
                c3.markdown(f"Score: **{score:.0f}**/100")
                c4.markdown(f"RPE: **{rpe_val}**")

                # Motivos
                motivos = str(row.get("motivos", ""))
                motivos_parts = motivos.split(" | ")
                motivos_formatted = "  \n".join([f"- {m}" for m in motivos_parts if m])
                c5.markdown(f"<small>{motivos_formatted}</small>", unsafe_allow_html=True)

            st.divider()

        # Grafico de barras
        st.subheader("Distribucion de Stress Score")
        fig_bar = px.bar(
            df_display,
            x="jugador",
            y="stress_score",
            color="clasificacion",
            color_discrete_map=COLOR_MAP,
            labels={"stress_score": "Stress Score", "jugador": "Jugador", "clasificacion": "Estado"},
        )
        fig_bar.add_hline(y=40, line_dash="dash", line_color="orange", annotation_text="Umbral Amarillo")
        fig_bar.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="Umbral Rojo")
        fig_bar.update_layout(xaxis_tickangle=-45, height=450)
        st.plotly_chart(fig_bar, use_container_width=True)


# ============================================================
# TAB 2: JUGADOR INDIVIDUAL
# ============================================================
with tab2:
    st.header("Detalle por Jugador")

    jugadores = sorted(scored_df["jugador"].unique())
    jugador_sel = st.selectbox("Seleccionar jugador", jugadores)

    player_data = scored_df[scored_df["jugador"] == jugador_sel].sort_values("fecha")

    if player_data.empty:
        st.warning(f"No hay datos para {jugador_sel}")
    else:
        # Ultimo score
        latest = player_data.iloc[-1]
        clasif = str(latest["clasificacion"])
        emoji = EMOJI_MAP.get(clasif, "⚪")

        col1, col2, col3, col4 = st.columns(4)
        col1.metric(
            f"{emoji} Stress Score",
            f"{latest['stress_score']:.0f}/100",
        )
        col2.metric(
            "RPE",
            f"{latest['rpe']:.1f}/10" if pd.notna(latest["rpe"]) else "—",
        )
        col3.metric(
            "ACR",
            f"{latest['acr']:.2f}" if pd.notna(latest["acr"]) else "—",
        )
        col4.metric(
            "Distancia",
            f"{latest['distancia_total_m']:.0f}m" if pd.notna(latest["distancia_total_m"]) else "—",
        )

        # Motivos
        st.info(f"**Motivos:** {latest.get('motivos', 'Sin motivos')}")

        st.divider()

        # Grafico 1: Stress Score temporal
        st.subheader("Evolucion del Stress Score")
        fig_score = go.Figure()
        fig_score.add_trace(go.Scatter(
            x=player_data["fecha"].astype(str),
            y=player_data["stress_score"],
            mode="lines+markers",
            name="Stress Score",
            line=dict(color="#3498db", width=3),
            marker=dict(
                size=12,
                color=[score_color(s) for s in player_data["stress_score"]],
                line=dict(width=2, color="white"),
            ),
        ))
        fig_score.add_hline(y=40, line_dash="dash", line_color="orange", annotation_text="Amarillo")
        fig_score.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="Rojo")
        fig_score.update_layout(
            yaxis_range=[0, 100],
            yaxis_title="Stress Score",
            xaxis_title="Fecha",
            height=350,
        )
        st.plotly_chart(fig_score, use_container_width=True)

        # Grafico 2: RPE vs Explosive Density (detectar disonancia)
        col_g1, col_g2 = st.columns(2)

        with col_g1:
            st.subheader("RPE vs Densidad Explosiva")
            player_with_rpe = player_data[player_data["rpe"].notna()]
            if not player_with_rpe.empty:
                fig_rpe = go.Figure()
                fig_rpe.add_trace(go.Bar(
                    x=player_with_rpe["fecha"].astype(str),
                    y=player_with_rpe["explosive_density"],
                    name="Densidad Explosiva",
                    marker_color="#3498db",
                    opacity=0.7,
                ))
                fig_rpe.add_trace(go.Scatter(
                    x=player_with_rpe["fecha"].astype(str),
                    y=player_with_rpe["rpe"],
                    name="RPE",
                    mode="lines+markers",
                    yaxis="y2",
                    line=dict(color="#e74c3c", width=2),
                    marker=dict(size=8),
                ))
                fig_rpe.update_layout(
                    yaxis=dict(title="Densidad Explosiva", side="left"),
                    yaxis2=dict(title="RPE (0-10)", side="right", overlaying="y", range=[0, 10]),
                    height=300,
                    legend=dict(orientation="h", y=1.15),
                )
                st.plotly_chart(fig_rpe, use_container_width=True)
            else:
                st.caption("Sin datos de RPE para este jugador")

        with col_g2:
            st.subheader("Carga por Sesion")
            fig_load = go.Figure()
            fig_load.add_trace(go.Bar(
                x=player_data["fecha"].astype(str),
                y=player_data["distancia_z3_m"].fillna(0),
                name="Dist Z3",
                marker_color="#f39c12",
            ))
            fig_load.add_trace(go.Bar(
                x=player_data["fecha"].astype(str),
                y=player_data["distancia_z4_m"].fillna(0),
                name="Dist Z4",
                marker_color="#e74c3c",
            ))
            fig_load.update_layout(
                barmode="stack",
                yaxis_title="Distancia (m)",
                height=300,
                legend=dict(orientation="h", y=1.15),
            )
            st.plotly_chart(fig_load, use_container_width=True)

        # Tabla de metricas detalladas
        st.subheader("Metricas por Sesion")
        detail_cols = [
            "fecha", "tipo_sesion", "minutos_jugados", "distancia_total_m",
            "bursts", "aceleraciones_fuertes", "eventos_metabolicos",
            "rpe", "stress_score", "clasificacion",
        ]
        available_cols = [c for c in detail_cols if c in player_data.columns]
        st.dataframe(
            player_data[available_cols].style.format({
                "minutos_jugados": "{:.0f}",
                "distancia_total_m": "{:.0f}",
                "stress_score": "{:.1f}",
                "rpe": "{:.1f}",
            }, na_rep="—"),
            use_container_width=True,
            hide_index=True,
        )

        # Fatiga intra-partido (si hay datos)
        player_fatigue = fatigue_df[fatigue_df["jugador"] == jugador_sel] if not fatigue_df.empty else pd.DataFrame()
        match_fatigue = player_fatigue[
            (player_fatigue["z4_1er_tiempo"] > 0) | (player_fatigue["z4_2do_tiempo"] > 0)
        ] if not player_fatigue.empty else pd.DataFrame()

        if not match_fatigue.empty:
            st.subheader("Fatiga Intra-Partido (Z4: 1er vs 2do Tiempo)")
            fig_fat = go.Figure()
            fig_fat.add_trace(go.Bar(
                x=match_fatigue["fecha"].astype(str),
                y=match_fatigue["z4_1er_tiempo"],
                name="1er Tiempo",
                marker_color="#3498db",
            ))
            fig_fat.add_trace(go.Bar(
                x=match_fatigue["fecha"].astype(str),
                y=match_fatigue["z4_2do_tiempo"],
                name="2do Tiempo",
                marker_color="#e74c3c",
            ))
            fig_fat.update_layout(
                barmode="group",
                yaxis_title="Distancia Z4 (m)",
                height=300,
            )
            st.plotly_chart(fig_fat, use_container_width=True)


# --- Footer ---
st.divider()
st.caption(
    "Huylens v0.2 MVP — Stress Score basado en GPS (GPExe) + RPE (Session-RPE, Foster et al.) | "
    "⚠️ Prototipo con datos limitados (~1 semana GPS). El ACWR requiere minimo 4 semanas para precision real."
)

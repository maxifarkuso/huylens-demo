"""
Feature engineering para el Stress Score v0.2.

Calcula metricas derivadas a partir de los datos GPS + RPE mergeados.
"""

import pandas as pd
import numpy as np


def compute_features(merged_df: pd.DataFrame) -> pd.DataFrame:
    """Calcula features derivadas sobre el DataFrame mergeado."""
    df = merged_df.copy()

    # 1. High Intensity Load
    df["high_intensity_load"] = (
        df["distancia_z3_m"].fillna(0)
        + df["distancia_z4_m"].fillna(0)
        + df["bursts"].fillna(0)
        + df["aceleraciones_fuertes"].fillna(0)
    )

    # 2. Explosive Density (por minuto)
    mins = df["minutos_jugados"].replace(0, np.nan)
    df["explosive_density"] = (
        df["bursts"].fillna(0) + df["aceleraciones_fuertes"].fillna(0)
    ) / mins

    # 3. Metabolic Density (por minuto)
    df["metabolic_density"] = df["eventos_metabolicos"].fillna(0) / mins

    # 4. Carga Interna (Session-RPE: RPE × minutos)
    df["carga_interna_au"] = df["rpe"] * df["minutos_jugados"]

    # 5. Carga total para ACWR (distancia + high_intensity + metabolicos)
    df["carga_total"] = (
        df["distancia_total_m"].fillna(0)
        + df["high_intensity_load"]
        + df["eventos_metabolicos"].fillna(0)
    )

    # Ordenar por jugador y fecha para calculos temporales
    df = df.sort_values(["jugador", "fecha"]).reset_index(drop=True)

    # 6-8. Metricas temporales por jugador
    df["carga_aguda_7d"] = np.nan
    df["carga_cronica_28d"] = np.nan
    df["acr"] = np.nan
    df["incremento_semanal_pct"] = np.nan

    for jugador in df["jugador"].unique():
        mask = df["jugador"] == jugador
        player_df = df[mask].copy()

        for idx in player_df.index:
            fecha_actual = pd.to_datetime(player_df.loc[idx, "fecha"])
            fecha_7d = fecha_actual - pd.Timedelta(days=7)
            fecha_28d = fecha_actual - pd.Timedelta(days=28)
            fecha_14d = fecha_actual - pd.Timedelta(days=14)

            fechas_player = pd.to_datetime(player_df["fecha"])

            # Carga aguda: suma ultimos 7 dias
            mask_7d = (fechas_player > fecha_7d) & (fechas_player <= fecha_actual)
            carga_aguda = player_df.loc[mask_7d, "carga_total"].sum()
            df.loc[idx, "carga_aguda_7d"] = carga_aguda

            # Carga cronica: promedio semanal de los ultimos 28 dias
            mask_28d = (fechas_player > fecha_28d) & (fechas_player <= fecha_actual)
            datos_28d = player_df.loc[mask_28d, "carga_total"]
            if len(datos_28d) > 0:
                # Estimacion: suma total / semanas cubiertas
                dias_cubiertos = (fecha_actual - fecha_28d).days
                semanas = max(dias_cubiertos / 7, 1)
                carga_cronica = datos_28d.sum() / semanas
                df.loc[idx, "carga_cronica_28d"] = carga_cronica

                # ACR
                if carga_cronica > 0:
                    df.loc[idx, "acr"] = carga_aguda / carga_cronica

            # Incremento semanal: comparar carga aguda vs semana anterior
            mask_prev = (fechas_player > fecha_14d) & (fechas_player <= fecha_7d)
            carga_prev = player_df.loc[mask_prev, "carga_total"].sum()
            if carga_prev > 0:
                incremento = ((carga_aguda - carga_prev) / carga_prev) * 100
                df.loc[idx, "incremento_semanal_pct"] = incremento

    return df


def compute_fatigue_intra_match(gps_df: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula fatiga intra-partido comparando Z4 entre 1er y 2do tiempo.
    Devuelve DataFrame con jugador, fecha, z4_1er, z4_2do, caida_pct.
    """
    drill1 = gps_df[gps_df["segmento"].isin(["1er_tiempo", "drill_1"])].copy()
    drill2 = gps_df[gps_df["segmento"].isin(["2do_tiempo", "drill_2"])].copy()

    if drill1.empty or drill2.empty:
        return pd.DataFrame()

    d1 = drill1[["fecha", "jugador", "distancia_z4_m"]].rename(
        columns={"distancia_z4_m": "z4_1er_tiempo"}
    )
    d2 = drill2[["fecha", "jugador", "distancia_z4_m"]].rename(
        columns={"distancia_z4_m": "z4_2do_tiempo"}
    )

    fatigue = d1.merge(d2, on=["fecha", "jugador"], how="inner")

    # Calcular caida porcentual
    fatigue["caida_z4_pct"] = np.where(
        fatigue["z4_1er_tiempo"] > 0,
        ((fatigue["z4_1er_tiempo"] - fatigue["z4_2do_tiempo"]) / fatigue["z4_1er_tiempo"]) * 100,
        0,
    )

    return fatigue.sort_values(["fecha", "jugador"]).reset_index(drop=True)


if __name__ == "__main__":
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from core.merge import load_and_merge

    static_path = os.path.join(os.path.dirname(__file__), "..", "..", "static")
    gps_df, merged, rpe_df = load_and_merge(static_path)

    featured = compute_features(merged)
    print("=== Features ===")
    cols = ["fecha", "jugador", "high_intensity_load", "explosive_density", "metabolic_density", "carga_interna_au", "acr", "incremento_semanal_pct"]
    print(featured[cols].head(15).to_string())

    print("\n=== Fatiga Intra-Partido ===")
    fatigue = compute_fatigue_intra_match(gps_df)
    if not fatigue.empty:
        print(fatigue.head(15).to_string())
    else:
        print("Sin datos de fatiga intra-partido")

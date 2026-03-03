"""
Merge de datos GPS y RPE por jugador + fecha.

GPS: multiples registros por jugador/fecha (drills + sesion completa)
RPE: puede tener multiples registros por jugador/fecha (multiples sesiones en un dia)

Para el merge usamos:
- GPS: solo registros "sesion_completa" (no drills individuales)
- RPE: promedio del dia si hay multiples
"""

import os
import sys
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from parsers.gpexe_parser import parse_all_sessions
from parsers.rpe_parser import parse_rpe_xlsx


def load_and_merge(static_dir: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Carga GPS y RPE, los mergea, y devuelve:
    - gps_df: todos los registros GPS (incluyendo drills)
    - merged_df: GPS sesion_completa + RPE mergeados por jugador+fecha
    - rpe_df: todos los registros RPE
    """
    # Cargar datos
    gps_df = parse_all_sessions(static_dir)
    rpe_path = os.path.join(static_dir, "RPE.xlsx")
    rpe_df = parse_rpe_xlsx(rpe_path)

    # GPS: filtrar solo sesion_completa para el merge
    gps_sessions = gps_df[gps_df["segmento"] == "sesion_completa"].copy()

    # RPE: promediar por jugador+fecha (por si hay multiples registros en un dia)
    rpe_daily = rpe_df.groupby(["fecha", "jugador"]).agg(
        rpe=("rpe", "mean")
    ).reset_index()

    # Asegurar tipos compatibles
    gps_sessions["fecha"] = pd.to_datetime(gps_sessions["fecha"]).dt.date
    rpe_daily["fecha"] = pd.to_datetime(rpe_daily["fecha"]).dt.date

    # Merge left (GPS como base, RPE se une si existe)
    merged = gps_sessions.merge(
        rpe_daily,
        on=["fecha", "jugador"],
        how="left",
        suffixes=("", "_rpe"),
    )

    merged = merged.sort_values(["fecha", "jugador"]).reset_index(drop=True)

    return gps_df, merged, rpe_df


if __name__ == "__main__":
    static_path = os.path.join(os.path.dirname(__file__), "..", "..", "static")
    gps_df, merged, rpe_df = load_and_merge(static_path)

    print(f"GPS total: {len(gps_df)} registros")
    print(f"RPE total: {len(rpe_df)} registros")
    print(f"Merged (sesion_completa + RPE): {len(merged)} registros")
    print(f"  - Con RPE: {merged['rpe'].notna().sum()}")
    print(f"  - Sin RPE: {merged['rpe'].isna().sum()}")

    print(f"\nJugadores en merged: {merged['jugador'].nunique()}")
    print(f"Fechas en merged: {sorted(merged['fecha'].unique())}")

    print(f"\nEjemplo merged (primeros 10):")
    cols = ["fecha", "jugador", "tipo_sesion", "minutos_jugados", "distancia_total_m", "bursts", "eventos_metabolicos", "rpe"]
    print(merged[cols].head(10).to_string())

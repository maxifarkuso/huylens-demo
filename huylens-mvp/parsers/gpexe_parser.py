"""
Parser para CSVs exportados desde GPExe.

Formato:
- Separador: ;
- Decimales: , (formato europeo)
- Duracion: mm:ss
- Filas resumen: "sin asignar" y "Team" (se filtran)
- Zonas de velocidad al pie del archivo (se ignoran)
"""

import os
import glob
import re
import pandas as pd
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from core.name_mapping import normalize_gps_name


def _parse_duration(duration_str: str) -> float:
    """Convierte 'mm:ss' a minutos float."""
    if pd.isna(duration_str):
        return None
    duration_str = str(duration_str).strip()
    match = re.match(r"(\d+):(\d+)", duration_str)
    if match:
        minutes = int(match.group(1))
        seconds = int(match.group(2))
        return minutes + seconds / 60.0
    return None


def _parse_decimal(value) -> float:
    """Convierte string con coma decimal a float."""
    if pd.isna(value):
        return None
    s = str(value).strip()
    if s == "" or s == ",":
        return None
    s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _detect_segment(etiquetas: str, filename: str) -> str:
    """Detecta el segmento (1er tiempo, 2do tiempo, drill N, o sesion completa)."""
    fname_lower = filename.lower()
    if "drill 1" in fname_lower:
        if etiquetas and "1er tiempo" in str(etiquetas).lower():
            return "1er_tiempo"
        return "drill_1"
    elif "drill 2" in fname_lower:
        if etiquetas and "2do tiempo" in str(etiquetas).lower():
            return "2do_tiempo"
        return "drill_2"
    elif "drill 3" in fname_lower:
        return "drill_3"
    elif "drill 4" in fname_lower:
        return "drill_4"
    elif "sheet" in fname_lower:
        return "sesion_completa"
    return "sesion_completa"


def parse_gpexe_csv(filepath: str) -> pd.DataFrame:
    """Parsea un CSV individual de GPExe y devuelve DataFrame estandarizado."""
    filename = os.path.basename(filepath)

    df = pd.read_csv(filepath, sep=";", encoding="utf-8")

    # Filtrar filas vacias y resumen
    if "atleta" not in df.columns:
        return pd.DataFrame()

    df = df[df["atleta"].notna()]
    df = df[~df["atleta"].isin(["Team", "sin asignar"])]
    df = df[df["atleta"].str.strip() != ""]

    if df.empty:
        return pd.DataFrame()

    # Extraer datos
    rows = []
    for _, row in df.iterrows():
        fecha_str = str(row.get("start date/time", "")).strip()
        fecha = pd.to_datetime(fecha_str, errors="coerce")
        if pd.isna(fecha):
            fecha = None

        categoria = str(row.get("categoria", "")).strip()
        tipo_sesion = "match" if "MATCH" in categoria.upper() else "training"

        etiquetas = str(row.get("etiquetas", "")).strip()
        segmento = _detect_segment(etiquetas, filename)

        titular_raw = str(row.get("inicial", "")).strip().upper()
        titular = titular_raw in ("VERDADERO", "TRUE", "1")

        jugador_gps = str(row["atleta"]).strip()
        jugador = normalize_gps_name(jugador_gps)

        rows.append(
            {
                "fecha": fecha.date() if fecha else None,
                "fecha_hora": fecha,
                "jugador": jugador,
                "jugador_gps_original": jugador_gps,
                "tipo_sesion": tipo_sesion,
                "etiqueta": etiquetas,
                "segmento": segmento,
                "titular": titular,
                "minutos_jugados": _parse_duration(row.get("duración (mm:ss)")),
                "distancia_total_m": _parse_decimal(row.get("distance (m)")),
                "velocidad_maxima_kmh": _parse_decimal(row.get("max speed (km/h)")),
                "distancia_z2_m": _parse_decimal(row.get("distance/speed Z2 (m)")),
                "distancia_z3_m": _parse_decimal(row.get("distance/speed Z3 (m)")),
                "distancia_z4_m": _parse_decimal(row.get("distance/speed Z4 (m)")),
                "bursts": _parse_decimal(row.get("bursts")),
                "aceleraciones_fuertes": _parse_decimal(row.get("acc events")),
                "eventos_metabolicos": _parse_decimal(row.get("met power events")),
                "tiempo_recuperacion_mpe_s": _parse_decimal(
                    row.get("MPE rec avg time (s)")
                ),
                "archivo_origen": filepath,
            }
        )

    return pd.DataFrame(rows)


def parse_all_sessions(static_dir: str) -> pd.DataFrame:
    """Parsea todas las carpetas de sesiones en static/ y devuelve DataFrame unificado."""
    all_frames = []

    for folder in sorted(os.listdir(static_dir)):
        folder_path = os.path.join(static_dir, folder)
        if not os.path.isdir(folder_path) or folder.startswith("."):
            continue

        csv_files = glob.glob(os.path.join(folder_path, "*.csv"))
        for csv_file in sorted(csv_files):
            df = parse_gpexe_csv(csv_file)
            if not df.empty:
                all_frames.append(df)

    if not all_frames:
        return pd.DataFrame()

    result = pd.concat(all_frames, ignore_index=True)
    result = result.sort_values(["fecha", "jugador", "segmento"]).reset_index(
        drop=True
    )
    return result


if __name__ == "__main__":
    static_path = os.path.join(os.path.dirname(__file__), "..", "..", "static")
    df = parse_all_sessions(static_path)
    print(f"Total registros: {len(df)}")
    print(f"Jugadores unicos: {df['jugador'].nunique()}")
    print(f"Fechas unicas: {df['fecha'].nunique()}")
    print(f"Sesiones por tipo: {df['tipo_sesion'].value_counts().to_dict()}")
    print(f"Segmentos: {df['segmento'].value_counts().to_dict()}")
    print(f"\nPrimeros registros:")
    print(df[["fecha", "jugador", "tipo_sesion", "segmento", "minutos_jugados", "distancia_total_m", "bursts"]].head(10).to_string())

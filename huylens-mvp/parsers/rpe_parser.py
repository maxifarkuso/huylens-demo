"""
Parser para RPE.xlsx exportado del club.

Formato:
- Hoja "RPE"
- Primera fila: JUGADORES + fechas (datetime)
- Columnas intermedias "PS" (Promedio Semanal) y repeticion de JUGADORES: se ignoran
- Valores: 0-10 (Borg CR10), "REG" (~4), "REC" (~2), "," (corrupto → NaN)
- Ultima fila "PROMEDIO": se filtra
"""

import os
import openpyxl
import pandas as pd
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from core.name_mapping import normalize_rpe_name

# Mapeo de valores especiales a numerico
SPECIAL_VALUES = {
    "REG": 4.0,
    "REC": 2.0,
}


def _parse_rpe_value(value) -> float:
    """Convierte un valor RPE a float. Maneja especiales y corruptos."""
    if value is None:
        return None

    if isinstance(value, (int, float)):
        return float(value)

    s = str(value).strip().upper()
    if s in SPECIAL_VALUES:
        return SPECIAL_VALUES[s]

    if s in ("", ",", "-", "N/A"):
        return None

    # Intentar formulas residuales (ej: "=AVERAGE(...)")
    if s.startswith("="):
        return None

    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None


def parse_rpe_xlsx(filepath: str) -> pd.DataFrame:
    """Parsea RPE.xlsx y devuelve DataFrame con columnas: fecha, jugador, rpe."""
    wb = openpyxl.load_workbook(filepath, data_only=True)
    ws = wb["RPE"]

    # Leer header (primera fila) para obtener fechas
    header_row = list(ws.iter_rows(min_row=1, max_row=1, values_only=True))[0]

    # Identificar columnas con fechas validas
    date_columns = []
    for col_idx, cell_val in enumerate(header_row):
        if col_idx == 0:
            continue  # primera columna es JUGADORES
        if hasattr(cell_val, "date") or (
            isinstance(cell_val, str) and cell_val.startswith("20")
        ):
            try:
                if hasattr(cell_val, "date"):
                    date_columns.append((col_idx, cell_val.date()))
                else:
                    date_columns.append(
                        (col_idx, pd.to_datetime(cell_val).date())
                    )
            except Exception:
                continue
        # Ignorar columnas "PS", "JUGADORES", "jUGADORES", etc.

    # Leer datos de jugadores
    rows = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        player_name = row[0]
        if player_name is None:
            continue

        player_str = str(player_name).strip()
        if player_str.upper() in ("PROMEDIO", ""):
            continue

        jugador = normalize_rpe_name(player_str)

        for col_idx, fecha in date_columns:
            if col_idx < len(row):
                rpe_value = _parse_rpe_value(row[col_idx])
                if rpe_value is not None:
                    rows.append(
                        {
                            "fecha": fecha,
                            "jugador": jugador,
                            "rpe": rpe_value,
                        }
                    )

    wb.close()

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(["fecha", "jugador"]).reset_index(drop=True)

    return df


if __name__ == "__main__":
    rpe_path = os.path.join(os.path.dirname(__file__), "..", "..", "static", "RPE.xlsx")
    df = parse_rpe_xlsx(rpe_path)
    print(f"Total registros RPE: {len(df)}")
    print(f"Jugadores unicos: {df['jugador'].nunique()}")
    print(f"Fechas unicas: {df['fecha'].nunique()}")
    print(f"Rango fechas: {df['fecha'].min()} a {df['fecha'].max()}")
    print(f"RPE promedio: {df['rpe'].mean():.1f}")
    print(f"RPE min/max: {df['rpe'].min()}/{df['rpe'].max()}")
    print(f"\nPrimeros registros:")
    print(df.head(15).to_string())
    print(f"\nRegistros por jugador:")
    print(df.groupby("jugador").size().sort_values(ascending=False).head(10).to_string())

"""
Stress Score v0.2

Formula:
  (0.35 × ACR_norm) + (0.20 × Inc_norm) + (0.15 × Exp_norm) + (0.10 × Met_norm) + (0.20 × RPE_norm)

Sin RPE:
  (0.4375 × ACR_norm) + (0.25 × Inc_norm) + (0.1875 × Exp_norm) + (0.125 × Met_norm)

Normalizacion: min-max por jugador, fallback a global del plantel.
Clasificacion: Verde (0-39), Amarillo (40-69), Rojo (70-100).
"""

import pandas as pd
import numpy as np


# Pesos v0.2
WEIGHTS = {
    "acr": 0.35,
    "incremento": 0.20,
    "explosive": 0.15,
    "metabolic": 0.10,
    "rpe": 0.20,
}

# Pesos sin RPE (redistribucion proporcional)
WEIGHTS_NO_RPE = {
    "acr": 0.4375,
    "incremento": 0.25,
    "explosive": 0.1875,
    "metabolic": 0.125,
}

# Umbrales para explicabilidad
ACR_RISK_THRESHOLD = 1.3
ACR_HIGH_RISK_THRESHOLD = 1.5
INCREMENT_ALERT = 20.0
INCREMENT_STRONG_ALERT = 30.0
RPE_HIGH_THRESHOLD = 7.0
RPE_DISSOCIANCE_GPS_LOW = 0.3  # percentil bajo de explosive_density


def _normalize_series(series: pd.Series, player_data: pd.Series = None) -> pd.Series:
    """Normaliza a 0-100 usando min-max. Usa datos del jugador si disponibles."""
    ref = player_data if player_data is not None and len(player_data) > 1 else series

    vmin = ref.min()
    vmax = ref.max()

    if pd.isna(vmin) or pd.isna(vmax) or vmin == vmax:
        return pd.Series(50.0, index=series.index)

    normalized = ((series - vmin) / (vmax - vmin)) * 100
    return normalized.clip(0, 100)


def compute_stress_scores(featured_df: pd.DataFrame) -> pd.DataFrame:
    """Calcula Stress Score v0.2 para cada registro."""
    df = featured_df.copy()

    # Componentes a normalizar
    components = {
        "acr": "acr",
        "incremento": "incremento_semanal_pct",
        "explosive": "explosive_density",
        "metabolic": "metabolic_density",
        "rpe": "rpe",
    }

    # Normalizar cada componente (por jugador si hay suficientes datos, sino global)
    for comp_key, col_name in components.items():
        norm_col = f"{comp_key}_norm"
        df[norm_col] = np.nan

        for jugador in df["jugador"].unique():
            mask = df["jugador"] == jugador
            player_vals = df.loc[mask, col_name]

            if player_vals.notna().sum() > 1:
                df.loc[mask, norm_col] = _normalize_series(
                    df.loc[mask, col_name], player_vals
                )
            else:
                # Fallback: normalizar contra todo el plantel
                global_vals = df[col_name].dropna()
                if len(global_vals) > 1:
                    df.loc[mask, norm_col] = _normalize_series(
                        df.loc[mask, col_name], global_vals
                    )
                else:
                    df.loc[mask, norm_col] = 50.0

    # Calcular Stress Score
    df["stress_score"] = np.nan

    for idx in df.index:
        has_rpe = pd.notna(df.loc[idx, "rpe_norm"])

        if has_rpe:
            weights = WEIGHTS
            score = sum(
                weights[k] * (df.loc[idx, f"{k}_norm"] if pd.notna(df.loc[idx, f"{k}_norm"]) else 50.0)
                for k in weights
            )
        else:
            weights = WEIGHTS_NO_RPE
            score = sum(
                weights[k] * (df.loc[idx, f"{k}_norm"] if pd.notna(df.loc[idx, f"{k}_norm"]) else 50.0)
                for k in weights
            )

        df.loc[idx, "stress_score"] = min(max(score, 0), 100)

    # Clasificacion
    df["clasificacion"] = pd.cut(
        df["stress_score"],
        bins=[-1, 39, 69, 100],
        labels=["Verde", "Amarillo", "Rojo"],
    )

    # Explicabilidad
    df["motivos"] = df.apply(_generate_explanation, axis=1)

    # Flag de datos limitados
    df["datos_limitados"] = df["incremento_semanal_pct"].isna()

    return df


def _generate_explanation(row) -> str:
    """Genera texto explicativo del score."""
    motivos = []

    # ACR
    acr = row.get("acr")
    if pd.notna(acr):
        if acr > ACR_HIGH_RISK_THRESHOLD:
            motivos.append(f"Ratio agudo/cronico de {acr:.2f} — zona de alto riesgo (>1.5)")
        elif acr > ACR_RISK_THRESHOLD:
            motivos.append(f"Ratio agudo/cronico de {acr:.2f} — zona de riesgo moderado")

    # Incremento semanal
    inc = row.get("incremento_semanal_pct")
    if pd.notna(inc):
        if inc > INCREMENT_STRONG_ALERT:
            motivos.append(f"Aumento del {inc:.0f}% respecto a la semana anterior (alerta fuerte)")
        elif inc > INCREMENT_ALERT:
            motivos.append(f"Aumento del {inc:.0f}% respecto a la semana anterior")

    # RPE
    rpe = row.get("rpe")
    if pd.notna(rpe):
        if rpe >= 9:
            motivos.append(f"RPE muy alto ({rpe:.1f}/10) — esfuerzo percibido cerca del maximo")
        elif rpe >= RPE_HIGH_THRESHOLD:
            motivos.append(f"RPE elevado ({rpe:.1f}/10)")

    # Disonancia GPS/RPE
    if pd.notna(rpe) and rpe >= 8:
        exp_density = row.get("explosive_density")
        if pd.notna(exp_density) and exp_density < 0.3:
            motivos.append("Disonancia carga externa/interna — GPS indica baja intensidad pero RPE alto. Posible fatiga oculta")

    # Densidad explosiva alta
    exp_norm = row.get("explosive_norm")
    if pd.notna(exp_norm) and exp_norm > 80:
        motivos.append("Densidad explosiva muy alta respecto a su historico")

    # Datos limitados
    if pd.isna(row.get("incremento_semanal_pct")):
        motivos.append("* Datos historicos insuficientes para calcular incremento semanal y ACWR real")

    if not row.get("rpe") or pd.isna(row.get("rpe")):
        motivos.append("* Sin dato de RPE para esta sesion")

    if not motivos:
        motivos.append("Carga dentro de parametros normales")

    return " | ".join(motivos)


if __name__ == "__main__":
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from core.merge import load_and_merge
    from core.features import compute_features

    static_path = os.path.join(os.path.dirname(__file__), "..", "..", "static")
    gps_df, merged, rpe_df = load_and_merge(static_path)
    featured = compute_features(merged)
    scored = compute_stress_scores(featured)

    print("=== Stress Score Results ===")
    cols = ["fecha", "jugador", "stress_score", "clasificacion", "rpe", "acr"]
    print(scored[cols].sort_values("stress_score", ascending=False).head(20).to_string())

    print(f"\n=== Distribucion ===")
    print(scored["clasificacion"].value_counts().to_string())

    print(f"\n=== Ejemplo Explicabilidad (top 5 scores) ===")
    top5 = scored.nlargest(5, "stress_score")
    for _, row in top5.iterrows():
        print(f"\n{row['jugador']} ({row['fecha']}) — Score: {row['stress_score']:.1f} [{row['clasificacion']}]")
        print(f"  {row['motivos']}")

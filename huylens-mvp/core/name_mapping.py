"""
Normalizacion de nombres entre fuentes GPS (GPExe) y RPE.

GPS usa APELLIDO NOMBRE (ej: "CARDOZO SEBASTIAN")
RPE usa solo APELLIDO o abreviatura (ej: "CARDOZO", "F. GARCIA")

La clave canonica es el nombre RPE (mas corto, mas estable).
"""

# Mapeo: GPS name -> RPE canonical name
GPS_TO_CANONICAL = {
    "ANDUEZA FEDERICO": "ANDUEZA",
    "CARDOZO SEBASTIAN": "CARDOZO",
    "CARROZO HERNAN": "CARROSO",
    "CODAGNONE AGUSTIN": "CODANONE",
    "COLOMBINO ADRIAN": "COLOMBINO",
    "COPPELOTI MATEO": "COPPELOTTI",
    "COUGO AYRTON": "COUGO",
    "DELEON FACUNDO": "DELEON",
    "DOSSANTOS JONATAN": "DOS SANTOS",
    "FERNANDEZ FABRICIO": "FABRICIO",
    "FERNANDEZ NICOLAS": "NICOLAS",
    "GARCIA FEDE": "F. GARCIA",
    "GARY SILVA": "GARY",
    "KIDD FACUNDO": "KIDD",
    "LEMMO IGNACIO": "LEMMO",
    "LOPEZ NAHUEL": "NAHUEL L",
    "MARTIN MAURO": "MARTIN",
    "PAOLINI MARCOS": "PAOLINI",
    "PAZ AGUSTIN": "PAZ",
    "PINEYRO AGUSTIN": "PINHEIRO",
    "RIVERO JUANSE": "RIVERO",
    "SANCHE DIEGO": "SANCHEZ",
    "SILVA GONZALO": "SILVA",
    "SOLLEIRO JOAQUIN": "SOLLEIRO",
    "TRASANTE GIAN": "TRASANTE",
    "VIERA SANTIAGO": "VIERA",
}

# Jugadores que solo aparecen en RPE (no en los CSVs GPS disponibles)
RPE_ONLY = ["MERHING", "REQUENA"]


def normalize_gps_name(gps_name: str) -> str:
    """Convierte nombre GPS al nombre canonico RPE."""
    gps_name = gps_name.strip().upper()
    return GPS_TO_CANONICAL.get(gps_name, gps_name)


def normalize_rpe_name(rpe_name: str) -> str:
    """Normaliza nombre RPE (trim + upper)."""
    return rpe_name.strip().upper()

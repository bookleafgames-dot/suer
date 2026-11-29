"""Configuración de la simulación de Suer. Cambia aquí modelos, topes y horarios."""

ZONA = "Europe/Madrid"

# Modelos por nivel de llamada
MODELOS = {
    "rapido": "claude-haiku-5-5",      # decisiones, árbitro, noticias
    "literario": "claude-sonnet-5-5",  # conversaciones, tertulia, notas, diarios, sueños
}

# Precios en dólares por millón de tokens (entrada, salida, escritura de caché, lectura de caché)
PRECIOS = {
    "claude-haiku-5-5": (0.10, 0.50, 0.125, 0.01),
    "claude-sonnet-5-5": (2.00, 10.00, 2.50, 0.10),
}

# Tope de gasto (dólares). Al pasar TOPE_DEGRADAR, todo pasa al modelo rápido.
# Al pasar TOPE_PARAR, el motor deja de llamar a la API (los personajes «no hacen nada»).
TOPE_DEGRADAR = 30.0
TOPE_PARAR = 38.0

# Tiempo real: coordenadas de una ciudad de la costa (por defecto, cerca de Reus)
METEO_LAT = 41.155
METEO_LON = 1.107

# Límites por bloque, para controlar el coste
MAX_CONVERSACIONES = 3
MAX_NOTAS_LITERARIAS = 4
MAX_TURNOS_CONVERSACION = 12
UMBRAL_CARGA = 14
MAX_ANOMALIAS_SEMANA = 4

# Experiencias visionarias: le ocurren a una sola persona, al azar
VISION_PROB = 0.02           # probabilidad base por persona despierta y bloque
MAX_VISIONES_DIA = 2
MAX_VISIONES_PERSONA = 2     # en toda la semana
MAX_VISIONES_SEMANA = 8

# Iniciativas: cosas que los vecinos deciden crear (un museo, una revista, una ruta...)
MAX_INICIATIVAS_ACTIVAS = 4
MAX_INAUGURACIONES = 4

# Gente nueva: cada noche la IA decide si aparece alguien (casi nunca)
MAX_LLEGADAS = 2

# Susurros: si es True, solo cuentan los del dueño del repositorio
SUSURROS_SOLO_DUENO = False

# Duración de la simulación en días
DIAS = 7

# Bloques del día: (id, hora local, desfase en días respecto al día simulado)
BLOQUES = [
    ("alba", "07:00", 0),
    ("manana", "09:30", 0),
    ("mediodia", "12:00", 0),
    ("comida", "14:00", 0),
    ("tarde", "16:30", 0),
    ("crepusculo", "19:00", 0),
    ("noche", "21:30", 0),
    ("sueno", "00:00", 1),
]
NOMBRE_BLOQUE = {
    "alba": "Alba", "manana": "Mañana", "mediodia": "Mediodía", "comida": "Comida",
    "tarde": "Tarde", "crepusculo": "Crepúsculo", "noche": "Noche", "sueno": "Sueño",
}
DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

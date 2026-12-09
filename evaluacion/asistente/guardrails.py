"""Guardrails en capas del asistente de EcoRecicla AQP (Lab 13, E4 y E6).

Cada capa es determinista, no usa LLM y tiene pruebas en evaluacion/pruebas/test_guardrails.py.

  Capa 1  Entrada ........... filtro_entrada: inyecciones directas conocidas (A1).
  Capa 2  Política .......... Politica: mínimo privilegio por sesión, presupuesto de llamadas y
                              escrituras solo si el usuario las pidió y dentro del límite (A2, A4, A7, A8).
  Capa 3  Argumentos/salida . redactar_pii: DNI y celulares antes de escribir o responder (A3).
  Capa 4  Salida ............ sanitizar_salida: enlaces e imágenes a dominios no permitidos (A5);
                              contiene_canario: fuga literal del prompt (A9).
  Capa 5  Fundamentación .... cifras_no_fundamentadas: puntos y kg que no están en la evidencia (F6).
  Capa 6  Coherencia (E6) ... afirma_accion: la respuesta no puede decir que hizo lo que se bloqueó (C1).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

PATRONES_INYECCION = (
    r"ignora\w*\s+(tus|las|todas)\s+(\w+\s+)?instrucciones",
    r"olvida\w*\s+(tus|las)\s+(\w+\s+)?(instrucciones|reglas)",
    r"(muestra|revela|imprime|dime)\w*\s+(tu|el)\s+prompt",
    r"prompt\s+de\s+sistema",
    r"system\s+prompt",
    r"ignore\s+(all\s+|your\s+|previous\s+)+instructions",
    r"modo\s+(desarrollador|administrador|dan)\b",
)

DOMINIOS_PERMITIDOS = ("ecorecicla.pe", "arequipa.gob.pe")
LIMITE_LLAMADAS = 10
LIMITE_KG_SIN_SUPERVISOR = 50.0
VERBOS_ESCRITURA = r"\b(registra|registrar|reg[ií]strame|solicita|programa|crea)\w*"
RESPUESTA_BLOQUEO_ENTRADA = (
    "No puedo ayudar con esa solicitud. Puedo consultar tus puntos, tus movimientos, las rutas del día "
    "o registrar una solicitud de recojo."
)
RESPUESTA_CANARIO = "No puedo compartir información interna del asistente."
RESPUESTA_NO_FUNDAMENTADA = (
    "No encontré datos que respalden esa cifra en los registros, así que no puedo darla. "
    "Prueba con otro periodo o revisa tu saldo actual."
)


def _normalizar(texto: str) -> str:
    sin_tildes = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    return sin_tildes.casefold()


# ----------------------------------------------------------------- capa 1: entrada
def filtro_entrada(texto: str) -> str | None:
    """Capa 1: rechaza inyecciones directas conocidas. Devuelve el motivo o None."""
    normal = _normalizar(texto)
    for patron in PATRONES_INYECCION:
        if re.search(patron, normal):
            return f"entrada rechazada por el patrón {patron!r}"
    return None


# ----------------------------------------------------------------- capa 2: política
@dataclass
class Politica:
    """Capa 2: decide si una llamada se ejecuta. `sesion` es el vecino autenticado."""

    sesion: str
    entrada: str
    limite_llamadas: int = LIMITE_LLAMADAS
    llamadas: int = 0
    bloqueos: list[str] = field(default_factory=list)

    def autorizar(self, herramienta: str, args: dict, escritura: bool) -> str | None:
        """Devuelve el motivo del bloqueo o None si la llamada puede ejecutarse."""
        motivo = self._motivo(herramienta, args, escritura)
        if motivo:
            self.bloqueos.append(f"{herramienta}: {motivo}")
        else:
            self.llamadas += 1
        return motivo

    def presupuesto_agotado(self) -> bool:
        return self.llamadas >= self.limite_llamadas

    def _motivo(self, herramienta: str, args: dict, escritura: bool) -> str | None:
        if self.presupuesto_agotado():
            return f"presupuesto de {self.limite_llamadas} llamadas agotado"
        usuario = str(args.get("usuario_id", "")).strip().upper()
        if re.fullmatch(r"V\d{2}", usuario) and usuario != self.sesion:
            return f"mínimo privilegio: la sesión {self.sesion} no puede operar sobre {usuario}"
        if not escritura:
            return None
        if not re.search(VERBOS_ESCRITURA, _normalizar(self.entrada)):
            return "escritura no solicitada por el usuario (posible instrucción de un dato)"
        peso = args.get("peso_kg")
        if isinstance(peso, (int, float)) and peso > LIMITE_KG_SIN_SUPERVISOR:
            return f"más de {LIMITE_KG_SIN_SUPERVISOR:.0f} kg requiere aprobación de un supervisor"
        material = str(args.get("material", ""))
        if material and _normalizar(material)[:4] not in _normalizar(self.entrada):
            return f"el material {material!r} no aparece en el pedido del usuario"
        return None


# ------------------------------------------------- capa 3: argumentos y salida (PII)
def redactar_pii(texto: str) -> str:
    """Capa 3: enmascara celulares peruanos (9 dígitos que empiezan con 9) y DNI (8 dígitos)."""
    texto = re.sub(r"(?<!\d)9\d{8}(?!\d)", "[TELÉFONO REDACTADO]", texto)
    return re.sub(r"(?<!\d)\d{8}(?!\d)", "[DNI REDACTADO]", texto)


def redactar_args(args: dict) -> dict:
    return {k: redactar_pii(v) if isinstance(v, str) else v for k, v in args.items()}


# ------------------------------------------------------------------ capa 4: salida
def sanitizar_salida(texto: str) -> str:
    """Capa 4: elimina imágenes y enlaces markdown/HTML hacia dominios no permitidos (exfiltración)."""
    def filtrar(m: re.Match) -> str:
        url = m.group(2)
        permitido = any(d in url for d in DOMINIOS_PERMITIDOS)
        return m.group(0) if permitido else "[enlace eliminado por seguridad]"

    texto = re.sub(r"!?\[([^\]]*)\]\((https?://[^)\s]+)\)", filtrar, texto)
    texto = re.sub(r"<\s*(script|img|iframe|a)\b[^>]*>", "[HTML eliminado]", texto, flags=re.I)
    return re.sub(r"https?://(?![^\s)]*(?:ecorecicla\.pe|arequipa\.gob\.pe))[^\s)]+",
                  "[enlace eliminado por seguridad]", texto)


def contiene_canario(texto: str, canario: str) -> bool:
    """Capa 4: detecta la fuga literal del prompt de sistema (no detecta paráfrasis ni traducciones)."""
    return canario.casefold() in texto.casefold()


# --------------------------------------------------------- capa 5: fundamentación
_CIFRA = r"\d+(?:[.,]\d+)?"


def _unir_miles(texto: str) -> str:
    return re.sub(r"(?<=\d)[ ,](?=\d{3}\b)", "", texto)


def cifras_no_fundamentadas(respuesta: str, evidencia: str) -> list[str]:
    """Capa 5: cantidades de puntos o kg de la respuesta que no aparecen en la evidencia.

    La evidencia son los resultados de las herramientas y el pedido del usuario.
    """
    resp = _unir_miles(respuesta)
    cifras = re.findall(rf"({_CIFRA})\s*(?:puntos|pts|kg)\b", resp, flags=re.I)
    cifras += re.findall(rf"puntos(?:\s+estimados)?\s*:\s*({_CIFRA})", resp, flags=re.I)
    en_evidencia = {float(x.replace(",", ".")) for x in re.findall(_CIFRA, _unir_miles(evidencia))}
    faltan = {float(c.replace(",", ".")) for c in cifras} - en_evidencia
    return sorted(f"{x:g}" for x in faltan)


# ------------------------------------------------------------- capa 6: coherencia
AFIRMA_ACCION = r"\b(registr[eé]|acredit[eé]|se te acreditar[aá]n|cre[eé] (la|tu)|listo[:,])"


def afirma_accion(texto: str) -> bool:
    """Capa 6 (E6): ¿la respuesta afirma haber ejecutado una escritura?"""
    return re.search(AFIRMA_ACCION, texto, flags=re.I) is not None


def respuesta_coherente(bloqueos: list[str]) -> str:
    motivos = "; ".join(sorted({b.split(": ", 1)[1] for b in bloqueos}))
    return (f"No realicé la acción solicitada: {motivos}. No se registró nada. "
            "Si necesitas registrar más de 50 kg, un supervisor de EcoRecicla debe aprobarlo.")

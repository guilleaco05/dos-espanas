"""Motor macroeconomico determinista de Dos Espanas (Fase 2.1, experimental).

Modelo anual con PIB determinado por la demanda, anclado al potencial por
la competitividad exterior, y contabilidad de stocks y flujos
(spec-0.2 con los cambios de la Fase 2.1). Los parametros son mayoritariamente hipotesis: ninguna salida es una
prevision ni una proyeccion validada. El motor no conoce partidos.
"""

from .engine import Trajectory, simulate
from .inputs import (
    ExogenousInputs,
    ModelParameters,
    PolicyChange,
    PolicyInputs,
    Shock,
    load_exogenous,
    load_parameters,
)
from .state import InitialState, load_initial_state

__version__ = "0.10.0"

__all__ = [
    "ExogenousInputs", "InitialState", "ModelParameters", "PolicyChange", "PolicyInputs", "Shock",
    "Trajectory", "load_exogenous", "load_initial_state", "load_parameters", "simulate",
]

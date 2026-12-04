"""Extiende la política Lab 10 sin modificar su implementación original."""
import json
from agentes.agente.politica import Politica, Decision


class PoliticaMCP(Politica):
    def __init__(self, herramientas, aprobar):
        super().__init__(herramientas_permitidas=set(herramientas.catalogo()), max_pasos=12)
        self.escrituras = herramientas.herramientas_de_escritura() | {'registrar_solicitud'}
        self.aprobar = aprobar
        self.aprobaciones = []

    def evaluar(self, accion, args, paso):
        decision = super().evaluar(accion, args, paso)
        if not decision.permitido or accion not in self.escrituras:
            return decision
        permitido = self.aprobar(accion, args)
        self.aprobaciones.append({'paso': paso, 'accion': accion, 'args': dict(args), 'aprobado': permitido})
        return Decision(permitido, '' if permitido else 'El humano rechazó la escritura MCP')


def aprobar_terminal(accion, args):
    print('\nESCRITURA MCP PROPUESTA:', accion)
    print(json.dumps(args, ensure_ascii=False, indent=2))
    try:
        return input('¿Autoriza crear el registro de demostración? [s/n]: ').strip().lower() == 's'
    except (EOFError, KeyboardInterrupt):
        return False

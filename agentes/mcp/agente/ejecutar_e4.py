"""Ejecutar desde la raíz: python -m agentes.mcp.agente.ejecutar_e4"""
import json
from pathlib import Path
from agentes.agente.nucleo import Agente
from agentes.agente.modelos import ModeloInteractivo
from agentes.mcp.agente.herramientas_mcp import HerramientasMCP
from agentes.mcp.agente.politica_mcp import PoliticaMCP, aprobar_terminal

BASE = Path(__file__).resolve().parents[1]


def main():
    trazas = BASE / 'trazas'
    trayectorias = BASE / 'trayectorias'
    for p in (trazas, trayectorias):
        p.mkdir(exist_ok=True)
    trafico = trazas / 'mcp_trafico.jsonl'
    if trafico.exists():
        raise SystemExit('Ya existe una traza E4. Archívela antes de repetir la ejecución para no mezclar evidencias.')
    with HerramientasMCP(trafico) as h:
        print('Servidor MCP conectado. Protocolo:', h.protocolo)
        politica = PoliticaMCP(h, aprobar_terminal)
        objetivo = ('Consulta los puntos del vecino V01 y las rutas activas de Yanahuara; registra 5 kg de PLASTICO para V01 en Yanahuara previa aprobación humana. '
                    'Como prueba de recuperación, realiza primero la consulta de puntos con X99 y corrige usando la observación. '
                    'No repitas una escritura exitosa. Resume únicamente resultados observados. '
                    'Devuelve un solo objeto JSON por turno: {"pensamiento":"resumen breve de la decisión","accion":"nombre","args":{}} '
                    'o {"pensamiento":"resumen breve","final":"respuesta"}. Catálogo: ' + json.dumps(h.catalogo(), ensure_ascii=False))
        agente = Agente('analista-mcp', ModeloInteractivo(str(trayectorias / 'decisiones_e4.json')), h, politica, objetivo, str(trazas / 'agente_e4.jsonl'))
        try:
            resultado = agente.ejecutar()
        finally:
            (trazas / 'aprobaciones_e4.json').write_text(json.dumps(politica.aprobaciones, ensure_ascii=False, indent=2), encoding='utf-8')
        print('\nRESULTADO FINAL:', resultado)
        print('Evidencias:', trafico, trazas / 'agente_e4.jsonl', trayectorias / 'decisiones_e4.json', sep='\n')


if __name__ == '__main__':
    main()

"""
Servicio de integración con IA (LLM).

Arquitectura preparada para conectarse a cualquier proveedor LLM:
  - Anthropic Claude (por defecto, recomendado)
  - OpenAI GPT-4
  - Mock inteligente (cuando no hay API key disponible)

La función `generate_summary` es el único punto de contacto con el LLM.
Si en el futuro se cambia de proveedor, solo se modifica este archivo.

Variables de entorno:
  AI_PROVIDER  → "anthropic" | "openai" | "mock"
  ANTHROPIC_API_KEY → clave de Anthropic
  OPENAI_API_KEY    → clave de OpenAI
"""

import os
import json
from datetime import datetime
from typing import List

from app.models.lead import Lead

# Lee configuración de entorno
AI_PROVIDER = os.getenv("AI_PROVIDER", "mock")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")


# ---------------------------------------------------------------------------
# Construcción del prompt
# ---------------------------------------------------------------------------

def build_prompt(leads: List[Lead]) -> str:
    """
    Construye el prompt que se enviará al LLM con los datos de los leads.

    Serializa los leads a un formato legible y estructurado.
    Un prompt bien construido es clave para obtener respuestas útiles del LLM.
    """
    if not leads:
        return "No hay leads disponibles para analizar con los filtros proporcionados."

    # Preparar resumen de datos en formato JSON legible
    leads_data = []
    for lead in leads:
        leads_data.append({
            "nombre": lead.nombre,
            "fuente": lead.fuente,
            "producto_interes": lead.producto_interes or "No especificado",
            "presupuesto_usd": lead.presupuesto,
            "fecha_registro": lead.created_at.strftime("%Y-%m-%d") if lead.created_at else "N/A",
        })

    prompt = f"""Eres un analista de marketing digital especializado en embudos de ventas.
Analiza los siguientes {len(leads)} leads de One Million Copy SAS y genera un resumen ejecutivo.

DATOS DE LEADS:
{json.dumps(leads_data, ensure_ascii=False, indent=2)}

Por favor proporciona:
1. **Análisis general**: Descripción del estado actual del pipeline de leads
2. **Fuente principal**: Canal de mayor captación y por qué es relevante
3. **Perfil del lead promedio**: Características comunes que identificas
4. **Oportunidades de presupuesto**: Análisis del potencial económico del grupo
5. **Recomendaciones estratégicas**: 3 acciones concretas para mejorar la conversión

Responde en español, de forma clara y accionable para el equipo comercial."""

    return prompt


# ---------------------------------------------------------------------------
# Proveedores LLM
# ---------------------------------------------------------------------------

async def call_anthropic(prompt: str) -> str:
    """
    Llama a la API de Anthropic Claude.
    Requiere ANTHROPIC_API_KEY en las variables de entorno.
    """
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        message = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        # Extraer el texto del primer bloque de contenido
        return message.content[0].text

    except ImportError:
        raise RuntimeError(
            "Librería 'anthropic' no instalada. Ejecuta: pip install anthropic"
        )
    except Exception as e:
        raise RuntimeError(f"Error al llamar a Anthropic API: {str(e)}")


async def call_openai(prompt: str) -> str:
    """
    Llama a la API de OpenAI GPT-4.
    Requiere OPENAI_API_KEY en las variables de entorno.
    """
    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1024,
        )
        return response.choices[0].message.content

    except ImportError:
        raise RuntimeError(
            "Librería 'openai' no instalada. Ejecuta: pip install openai"
        )
    except Exception as e:
        raise RuntimeError(f"Error al llamar a OpenAI API: {str(e)}")


def call_mock(leads: List[Lead]) -> str:
    """
    Respuesta mock inteligente — generada dinámicamente con los datos reales.

    No llama a ningún LLM externo. Produce un análisis coherente basado
    en los datos calculados localmente. Útil para demos y tests sin API key.
    """
    if not leads:
        return "No se encontraron leads con los filtros especificados."

    # Calcular métricas localmente
    total = len(leads)
    fuentes: dict = {}
    presupuestos = [l.presupuesto for l in leads if l.presupuesto is not None]

    for lead in leads:
        fuentes[lead.fuente] = fuentes.get(lead.fuente, 0) + 1

    fuente_principal = max(fuentes, key=fuentes.get) if fuentes else "N/A"
    promedio_ppto = round(sum(presupuestos) / len(presupuestos), 2) if presupuestos else 0
    max_ppto = max(presupuestos) if presupuestos else 0

    # Construir resumen estructurado
    fuentes_str = "\n".join([f"  - {f}: {c} leads ({round(c/total*100)}%)" for f, c in sorted(fuentes.items(), key=lambda x: x[1], reverse=True)])

    summary = f"""📊 RESUMEN EJECUTIVO DE LEADS — OMC Leads API
Generado el: {datetime.utcnow().strftime("%d/%m/%Y %H:%M")} UTC
[⚠️ Modo MOCK — configura AI_PROVIDER y tu API key para análisis con IA real]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. ANÁLISIS GENERAL
   Se analizaron {total} lead(s) activo(s). El pipeline muestra {'buena' if total > 5 else 'baja'} densidad de captación.
   {'Los leads tienen potencial económico identificado.' if presupuestos else 'La mayoría de leads no ha especificado presupuesto.'}

2. DISTRIBUCIÓN POR FUENTE
{fuentes_str}
   → Canal principal: {fuente_principal.upper()} ({fuentes.get(fuente_principal, 0)} leads)

3. PERFIL ECONÓMICO
   - Leads con presupuesto declarado: {len(presupuestos)} de {total}
   - Presupuesto promedio: ${promedio_ppto:,.2f} USD
   - Presupuesto máximo: ${max_ppto:,.2f} USD
   {'- Alta oportunidad: varios leads con presupuesto >$500 USD' if max_ppto > 500 else ''}

4. RECOMENDACIONES ESTRATÉGICAS
   ✅ Priorizar el canal {fuente_principal} — es el de mayor volumen. Aumentar inversión en ese canal.
   ✅ Contactar primero a los {len([l for l in leads if l.presupuesto and l.presupuesto > 300])} leads con presupuesto >$300 USD.
   ✅ Implementar seguimiento automático para leads sin teléfono registrado ({len([l for l in leads if not l.telefono])} leads).
   ✅ {'Diversificar fuentes de captación — hay concentración en pocos canales.' if len(fuentes) < 3 else 'Mantener la diversificación de canales actual.'}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Para análisis con IA real, configura AI_PROVIDER=anthropic y ANTHROPIC_API_KEY en .env
"""
    return summary


# ---------------------------------------------------------------------------
# Función principal — punto de entrada del servicio
# ---------------------------------------------------------------------------

async def generate_summary(leads: List[Lead]) -> str:
    """
    Genera el resumen ejecutivo usando el proveedor configurado en AI_PROVIDER.

    Flujo:
      1. Selecciona el proveedor según variable de entorno
      2. Construye el prompt con los datos de los leads
      3. Llama al LLM (o mock) y retorna la respuesta como texto
    """
    provider = AI_PROVIDER.lower()

    if provider == "anthropic" and ANTHROPIC_API_KEY:
        prompt = build_prompt(leads)
        return await call_anthropic(prompt)

    elif provider == "openai" and OPENAI_API_KEY:
        prompt = build_prompt(leads)
        return await call_openai(prompt)

    else:
        # Modo mock: no requiere API key ni conexión externa
        return call_mock(leads)

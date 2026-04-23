"""
Router de Webhook — simula la integración con Typeform.

Typeform (y herramientas similares como HubSpot, Zapier, etc.) envían
notificaciones HTTP POST cuando alguien llena un formulario.

Este endpoint recibe el payload de Typeform, extrae los campos relevantes
(nombre, email, teléfono, etc.) y crea automáticamente un lead en el sistema.

Flujo:
  Formulario Typeform → POST /leads/webhook → parse → create_lead
"""

from fastapi import APIRouter, Depends, Request, status, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import limiter
from app.schemas.lead import LeadCreate, FuenteEnum
from app.services import lead_service

router = APIRouter()


def parse_typeform_payload(payload: dict) -> LeadCreate:
    """
    Extrae los campos del lead desde el payload de Typeform.

    Typeform estructura las respuestas como una lista de objetos con:
      - field.ref  → identificador del campo en el formulario
      - answer     → respuesta del usuario

    Esta función mapea los refs conocidos a los campos del modelo Lead.
    Si un campo requerido no está presente, lanza un error descriptivo.
    """
    form_response = payload.get("form_response", {})
    answers = form_response.get("answers", [])

    # Construir un dict ref→value para acceso fácil
    fields: dict = {}
    for answer in answers:
        ref = answer.get("field", {}).get("ref", "")
        answer_type = answer.get("type", "")

        # Typeform usa distintos tipos según el campo del formulario
        if answer_type == "text":
            fields[ref] = answer.get("text")
        elif answer_type == "email":
            fields[ref] = answer.get("email")
        elif answer_type == "phone_number":
            fields[ref] = answer.get("phone_number")
        elif answer_type == "number":
            fields[ref] = answer.get("number")
        elif answer_type == "choice":
            # Campos de selección múltiple
            fields[ref] = answer.get("choice", {}).get("label")

    # Validar campos requeridos
    nombre = fields.get("nombre") or fields.get("name")
    email = fields.get("email")

    if not nombre or not email:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "El payload de Typeform debe incluir los campos 'nombre' y 'email'. "
                f"Campos recibidos: {list(fields.keys())}"
            ),
        )

    # Mapear fuente — si no viene en el form, se asigna 'otro'
    fuente_raw = fields.get("fuente", "otro").lower().replace(" ", "_")
    try:
        fuente = FuenteEnum(fuente_raw)
    except ValueError:
        fuente = FuenteEnum.otro

    # Presupuesto puede venir como número o string
    presupuesto_raw = fields.get("presupuesto")
    presupuesto = float(presupuesto_raw) if presupuesto_raw else None

    return LeadCreate(
        nombre=nombre,
        email=email,
        telefono=fields.get("telefono") or fields.get("phone"),
        fuente=fuente,
        producto_interes=fields.get("producto_interes") or fields.get("producto"),
        presupuesto=presupuesto,
    )


@router.post(
    "/webhook",
    status_code=status.HTTP_201_CREATED,
    summary="Webhook de Typeform",
    description=(
        "Recibe el payload de un webhook de Typeform y crea automáticamente un lead. "
        "Simula la integración con formularios externos de captura de leads."
    ),
    tags=["Webhook"],
)
@limiter.limit("60/minute")
def typeform_webhook(
    request: Request,
    payload: dict,          # Acepta cualquier JSON — Typeform tiene formato variable
    db: Session = Depends(get_db),
):
    """
    Endpoint webhook compatible con Typeform.

    No requiere autenticación por API Key ya que Typeform genera
    su propia firma de seguridad (webhook secret) que en un entorno real
    se verificaría con el header 'Typeform-Signature'.

    Payload de ejemplo:
    {
      "event_id": "abc123",
      "event_type": "form_response",
      "form_response": {
        "answers": [
          {"field": {"ref": "nombre"}, "type": "text", "text": "María García"},
          {"field": {"ref": "email"}, "type": "email", "email": "maria@ejemplo.com"},
          {"field": {"ref": "fuente"}, "type": "text", "text": "instagram"},
          {"field": {"ref": "presupuesto"}, "type": "number", "number": 500}
        ]
      }
    }
    """
    # Parsear el payload de Typeform a nuestro schema de Lead
    lead_data = parse_typeform_payload(payload)

    # Crear el lead usando el mismo servicio que el endpoint POST /leads
    lead = lead_service.create_lead(db, lead_data)

    return {
        "message": "Lead creado exitosamente desde webhook Typeform",
        "lead_id": lead.id,
        "nombre": lead.nombre,
        "email": lead.email,
    }

"""Definición de herramientas MCP y ejecución contra los modelos de menti2026."""

from __future__ import annotations

import json
import random
import string
from typing import Any

from flask import url_for

from app.models.survey import (
    Question,
    Response,
    Survey,
    SurveyImportError,
    SUPPORTED_CHART_TYPES,
    SUPPORTED_QUESTION_TYPES,
)

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        'name': 'listar_encuestas',
        'description': 'Lista todas las encuestas con id, título, código, estado e índice de pregunta activa.',
        'inputSchema': {'type': 'object', 'properties': {}},
    },
    {
        'name': 'obtener_encuesta',
        'description': 'Obtiene una encuesta por id o código de acceso.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'survey_id': {'type': 'string', 'description': 'UUID de la encuesta'},
                'access_code': {'type': 'string', 'description': 'Código numérico de acceso'},
            },
        },
    },
    {
        'name': 'crear_encuesta',
        'description': 'Crea una encuesta nueva en estado borrador (standby).',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'title': {'type': 'string', 'description': 'Título de la encuesta'},
                'access_code': {
                    'type': 'string',
                    'description': 'Código de acceso (4 dígitos recomendado); se genera si se omite',
                },
                'require_participant_info': {
                    'type': 'boolean',
                    'description': 'Si se pide nombre y empresa al participante',
                },
            },
            'required': ['title'],
        },
    },
    {
        'name': 'actualizar_encuesta',
        'description': 'Actualiza título, código o si se requiere datos del participante.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'survey_id': {'type': 'string'},
                'title': {'type': 'string'},
                'access_code': {'type': 'string'},
                'require_participant_info': {'type': 'boolean'},
            },
            'required': ['survey_id'],
        },
    },
    {
        'name': 'eliminar_encuesta',
        'description': 'Elimina una encuesta y todos sus datos asociados.',
        'inputSchema': {
            'type': 'object',
            'properties': {'survey_id': {'type': 'string'}},
            'required': ['survey_id'],
        },
    },
    {
        'name': 'listar_preguntas',
        'description': 'Lista las preguntas de una encuesta en orden.',
        'inputSchema': {
            'type': 'object',
            'properties': {'survey_id': {'type': 'string'}},
            'required': ['survey_id'],
        },
    },
    {
        'name': 'agregar_pregunta',
        'description': 'Añade una pregunta al final de la encuesta.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'survey_id': {'type': 'string'},
                'text': {'type': 'string'},
                'type': {
                    'type': 'string',
                    'enum': sorted(SUPPORTED_QUESTION_TYPES),
                    'description': 'single_choice o multiple_choice',
                },
                'chart_type': {
                    'type': 'string',
                    'enum': sorted(SUPPORTED_CHART_TYPES),
                },
                'options': {
                    'type': 'array',
                    'items': {'type': 'string'},
                    'minItems': 2,
                },
            },
            'required': ['survey_id', 'text', 'options'],
        },
    },
    {
        'name': 'actualizar_pregunta',
        'description': 'Actualiza texto, tipo, gráfico u opciones de una pregunta.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'survey_id': {'type': 'string'},
                'question_id': {'type': 'string'},
                'text': {'type': 'string'},
                'type': {'type': 'string', 'enum': sorted(SUPPORTED_QUESTION_TYPES)},
                'chart_type': {'type': 'string', 'enum': sorted(SUPPORTED_CHART_TYPES)},
                'options': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 2},
            },
            'required': ['survey_id', 'question_id'],
        },
    },
    {
        'name': 'eliminar_pregunta',
        'description': 'Elimina una pregunta de la encuesta.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'survey_id': {'type': 'string'},
                'question_id': {'type': 'string'},
            },
            'required': ['survey_id', 'question_id'],
        },
    },
    {
        'name': 'activar_presentacion',
        'description': 'Pone la encuesta en estado active y muestra la primera pregunta.',
        'inputSchema': {
            'type': 'object',
            'properties': {'survey_id': {'type': 'string'}},
            'required': ['survey_id'],
        },
    },
    {
        'name': 'avanzar_pregunta',
        'description': 'Avanza a la siguiente pregunta en la presentación.',
        'inputSchema': {
            'type': 'object',
            'properties': {'survey_id': {'type': 'string'}},
            'required': ['survey_id'],
        },
    },
    {
        'name': 'retroceder_pregunta',
        'description': 'Retrocede a la pregunta anterior en la presentación.',
        'inputSchema': {
            'type': 'object',
            'properties': {'survey_id': {'type': 'string'}},
            'required': ['survey_id'],
        },
    },
    {
        'name': 'saltar_pregunta',
        'description': 'Salta a un índice de pregunta concreto (base 0).',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'survey_id': {'type': 'string'},
                'index': {'type': 'integer', 'minimum': 0},
            },
            'required': ['survey_id', 'index'],
        },
    },
    {
        'name': 'cerrar_encuesta',
        'description': 'Cierra la encuesta y deja de aceptar votos en vivo.',
        'inputSchema': {
            'type': 'object',
            'properties': {'survey_id': {'type': 'string'}},
            'required': ['survey_id'],
        },
    },
    {
        'name': 'resultados_pregunta',
        'description': 'Recuento de votos por opción en una pregunta.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'survey_id': {'type': 'string'},
                'question_id': {'type': 'string'},
            },
            'required': ['survey_id', 'question_id'],
        },
    },
    {
        'name': 'resultados_encuesta',
        'description': 'Resultados agregados de todas las preguntas de la encuesta.',
        'inputSchema': {
            'type': 'object',
            'properties': {'survey_id': {'type': 'string'}},
            'required': ['survey_id'],
        },
    },
    {
        'name': 'resultados_en_vivo',
        'description': 'Estado actual de la presentación y resultados de la pregunta activa.',
        'inputSchema': {
            'type': 'object',
            'properties': {'survey_id': {'type': 'string'}},
            'required': ['survey_id'],
        },
    },
    {
        'name': 'enlace_participacion',
        'description': 'Devuelve el código de acceso y URLs para que participantes se unan.',
        'inputSchema': {
            'type': 'object',
            'properties': {'survey_id': {'type': 'string'}},
            'required': ['survey_id'],
        },
    },
    {
        'name': 'listar_participantes',
        'description': 'Lista participantes únicos que han respondido en la encuesta.',
        'inputSchema': {
            'type': 'object',
            'properties': {'survey_id': {'type': 'string'}},
            'required': ['survey_id'],
        },
    },
    {
        'name': 'limpiar_respuestas',
        'description': 'Borra todas las respuestas y deja la encuesta en standby.',
        'inputSchema': {
            'type': 'object',
            'properties': {'survey_id': {'type': 'string'}},
            'required': ['survey_id'],
        },
    },
]

_TOOL_BY_NAME = {t['name']: t for t in TOOL_DEFINITIONS}


def _gen_code() -> str:
    return ''.join(random.choices(string.digits, k=4))


def _text_result(data: Any, is_error: bool = False) -> dict:
    return {
        'content': [
            {
                'type': 'text',
                'text': json.dumps(data, ensure_ascii=False, indent=2, default=str),
            }
        ],
        'isError': is_error,
    }


def _err(message: str) -> dict:
    return _text_result({'error': message}, is_error=True)


def execute_tool(name: str, arguments: dict | None, *, external_base_url: str | None = None) -> dict:
    arguments = arguments or {}
    if name not in _TOOL_BY_NAME:
        raise KeyError(name)

    if name == 'listar_encuestas':
        return _text_result({'surveys': Survey.get_all()})

    if name == 'obtener_encuesta':
        survey = None
        if arguments.get('survey_id'):
            survey = Survey.get_by_id(arguments['survey_id'])
        elif arguments.get('access_code'):
            survey = Survey.get_by_access_code(str(arguments['access_code']))
        else:
            return _err('Indica survey_id o access_code')
        if not survey:
            return _err('Encuesta no encontrada')
        survey['questions'] = Question.get_for_survey(survey['id'])
        return _text_result({'survey': survey})

    if name == 'crear_encuesta':
        title = (arguments.get('title') or '').strip()
        if not title:
            return _err('title es obligatorio')
        code = (arguments.get('access_code') or '').strip() or _gen_code()
        survey = Survey.create(
            title,
            code,
            bool(arguments.get('require_participant_info', False)),
        )
        return _text_result({'survey': survey})

    if name == 'actualizar_encuesta':
        survey_id = arguments.get('survey_id')
        if not Survey.get_by_id(survey_id):
            return _err('Encuesta no encontrada')
        patch = {}
        if 'title' in arguments:
            patch['title'] = arguments['title']
        if 'access_code' in arguments:
            patch['access_code'] = arguments['access_code']
        if 'require_participant_info' in arguments:
            patch['require_participant_info'] = bool(arguments['require_participant_info'])
        if patch:
            Survey.update(survey_id, patch)
        return _text_result({'survey': Survey.get_by_id(survey_id)})

    if name == 'eliminar_encuesta':
        survey_id = arguments.get('survey_id')
        if not Survey.get_by_id(survey_id):
            return _err('Encuesta no encontrada')
        Survey.delete(survey_id)
        return _text_result({'deleted': True, 'survey_id': survey_id})

    if name == 'listar_preguntas':
        survey_id = arguments.get('survey_id')
        if not Survey.get_by_id(survey_id):
            return _err('Encuesta no encontrada')
        return _text_result({'questions': Question.get_for_survey(survey_id)})

    if name == 'agregar_pregunta':
        survey_id = arguments.get('survey_id')
        if not Survey.get_by_id(survey_id):
            return _err('Encuesta no encontrada')
        text = (arguments.get('text') or '').strip()
        options = [str(o).strip() for o in (arguments.get('options') or []) if str(o).strip()]
        if not text or len(options) < 2:
            return _err('text y al menos 2 options son obligatorios')
        q_type = arguments.get('type') or 'single_choice'
        chart = arguments.get('chart_type') or 'pie'
        if q_type not in SUPPORTED_QUESTION_TYPES:
            return _err(f'tipo no soportado: {q_type}')
        if chart not in SUPPORTED_CHART_TYPES:
            return _err(f'chart_type no soportado: {chart}')
        order = len(Question.get_for_survey(survey_id))
        q = Question.add(survey_id, text, q_type, chart, options, order)
        return _text_result({'question': q})

    if name == 'actualizar_pregunta':
        survey_id = arguments.get('survey_id')
        question_id = arguments.get('question_id')
        if not Question.get_by_id(survey_id, question_id):
            return _err('Pregunta no encontrada')
        patch = {}
        for field in ('text', 'type', 'chart_type', 'options'):
            if field in arguments:
                patch[field] = arguments[field]
        if 'options' in patch:
            patch['options'] = [str(o).strip() for o in patch['options'] if str(o).strip()]
        Question.update(survey_id, question_id, patch)
        return _text_result({'question': Question.get_by_id(survey_id, question_id)})

    if name == 'eliminar_pregunta':
        survey_id = arguments.get('survey_id')
        question_id = arguments.get('question_id')
        if not Question.get_by_id(survey_id, question_id):
            return _err('Pregunta no encontrada')
        Question.delete(survey_id, question_id)
        return _text_result({'deleted': True, 'question_id': question_id})

    if name == 'activar_presentacion':
        survey_id = arguments.get('survey_id')
        if not Survey.get_by_id(survey_id):
            return _err('Encuesta no encontrada')
        Survey.update(survey_id, {'status': 'active', 'active_question_index': 0})
        return _text_result({'survey': Survey.get_by_id(survey_id)})

    if name == 'avanzar_pregunta':
        survey_id = arguments.get('survey_id')
        survey = Survey.get_by_id(survey_id)
        if not survey:
            return _err('Encuesta no encontrada')
        questions = Question.get_for_survey(survey_id)
        current = survey.get('active_question_index', -1)
        new_index = min(current + 1, len(questions) - 1) if questions else -1
        Survey.update(survey_id, {'active_question_index': new_index})
        return _text_result({'active_question_index': new_index})

    if name == 'retroceder_pregunta':
        survey_id = arguments.get('survey_id')
        survey = Survey.get_by_id(survey_id)
        if not survey:
            return _err('Encuesta no encontrada')
        current = survey.get('active_question_index', 0)
        new_index = max(current - 1, 0)
        Survey.update(survey_id, {'active_question_index': new_index})
        return _text_result({'active_question_index': new_index})

    if name == 'saltar_pregunta':
        survey_id = arguments.get('survey_id')
        index = int(arguments.get('index', -1))
        questions = Question.get_for_survey(survey_id)
        if not Survey.get_by_id(survey_id):
            return _err('Encuesta no encontrada')
        if not (0 <= index < len(questions)):
            return _err('índice fuera de rango')
        Survey.update(survey_id, {'active_question_index': index})
        return _text_result({'active_question_index': index})

    if name == 'cerrar_encuesta':
        survey_id = arguments.get('survey_id')
        if not Survey.get_by_id(survey_id):
            return _err('Encuesta no encontrada')
        Survey.update(survey_id, {'status': 'closed', 'active_question_index': -1})
        return _text_result({'survey': Survey.get_by_id(survey_id)})

    if name == 'resultados_pregunta':
        survey_id = arguments.get('survey_id')
        question_id = arguments.get('question_id')
        if not Question.get_by_id(survey_id, question_id):
            return _err('Pregunta no encontrada')
        results = Response.get_results(survey_id, question_id)
        return _text_result({
            'results': results,
            'total_votes': sum(results.values()),
        })

    if name == 'resultados_encuesta':
        survey_id = arguments.get('survey_id')
        if not Survey.get_by_id(survey_id):
            return _err('Encuesta no encontrada')
        questions = Question.get_for_survey(survey_id)
        payload = []
        for q in questions:
            res = Response.get_results(survey_id, q['id'])
            payload.append({
                'question': q,
                'results': res,
                'total_votes': sum(res.values()),
            })
        return _text_result({'survey_id': survey_id, 'questions': payload})

    if name == 'resultados_en_vivo':
        survey_id = arguments.get('survey_id')
        survey = Survey.get_by_id(survey_id)
        if not survey:
            return _err('Encuesta no encontrada')
        questions = Question.get_for_survey(survey_id)
        active_index = survey.get('active_question_index', -1)
        body = {
            'status': survey.get('status'),
            'active_question_index': active_index,
            'total_questions': len(questions),
            'question': None,
            'results': {},
            'total_votes': 0,
        }
        if 0 <= active_index < len(questions):
            q = questions[active_index]
            results = Response.get_results(survey_id, q['id'])
            body.update({
                'question': q,
                'results': results,
                'total_votes': sum(results.values()),
            })
        return _text_result(body)

    if name == 'enlace_participacion':
        survey_id = arguments.get('survey_id')
        survey = Survey.get_by_id(survey_id)
        if not survey:
            return _err('Encuesta no encontrada')
        join_path = url_for('main.index', _external=True)
        lobby_path = url_for('main.participant_lobby', survey_id=survey_id, _external=True)
        if external_base_url:
            join_path = f'{external_base_url.rstrip("/")}/'
            lobby_path = f'{external_base_url.rstrip("/")}/live/{survey_id}'
        return _text_result({
            'access_code': survey['access_code'],
            'join_url': join_path,
            'direct_lobby_url': lobby_path,
            'instructions': (
                'Los participantes pueden ir a la página principal, ingresar el código '
                f'{survey["access_code"]}, o abrir direct_lobby_url si ya tienen sesión.'
            ),
        })

    if name == 'listar_participantes':
        survey_id = arguments.get('survey_id')
        if not Survey.get_by_id(survey_id):
            return _err('Encuesta no encontrada')
        return _text_result({'participants': Response.get_participants(survey_id)})

    if name == 'limpiar_respuestas':
        survey_id = arguments.get('survey_id')
        if not Survey.get_by_id(survey_id):
            return _err('Encuesta no encontrada')
        Response.clear_for_survey(survey_id)
        Survey.update(survey_id, {'active_question_index': -1, 'status': 'standby'})
        return _text_result({'cleared': True, 'survey_id': survey_id})

    return _err('Herramienta no implementada')
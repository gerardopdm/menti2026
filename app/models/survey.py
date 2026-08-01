import uuid
from datetime import datetime, timezone

from app import db


SURVEY_EXPORT_FORMAT = 'menti2026-survey'
SURVEY_EXPORT_VERSION = 1
SUPPORTED_QUESTION_TYPES = frozenset({'single_choice', 'multiple_choice'})
SUPPORTED_CHART_TYPES = frozenset({'pie', 'bar_vertical', 'bar_horizontal'})


class SurveyImportError(ValueError):
    """Payload JSON de encuesta inválido o incompatible."""


class SurveyRecord(db.Model):
    __tablename__ = 'surveys'

    id = db.Column(db.String(36), primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    access_code = db.Column(db.String(10), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default='standby')
    active_question_index = db.Column(db.Integer, nullable=False, default=-1)
    require_participant_info = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    questions = db.relationship('QuestionRecord', backref='survey', cascade='all, delete-orphan')
    responses = db.relationship('ResponseRecord', backref='survey', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'access_code': self.access_code,
            'status': self.status,
            'active_question_index': self.active_question_index,
            'require_participant_info': self.require_participant_info,
            'created_at': self.created_at,
        }


class QuestionRecord(db.Model):
    __tablename__ = 'questions'

    id = db.Column(db.String(36), primary_key=True)
    survey_id = db.Column(db.String(36), db.ForeignKey('surveys.id', ondelete='CASCADE'), nullable=False, index=True)
    text = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(30), nullable=False, default='single_choice')
    chart_type = db.Column(db.String(30), nullable=False, default='pie')
    options = db.Column(db.JSON, nullable=False, default=list)
    order = db.Column(db.Integer, nullable=False, default=0)

    responses = db.relationship('ResponseRecord', backref='question', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'survey_id': self.survey_id,
            'text': self.text,
            'type': self.type,
            'chart_type': self.chart_type,
            'options': self.options or [],
            'order': self.order,
        }


class ResponseRecord(db.Model):
    __tablename__ = 'responses'
    __table_args__ = (
        db.UniqueConstraint('survey_id', 'question_id', 'participant_id', name='uq_vote_per_participant'),
    )

    id = db.Column(db.String(36), primary_key=True)
    survey_id = db.Column(db.String(36), db.ForeignKey('surveys.id', ondelete='CASCADE'), nullable=False, index=True)
    question_id = db.Column(db.String(36), db.ForeignKey('questions.id', ondelete='CASCADE'), nullable=False, index=True)
    participant_id = db.Column(db.String(36), nullable=False, index=True)
    selected_options = db.Column(db.JSON, nullable=False, default=list)
    participant_name = db.Column(db.String(255))
    participant_company = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'survey_id': self.survey_id,
            'question_id': self.question_id,
            'participant_id': self.participant_id,
            'selected_options': self.selected_options or [],
            'participant_name': self.participant_name,
            'participant_company': self.participant_company,
            'created_at': self.created_at,
        }


class Survey:
    @staticmethod
    def create(title, access_code, require_participant_info=False):
        survey_id = str(uuid.uuid4())
        record = SurveyRecord(
            id=survey_id,
            title=title,
            access_code=access_code,
            status='standby',
            active_question_index=-1,
            require_participant_info=require_participant_info,
            created_at=datetime.utcnow(),
        )
        db.session.add(record)
        db.session.commit()
        return record.to_dict()

    @staticmethod
    def get_all():
        records = SurveyRecord.query.order_by(SurveyRecord.created_at.desc()).all()
        return [record.to_dict() for record in records]

    @staticmethod
    def get_by_id(survey_id):
        record = db.session.get(SurveyRecord, survey_id)
        return record.to_dict() if record else None

    @staticmethod
    def get_by_access_code(code):
        record = (
            SurveyRecord.query
            .filter(db.func.upper(SurveyRecord.access_code) == code.upper())
            .order_by(SurveyRecord.created_at.desc())
            .first()
        )
        return record.to_dict() if record else None

    @staticmethod
    def update(survey_id, data):
        record = db.session.get(SurveyRecord, survey_id)
        if not record:
            return
        for key, value in data.items():
            if hasattr(record, key):
                setattr(record, key, value)
        db.session.commit()

    @staticmethod
    def delete(survey_id):
        record = db.session.get(SurveyRecord, survey_id)
        if record:
            db.session.delete(record)
            db.session.commit()

    @staticmethod
    def export_template(survey_id):
        """Serializa la encuesta como plantilla JSON (sin IDs, estado ni votos)."""
        survey = Survey.get_by_id(survey_id)
        if not survey:
            return None

        questions = Question.get_for_survey(survey_id)
        return {
            'format': SURVEY_EXPORT_FORMAT,
            'version': SURVEY_EXPORT_VERSION,
            'exported_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'survey': {
                'title': survey['title'],
                'require_participant_info': bool(survey.get('require_participant_info', False)),
                'access_code': None,
            },
            'questions': [
                {
                    'text': q['text'],
                    'type': q['type'],
                    'chart_type': q.get('chart_type') or 'pie',
                    'options': list(q.get('options') or []),
                }
                for q in questions
            ],
        }

    @staticmethod
    def validate_import_payload(data):
        """Valida el JSON de plantilla. Devuelve (survey_meta, questions) o lanza SurveyImportError."""
        if not isinstance(data, dict):
            raise SurveyImportError('El JSON debe ser un objeto.')

        if data.get('format') != SURVEY_EXPORT_FORMAT:
            raise SurveyImportError(
                f'Formato no reconocido. Se espera "{SURVEY_EXPORT_FORMAT}".'
            )

        version = data.get('version')
        if version != SURVEY_EXPORT_VERSION:
            raise SurveyImportError(
                f'Versión no soportada ({version!r}). Se espera {SURVEY_EXPORT_VERSION}.'
            )

        survey_meta = data.get('survey')
        if not isinstance(survey_meta, dict):
            raise SurveyImportError('Falta el objeto "survey".')

        title = (survey_meta.get('title') or '').strip()
        if not title:
            raise SurveyImportError('El título de la encuesta es obligatorio.')

        require_info = bool(survey_meta.get('require_participant_info', False))
        raw_code = survey_meta.get('access_code')
        access_code = None
        if raw_code is not None and str(raw_code).strip():
            access_code = str(raw_code).strip()

        questions_raw = data.get('questions')
        if questions_raw is None:
            questions_raw = []
        if not isinstance(questions_raw, list):
            raise SurveyImportError('El campo "questions" debe ser una lista.')

        parsed_questions = []
        for index, item in enumerate(questions_raw, start=1):
            if not isinstance(item, dict):
                raise SurveyImportError(f'La pregunta #{index} no es un objeto válido.')

            text = (item.get('text') or '').strip()
            if not text:
                raise SurveyImportError(f'La pregunta #{index} no tiene texto.')

            q_type = item.get('type') or 'single_choice'
            if q_type not in SUPPORTED_QUESTION_TYPES:
                raise SurveyImportError(
                    f'La pregunta #{index} tiene un tipo no soportado: "{q_type}".'
                )

            chart_type = item.get('chart_type') or 'pie'
            if chart_type not in SUPPORTED_CHART_TYPES:
                raise SurveyImportError(
                    f'La pregunta #{index} tiene un chart_type no soportado: "{chart_type}".'
                )

            options_raw = item.get('options') or []
            if not isinstance(options_raw, list):
                raise SurveyImportError(
                    f'Las opciones de la pregunta #{index} deben ser una lista.'
                )

            options = []
            seen = set()
            for opt in options_raw:
                label = str(opt).strip()
                if not label or label in seen:
                    continue
                seen.add(label)
                options.append(label)

            if len(options) < 2:
                raise SurveyImportError(
                    f'La pregunta #{index} necesita al menos 2 opciones distintas.'
                )

            parsed_questions.append({
                'text': text,
                'type': q_type,
                'chart_type': chart_type,
                'options': options,
            })

        return {
            'title': title,
            'require_participant_info': require_info,
            'access_code': access_code,
        }, parsed_questions

    @staticmethod
    def import_template(data, access_code=None):
        """Crea una encuesta nueva desde una plantilla JSON validada."""
        survey_meta, questions = Survey.validate_import_payload(data)
        code = access_code or survey_meta.get('access_code')
        if not code:
            raise SurveyImportError('Se requiere un código de acceso para importar.')

        survey = Survey.create(
            survey_meta['title'],
            code,
            survey_meta['require_participant_info'],
        )
        for order, question in enumerate(questions):
            Question.add(
                survey['id'],
                question['text'],
                question['type'],
                question['chart_type'],
                question['options'],
                order,
            )
        return survey

    @staticmethod
    def apply_import(survey_id, data, mode='append'):
        """
        Aplica una plantilla JSON a una encuesta existente.
        mode='append'  → añade las preguntas al final
        mode='replace' → sobrescribe título/ajustes y reemplaza todas las preguntas
        """
        survey = Survey.get_by_id(survey_id)
        if not survey:
            raise SurveyImportError('Encuesta no encontrada.')

        if mode not in ('append', 'replace'):
            raise SurveyImportError('Modo de importación no válido.')

        survey_meta, questions = Survey.validate_import_payload(data)

        if mode == 'append' and not questions:
            raise SurveyImportError('El JSON no incluye preguntas para añadir.')

        if mode == 'replace':
            Response.clear_for_survey(survey_id)
            Question.delete_all_for_survey(survey_id)
            Survey.update(survey_id, {
                'title': survey_meta['title'],
                'require_participant_info': survey_meta['require_participant_info'],
                'status': 'standby',
                'active_question_index': -1,
            })
            start_order = 0
        else:
            start_order = len(Question.get_for_survey(survey_id))

        for offset, question in enumerate(questions):
            Question.add(
                survey_id,
                question['text'],
                question['type'],
                question['chart_type'],
                question['options'],
                start_order + offset,
            )

        return Survey.get_by_id(survey_id), len(questions)


class Question:
    @staticmethod
    def add(survey_id, text, q_type='single_choice', chart_type='pie', options=None, order=0):
        question_id = str(uuid.uuid4())
        record = QuestionRecord(
            id=question_id,
            survey_id=survey_id,
            text=text,
            type=q_type,
            chart_type=chart_type,
            options=options or [],
            order=order,
        )
        db.session.add(record)
        db.session.commit()
        return record.to_dict()

    @staticmethod
    def get_for_survey(survey_id):
        records = (
            QuestionRecord.query
            .filter_by(survey_id=survey_id)
            .order_by(QuestionRecord.order)
            .all()
        )
        return [record.to_dict() for record in records]

    @staticmethod
    def get_by_id(survey_id, question_id):
        record = QuestionRecord.query.filter_by(id=question_id, survey_id=survey_id).first()
        return record.to_dict() if record else None

    @staticmethod
    def update(survey_id, question_id, data):
        record = QuestionRecord.query.filter_by(id=question_id, survey_id=survey_id).first()
        if not record:
            return
        for key, value in data.items():
            if hasattr(record, key):
                setattr(record, key, value)
        db.session.commit()

    @staticmethod
    def delete(survey_id, question_id):
        record = QuestionRecord.query.filter_by(id=question_id, survey_id=survey_id).first()
        if record:
            db.session.delete(record)
            db.session.commit()

    @staticmethod
    def delete_all_for_survey(survey_id):
        records = QuestionRecord.query.filter_by(survey_id=survey_id).all()
        for record in records:
            db.session.delete(record)
        db.session.commit()

    @staticmethod
    def reorder(survey_id, ordered_ids):
        for index, qid in enumerate(ordered_ids):
            record = QuestionRecord.query.filter_by(id=qid, survey_id=survey_id).first()
            if record:
                record.order = index
        db.session.commit()


class Response:
    @staticmethod
    def add(survey_id, question_id, participant_id, selected_options, name=None, company=None):
        response_id = str(uuid.uuid4())
        record = ResponseRecord(
            id=response_id,
            survey_id=survey_id,
            question_id=question_id,
            participant_id=participant_id,
            selected_options=selected_options,
            participant_name=name,
            participant_company=company,
            created_at=datetime.utcnow(),
        )
        db.session.add(record)
        db.session.commit()
        return record.to_dict()

    @staticmethod
    def get_for_question(survey_id, question_id):
        records = ResponseRecord.query.filter_by(survey_id=survey_id, question_id=question_id).all()
        return [record.to_dict() for record in records]

    @staticmethod
    def has_voted(survey_id, question_id, participant_id):
        return (
            ResponseRecord.query
            .filter_by(survey_id=survey_id, question_id=question_id, participant_id=participant_id)
            .first()
            is not None
        )

    @staticmethod
    def get_results(survey_id, question_id):
        responses = Response.get_for_question(survey_id, question_id)
        tally = {}
        for response in responses:
            for option in response.get('selected_options', []):
                tally[option] = tally.get(option, 0) + 1
        return tally

    @staticmethod
    def clear_for_survey(survey_id):
        ResponseRecord.query.filter_by(survey_id=survey_id).delete()
        db.session.commit()

    @staticmethod
    def count_for_survey(survey_id):
        return ResponseRecord.query.filter_by(survey_id=survey_id).count()

    @staticmethod
    def get_participants(survey_id):
        records = ResponseRecord.query.filter_by(survey_id=survey_id).all()
        participants = {}
        for record in records:
            pid = record.participant_id
            if pid not in participants:
                participants[pid] = {
                    'id': pid,
                    'name': record.participant_name or 'Anónimo',
                    'company': record.participant_company or 'N/A',
                }
        return list(participants.values())

    @staticmethod
    def get_for_participant(survey_id, participant_id):
        records = ResponseRecord.query.filter_by(survey_id=survey_id, participant_id=participant_id).all()
        return [record.to_dict() for record in records]

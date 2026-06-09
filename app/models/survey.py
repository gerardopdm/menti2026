import uuid
from datetime import datetime

from app import db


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

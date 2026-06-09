import uuid
from datetime import datetime

# In-memory storage for local testing when Firestore is not connected
_mock_surveys = {}

class Survey:
    @staticmethod
    def create(title, access_code, require_participant_info=False):
        from app import db
        survey_id = str(uuid.uuid4())
        data = {
            'id': survey_id,
            'title': title,
            'access_code': access_code,
            'status': 'standby',  # standby, active, closed
            'active_question_index': -1,
            'require_participant_info': require_participant_info,
            'created_at': datetime.utcnow()
        }
        if db:
            db.collection('surveys').document(survey_id).set(data)
        else:
            _mock_surveys[survey_id] = data
        return data

    @staticmethod
    def get_all():
        from app import db
        if not db:
            return sorted(_mock_surveys.values(), key=lambda x: x.get('created_at', datetime.min), reverse=True)
        
        # Obtenemos todos los documentos
        docs = db.collection('surveys').stream()
        surveys = [doc.to_dict() for doc in docs]
        
        # Ordenamos localmente por fecha de creación descendente (más recientes primero)
        surveys.sort(key=lambda x: x.get('created_at', datetime.min), reverse=True)
        return surveys
        

    @staticmethod
    def get_by_id(survey_id):
        from app import db
        if not db:
            return _mock_surveys.get(survey_id)
        doc = db.collection('surveys').document(survey_id).get()
        return doc.to_dict() if doc.exists else None

    @staticmethod
    def get_by_access_code(code):
        from app import db
        if not db:
            # Sort mock surveys by created_at to get the latest
            sorted_mock = sorted(_mock_surveys.values(), key=lambda x: x.get('created_at', datetime.min), reverse=True)
            for s in sorted_mock:
                if s['access_code'].upper() == code.upper():
                    return s
            return None
        
        # Obtenemos todos los que coincidan (no suelen ser muchos con el mismo código)
        docs = db.collection('surveys').where('access_code', '==', code.upper()).stream()
        matches = [doc.to_dict() for doc in docs]
        
        if not matches:
            return None
            
        # Ordenamos manualmente por fecha descendente y tomamos el primero
        matches.sort(key=lambda x: x.get('created_at', datetime.min), reverse=True)
        return matches[0]

    @staticmethod
    def update(survey_id, data):
        from app import db
        if db:
            db.collection('surveys').document(survey_id).update(data)
        elif survey_id in _mock_surveys:
            _mock_surveys[survey_id].update(data)

    @staticmethod
    def delete(survey_id):
        from app import db
        if db:
            db.collection('surveys').document(survey_id).delete()
        elif survey_id in _mock_surveys:
            del _mock_surveys[survey_id]

# In-memory storage for questions
_mock_questions = {}

class Question:
    @staticmethod
    def add(survey_id, text, q_type='single_choice', chart_type='pie', options=None, order=0):
        from app import db
        question_id = str(uuid.uuid4())
        data = {
            'id': question_id,
            'survey_id': survey_id,
            'text': text,
            'type': q_type,
            'chart_type': chart_type,
            'options': options or [],
            'order': order
        }
        if db:
            db.collection('surveys').document(survey_id).collection('questions').document(question_id).set(data)
        else:
            if survey_id not in _mock_questions:
                _mock_questions[survey_id] = {}
            _mock_questions[survey_id][question_id] = data
        return data

    @staticmethod
    def get_for_survey(survey_id):
        from app import db
        if not db:
            if survey_id not in _mock_questions:
                return []
            return sorted(_mock_questions[survey_id].values(), key=lambda x: x['order'])
        
        # Obtenemos todas las preguntas de la subcolección
        docs = db.collection('surveys').document(survey_id).collection('questions').stream()
        questions = [doc.to_dict() for doc in docs]
        
        # Ordenamos localmente por el campo 'order'
        questions.sort(key=lambda x: x.get('order', 0))
        return questions

    @staticmethod
    def get_by_id(survey_id, question_id):
        from app import db
        if not db:
            if survey_id in _mock_questions and question_id in _mock_questions[survey_id]:
                return _mock_questions[survey_id][question_id]
            return None
        doc = db.collection('surveys').document(survey_id).collection('questions').document(question_id).get()
        return doc.to_dict() if doc.exists else None

    @staticmethod
    def update(survey_id, question_id, data):
        from app import db
        if db:
            db.collection('surveys').document(survey_id).collection('questions').document(question_id).update(data)
        else:
            if survey_id in _mock_questions and question_id in _mock_questions[survey_id]:
                _mock_questions[survey_id][question_id].update(data)

    @staticmethod
    def delete(survey_id, question_id):
        from app import db
        if db:
            db.collection('surveys').document(survey_id).collection('questions').document(question_id).delete()
        else:
            if survey_id in _mock_questions and question_id in _mock_questions[survey_id]:
                del _mock_questions[survey_id][question_id]

    @staticmethod
    def reorder(survey_id, ordered_ids):
        """Update the order field for each question based on the list of IDs."""
        from app import db
        for index, qid in enumerate(ordered_ids):
            if db:
                db.collection('surveys').document(survey_id).collection('questions').document(qid).update({'order': index})
            else:
                if survey_id in _mock_questions and qid in _mock_questions[survey_id]:
                    _mock_questions[survey_id][qid]['order'] = index


# In-memory storage for responses
_mock_responses = {}

class Response:
    @staticmethod
    def add(survey_id, question_id, participant_id, selected_options, name=None, company=None):
        from app import db
        response_id = str(uuid.uuid4())
        data = {
            'id': response_id,
            'survey_id': survey_id,
            'question_id': question_id,
            'participant_id': participant_id,
            'selected_options': selected_options,
            'participant_name': name,
            'participant_company': company,
            'created_at': datetime.utcnow()
        }
        if db:
            db.collection('surveys').document(survey_id).collection('responses').document(response_id).set(data)
        else:
            key = f"{survey_id}_{question_id}"
            if key not in _mock_responses:
                _mock_responses[key] = {}
            _mock_responses[key][response_id] = data
        return data

    @staticmethod
    def get_for_question(survey_id, question_id):
        from app import db
        if not db:
            key = f"{survey_id}_{question_id}"
            if key not in _mock_responses:
                return []
            return list(_mock_responses[key].values())
        docs = (db.collection('surveys').document(survey_id)
                .collection('responses')
                .where('question_id', '==', question_id).stream())
        return [doc.to_dict() for doc in docs]

    @staticmethod
    def has_voted(survey_id, question_id, participant_id):
        from app import db
        if not db:
            key = f"{survey_id}_{question_id}"
            if key not in _mock_responses:
                return False
            return any(r['participant_id'] == participant_id for r in _mock_responses[key].values())
        docs = (db.collection('surveys').document(survey_id)
                .collection('responses')
                .where('question_id', '==', question_id)
                .where('participant_id', '==', participant_id)
                .limit(1).stream())
        for _ in docs:
            return True
        return False

    @staticmethod
    def get_results(survey_id, question_id):
        """Returns a dict of {option: vote_count}."""
        responses = Response.get_for_question(survey_id, question_id)
        tally = {}
        for r in responses:
            for opt in r.get('selected_options', []):
                tally[opt] = tally.get(opt, 0) + 1
        return tally

    @staticmethod
    def clear_for_survey(survey_id):
        from app import db
        if db:
            docs = db.collection('surveys').document(survey_id).collection('responses').stream()
            batch = db.batch()
            count = 0
            for doc in docs:
                batch.delete(doc.reference)
                count += 1
                if count >= 400: # Firestore batch limit is 500
                    batch.commit()
                    batch = db.batch()
                    count = 0
            batch.commit()
        else:
            # Clear mock responses
            keys_to_delete = [k for k in _mock_responses.keys() if k.startswith(f"{survey_id}_")]
            for k in keys_to_delete:
                del _mock_responses[k]

    @staticmethod
    def count_for_survey(survey_id):
        from app import db
        if db:
            # Note: For large collections, aggregation queries are better but this is fine for MVP
            docs = db.collection('surveys').document(survey_id).collection('responses').stream()
            return sum(1 for _ in docs)
        else:
            return sum(len(v) for k, v in _mock_responses.items() if k.startswith(f"{survey_id}_"))

    @staticmethod
    def get_participants(survey_id):
        """Returns a list of unique participants who have responded to the survey."""
        from app import db
        if not db:
            participants = {}
            for key, responses in _mock_responses.items():
                if key.startswith(f"{survey_id}_"):
                    for r in responses.values():
                        pid = r['participant_id']
                        if pid not in participants:
                            participants[pid] = {
                                'id': pid,
                                'name': r.get('participant_name') or "Anónimo",
                                'company': r.get('participant_company') or "N/A"
                            }
            return list(participants.values())
        
        docs = db.collection('surveys').document(survey_id).collection('responses').stream()
        participants = {}
        for doc in docs:
            r = doc.to_dict()
            pid = r['participant_id']
            if pid not in participants:
                participants[pid] = {
                    'id': pid,
                    'name': r.get('participant_name') or "Anónimo",
                    'company': r.get('participant_company') or "N/A"
                }
        return list(participants.values())

    @staticmethod
    def get_for_participant(survey_id, participant_id):
        """Returns all responses from a specific participant in a survey."""
        from app import db
        if not db:
            resp_list = []
            for key, responses in _mock_responses.items():
                if key.startswith(f"{survey_id}_"):
                    for r in responses.values():
                        if r['participant_id'] == participant_id:
                            resp_list.append(r)
            return resp_list
            
        docs = (db.collection('surveys').document(survey_id)
                .collection('responses')
                .where('participant_id', '==', participant_id).stream())
        return [doc.to_dict() for doc in docs]

from flask import render_template, request, redirect, url_for, flash, session, jsonify
from app.main import bp
from app.models.survey import Survey, Question, Response
import uuid


@bp.route('/')
def index():
    """Página de inicio para participantes (Join)."""
    return render_template('main/index.html')


@bp.route('/join', methods=['POST'])
def join_survey():
    """Buscar encuesta por código y redirigir al lobby del participante."""
    code = request.form.get('code', '').strip().upper()
    if not code:
        flash('Por favor, ingresa un código de acceso.')
        return redirect(url_for('main.index'))

    survey = Survey.get_by_access_code(code)
    if not survey:
        flash('No se encontró ninguna encuesta con ese código.')
        return redirect(url_for('main.index'))

    # Generate a participant ID if not already in session
    if 'participant_id' not in session:
        session['participant_id'] = str(uuid.uuid4())

    return redirect(url_for('main.participant_lobby', survey_id=survey['id']))


@bp.route('/live/<survey_id>')
def participant_lobby(survey_id):
    """Participant lobby – shows active question or waiting screen."""
    survey = Survey.get_by_id(survey_id)
    if not survey:
        flash('Encuesta no encontrada.')
        return redirect(url_for('main.index'))

    participant_id = session['participant_id']
    questions = Question.get_for_survey(survey_id)
    active_index = survey.get('active_question_index', -1)

    # Check if participant info is required but missing
    if survey.get('require_participant_info') and (not session.get('participant_name') or not session.get('participant_company')):
        return redirect(url_for('main.participant_info', survey_id=survey_id))

    # Determine state
    if survey.get('status') == 'closed':
        return render_template('main/closed.html', survey=survey)

    if active_index < 0 or active_index >= len(questions):
        # No active question → waiting screen
        return render_template('main/waiting.html', survey=survey)

    # There's an active question
    active_question = questions[active_index]
    already_voted = Response.has_voted(survey_id, active_question['id'], participant_id)

    if already_voted:
        # Show results / waiting for next
        results = Response.get_results(survey_id, active_question['id'])
        return render_template('main/voted.html',
                               survey=survey,
                               question=active_question,
                               results=results)

    return render_template('main/vote.html',
                           survey=survey,
                           question=active_question)


@bp.route('/live/<survey_id>/vote', methods=['POST'])
def submit_vote(survey_id):
    """Submit a vote for the active question."""
    survey = Survey.get_by_id(survey_id)
    if not survey:
        return redirect(url_for('main.index'))

    if 'participant_id' not in session:
        session['participant_id'] = str(uuid.uuid4())

    participant_id = session['participant_id']
    questions = Question.get_for_survey(survey_id)
    active_index = survey.get('active_question_index', -1)

    if active_index < 0 or active_index >= len(questions):
        flash('No hay pregunta activa.')
        return redirect(url_for('main.participant_lobby', survey_id=survey_id))

    active_question = questions[active_index]

    # Re-verify info if required
    if survey.get('require_participant_info') and (not session.get('participant_name') or not session.get('participant_company')):
        return redirect(url_for('main.participant_info', survey_id=survey_id))

    # Check if already voted
    if Response.has_voted(survey_id, active_question['id'], participant_id):
        flash('Ya has votado en esta pregunta.')
        return redirect(url_for('main.participant_lobby', survey_id=survey_id))

    # Get selected options
    if active_question['type'] == 'multiple_choice':
        selected = request.form.getlist('options')
    else:
        selected = [request.form.get('option')]

    selected = [s for s in selected if s]  # filter empty
    if not selected:
        flash('Selecciona al menos una opción.')
        return redirect(url_for('main.participant_lobby', survey_id=survey_id))

    Response.add(
        survey_id, 
        active_question['id'], 
        participant_id, 
        selected,
        name=session.get('participant_name'),
        company=session.get('participant_company')
    )
    return redirect(url_for('main.participant_lobby', survey_id=survey_id))


@bp.route('/live/<survey_id>/info', methods=['GET', 'POST'])
def participant_info(survey_id):
    """View to collect participant name and company."""
    survey = Survey.get_by_id(survey_id)
    if not survey:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        company = request.form.get('company', '').strip()

        if not name or not company:
            flash('Por favor ingresa tu nombre y el de tu empresa.')
            return render_template('main/info.html', survey=survey)

        session['participant_name'] = name
        session['participant_company'] = company
        return redirect(url_for('main.participant_lobby', survey_id=survey_id))

    return render_template('main/info.html', survey=survey)


@bp.route('/live/<survey_id>/status')
def poll_status(survey_id):
    """AJAX endpoint for participants to poll for status changes."""
    survey = Survey.get_by_id(survey_id)
    if not survey:
        return jsonify({'error': 'not_found'}), 404

    participant_id = session.get('participant_id', '')
    questions = Question.get_for_survey(survey_id)
    active_index = survey.get('active_question_index', -1)

    has_active = 0 <= active_index < len(questions)
    active_qid = questions[active_index]['id'] if has_active else None
    voted = Response.has_voted(survey_id, active_qid, participant_id) if has_active else False
    
    results = {}
    options = []
    if has_active:
        results = Response.get_results(survey_id, active_qid)
        options = questions[active_index].get('options', [])

    return jsonify({
        'status': survey.get('status', 'standby'),
        'active_question_index': active_index,
        'active_question_id': active_qid,
        'voted': voted,
        'total_questions': len(questions),
        'results': results,
        'options': options
    })

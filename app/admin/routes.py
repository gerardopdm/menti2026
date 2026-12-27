from flask import render_template, request, redirect, url_for, flash, jsonify, session, current_app, Response as FlaskResponse
from app.admin import bp
from app.models.survey import Survey, Question, Response, SurveyImportError
from app.models.mcp_api_key import McpApiKey
import json
import random
import re
import string

@bp.before_request
def check_auth():
    # Permitir el acceso a la página de login sin estar autenticado
    if request.endpoint == 'admin.login':
        return
    
    if not session.get('is_admin'):
        return redirect(url_for('admin.login'))

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('is_admin'):
        return redirect(url_for('admin.dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        expected_username = current_app.config.get('ADMIN_USERNAME')
        expected_password = current_app.config.get('ADMIN_PASSWORD')
        
        if username == expected_username and password == expected_password:
            session['is_admin'] = True
            flash('Bienvenido al panel de administración.')
            return redirect(url_for('admin.dashboard'))
        else:
            flash('Usuario o contraseña incorrectos.')
            
    return render_template('admin/login.html')

@bp.route('/logout')
def logout():
    session.pop('is_admin', None)
    flash('Has cerrado sesión.')
    return redirect(url_for('admin.login'))

def generate_access_code():
    return ''.join(random.choices(string.digits, k=4))

def _mcp_endpoint_url():
    return url_for('mcp.mcp_post', _external=True)


@bp.route('/mcp-keys')
def mcp_keys():
    keys = McpApiKey.list_all()
    return render_template(
        'admin/mcp_keys.html',
        keys=keys,
        mcp_endpoint_url=_mcp_endpoint_url(),
    )


@bp.route('/mcp-keys/create', methods=['POST'])
def mcp_keys_create():
    name = request.form.get('name', '')
    try:
        meta, raw_key = McpApiKey.create(name)
    except ValueError as exc:
        flash(str(exc))
        return redirect(url_for('admin.mcp_keys'))

    session['mcp_key_show_once'] = {
        'raw_key': raw_key,
        'meta': meta,
    }
    return redirect(url_for('admin.mcp_key_created'))


@bp.route('/mcp-keys/created')
def mcp_key_created():
    payload = session.pop('mcp_key_show_once', None)
    if not payload:
        flash('No hay ninguna key recién creada para mostrar.')
        return redirect(url_for('admin.mcp_keys'))

    endpoint = _mcp_endpoint_url()
    cursor_example = (
        '{\n'
        '  "mcpServers": {\n'
        '    "menti2026": {\n'
        '      "url": "' + endpoint + '",\n'
        '      "headers": {\n'
        '        "Authorization": "Bearer ' + payload['raw_key'] + '"\n'
        '      }\n'
        '    }\n'
        '  }\n'
        '}'
    )
    return render_template(
        'admin/mcp_key_created.html',
        raw_key=payload['raw_key'],
        key_meta=payload['meta'],
        mcp_endpoint_url=endpoint,
        cursor_example=cursor_example,
    )


@bp.route('/mcp-keys/<key_id>/revoke', methods=['POST'])
def mcp_keys_revoke(key_id):
    if McpApiKey.revoke(key_id):
        flash('Key revocada. Ya no podrá autenticarse en el MCP.')
    else:
        flash('Key no encontrada.')
    return redirect(url_for('admin.mcp_keys'))


@bp.route('/mcp-keys/<key_id>/delete', methods=['POST'])
def mcp_keys_delete(key_id):
    if McpApiKey.delete(key_id):
        flash('Key eliminada.')
    else:
        flash('Key no encontrada.')
    return redirect(url_for('admin.mcp_keys'))


@bp.route('/')
def dashboard():
    surveys = Survey.get_all()
    return render_template('admin/dashboard.html', surveys=surveys)

@bp.route('/create', methods=['GET', 'POST'])
def create():
    if request.method == 'POST':
        title = request.form.get('title')
        require_info = 'require_info' in request.form
        custom_code = request.form.get('access_code', '').strip()
        
        code = custom_code if custom_code else generate_access_code()
        
        Survey.create(title, code, require_info)
        flash(f'Encuesta "{title}" creada con éxito. Código: {code}')
        return redirect(url_for('admin.dashboard'))
    
    return render_template('admin/create.html')


def _safe_filename(title):
    slug = re.sub(r'[^\w\s-]', '', title, flags=re.UNICODE).strip().lower()
    slug = re.sub(r'[\s_-]+', '-', slug)[:60].strip('-') or 'encuesta'
    return f'{slug}.json'


@bp.route('/export/<survey_id>')
def export_survey(survey_id):
    """Devuelve la plantilla JSON de la encuesta (vista o descarga)."""
    payload = Survey.export_template(survey_id)
    if not payload:
        flash('Encuesta no encontrada.')
        return redirect(url_for('admin.dashboard'))

    pretty = json.dumps(payload, ensure_ascii=False, indent=2)
    if request.args.get('download') == '1':
        filename = _safe_filename(payload['survey']['title'])
        return FlaskResponse(
            pretty,
            mimetype='application/json; charset=utf-8',
            headers={
                'Content-Disposition': f'attachment; filename="{filename}"',
            },
        )
    return FlaskResponse(pretty, mimetype='application/json; charset=utf-8')


@bp.route('/import', methods=['GET', 'POST'])
def import_survey():
    """Importa una encuesta desde plantilla JSON (pegar o subir archivo)."""
    if request.method == 'GET':
        return render_template('admin/import.html')

    raw = (request.form.get('json_payload') or '').strip()
    uploaded = request.files.get('json_file')
    if uploaded and uploaded.filename:
        try:
            raw = uploaded.read().decode('utf-8-sig').strip()
        except UnicodeDecodeError:
            flash('El archivo debe estar en UTF-8.')
            return redirect(url_for('admin.import_survey'))

    if not raw:
        flash('Pega el JSON o sube un archivo .json.')
        return redirect(url_for('admin.import_survey'))

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        flash(f'JSON inválido: {exc.msg} (línea {exc.lineno}).')
        return redirect(url_for('admin.import_survey'))

    custom_code = (request.form.get('access_code') or '').strip() or None
    try:
        Survey.validate_import_payload(data)
        code = custom_code
        if not code:
            code = (data.get('survey') or {}).get('access_code')
        if not code:
            code = generate_access_code()
        survey = Survey.import_template(data, access_code=code)
    except SurveyImportError as exc:
        flash(str(exc))
        return redirect(url_for('admin.import_survey'))

    flash(f'Encuesta "{survey["title"]}" importada. Código: {survey["access_code"]}')
    return redirect(url_for('admin.edit', survey_id=survey['id']))


@bp.route('/edit/<survey_id>')
def edit(survey_id):
    survey = Survey.get_by_id(survey_id)
    if not survey:
        flash('Encuesta no encontrada.')
        return redirect(url_for('admin.dashboard'))

    questions = Question.get_for_survey(survey_id)
    response_count = Response.count_for_survey(survey_id)
    export_payload = Survey.export_template(survey_id)
    export_json = json.dumps(export_payload, ensure_ascii=False, indent=2) if export_payload else ''
    return render_template(
        'admin/edit.html',
        survey=survey,
        questions=questions,
        response_count=response_count,
        export_json=export_json,
    )


@bp.route('/edit/<survey_id>/import', methods=['POST'])
def import_into_survey(survey_id):
    """Importa JSON en la encuesta actual: añadir preguntas o sobrescribir."""
    survey = Survey.get_by_id(survey_id)
    if not survey:
        flash('Encuesta no encontrada.')
        return redirect(url_for('admin.dashboard'))

    mode = (request.form.get('import_mode') or 'append').strip()
    raw = (request.form.get('json_payload') or '').strip()
    uploaded = request.files.get('json_file')
    if uploaded and uploaded.filename:
        try:
            raw = uploaded.read().decode('utf-8-sig').strip()
        except UnicodeDecodeError:
            flash('El archivo debe estar en UTF-8.')
            return redirect(url_for('admin.edit', survey_id=survey_id))

    if not raw:
        flash('Pega el JSON o sube un archivo .json.')
        return redirect(url_for('admin.edit', survey_id=survey_id))

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        flash(f'JSON inválido: {exc.msg} (línea {exc.lineno}).')
        return redirect(url_for('admin.edit', survey_id=survey_id))

    try:
        updated, count = Survey.apply_import(survey_id, data, mode=mode)
    except SurveyImportError as exc:
        flash(str(exc))
        return redirect(url_for('admin.edit', survey_id=survey_id))

    if mode == 'replace':
        flash(
            f'Encuesta sobrescrita con {count} pregunta{"s" if count != 1 else ""}. '
            'Se eliminaron las respuestas anteriores.'
        )
    else:
        flash(f'Se añadieron {count} pregunta{"s" if count != 1 else ""} a la encuesta.')

    return redirect(url_for('admin.edit', survey_id=updated['id']))


@bp.route('/edit/<survey_id>/add_question', methods=['POST'])
def add_question(survey_id):
    text = request.form.get('text')
    q_type = request.form.get('type')
    chart_type = request.form.get('chart_type')
    options_raw = request.form.get('options')
    
    options = [o.strip() for o in options_raw.split(',') if o.strip()]
    
    current_questions = Question.get_for_survey(survey_id)
    order = len(current_questions)
    
    Question.add(survey_id, text, q_type, chart_type, options, order)
    flash('Pregunta añadida correctamente.')
    return redirect(url_for('admin.edit', survey_id=survey_id))

@bp.route('/edit/<survey_id>/edit_question/<question_id>', methods=['POST'])
def edit_question(survey_id, question_id):
    text = request.form.get('text')
    q_type = request.form.get('type')
    chart_type = request.form.get('chart_type')
    options_raw = request.form.get('options')
    
    options = [o.strip() for o in options_raw.split(',') if o.strip()]
    
    Question.update(survey_id, question_id, {
        'text': text,
        'type': q_type,
        'chart_type': chart_type,
        'options': options,
    })
    flash('Pregunta actualizada correctamente.')
    return redirect(url_for('admin.edit', survey_id=survey_id))

@bp.route('/edit/<survey_id>/delete_question/<question_id>', methods=['POST'])
def delete_question(survey_id, question_id):
    Question.delete(survey_id, question_id)
    flash('Pregunta eliminada.')
    return redirect(url_for('admin.edit', survey_id=survey_id))

@bp.route('/edit/<survey_id>/reorder', methods=['POST'])
def reorder_questions(survey_id):
    data = request.get_json()
    ordered_ids = data.get('order', [])
    Question.reorder(survey_id, ordered_ids)
    return jsonify({'status': 'ok'})

@bp.route('/delete/<survey_id>', methods=['POST'])
def delete(survey_id):
    Survey.delete(survey_id)
    flash('Encuesta eliminada.')
    return redirect(url_for('admin.dashboard'))

@bp.route('/edit/<survey_id>/update_settings', methods=['POST'])
def update_survey_settings(survey_id):
    title = request.form.get('title')
    access_code = request.form.get('access_code', '').strip()
    
    if not title or not access_code:
        flash('El título y el código son obligatorios.')
        return redirect(url_for('admin.edit', survey_id=survey_id))
        
    Survey.update(survey_id, {
        'title': title,
        'access_code': access_code
    })
    flash('Configuración de la encuesta actualizada.')
    return redirect(url_for('admin.edit', survey_id=survey_id))

@bp.route('/edit/<survey_id>/toggle_info', methods=['POST'])
def toggle_info(survey_id):
    survey = Survey.get_by_id(survey_id)
    if not survey:
        return jsonify({'error': 'not_found'}), 404
        
    current = survey.get('require_participant_info', False)
    Survey.update(survey_id, {'require_participant_info': not current})
    return redirect(url_for('admin.edit', survey_id=survey_id))

@bp.route('/edit/<survey_id>/clear_responses', methods=['POST'])
def clear_responses(survey_id):
    Response.clear_for_survey(survey_id)
    # También reseteamos el índice de la pregunta activa por si acaso
    Survey.update(survey_id, {'active_question_index': -1, 'status': 'standby'})
    flash('Todas las respuestas han sido eliminadas correctamente.')
    return redirect(url_for('admin.edit', survey_id=survey_id))

@bp.route('/results/<survey_id>')
def survey_results(survey_id):
    """View final results for all questions in a survey."""
    survey = Survey.get_by_id(survey_id)
    if not survey:
        flash('Encuesta no encontrada.')
        return redirect(url_for('admin.dashboard'))
        
    questions = Question.get_for_survey(survey_id)
    results_data = []
    
    for q in questions:
        q_results = Response.get_results(survey_id, q['id'])
        total_votes = sum(q_results.values())
        results_data.append({
            'question': q,
            'results': q_results,
            'total_votes': total_votes
        })
        
    return render_template('admin/results.html', survey=survey, results_data=results_data)

# ─── PRESENTER CONTROLS ───

@bp.route('/present/<survey_id>')
def present(survey_id):
    """Presenter view — shows current question and live results."""
    survey = Survey.get_by_id(survey_id)
    if not survey:
        flash('Encuesta no encontrada.')
        return redirect(url_for('admin.dashboard'))

    questions = Question.get_for_survey(survey_id)
    active_index = survey.get('active_question_index', -1)

    active_question = None
    results = {}
    total_votes = 0
    if 0 <= active_index < len(questions):
        active_question = questions[active_index]
        results = Response.get_results(survey_id, active_question['id'])
        total_votes = sum(results.values())

    return render_template('admin/present.html',
                           survey=survey,
                           questions=questions,
                           active_question=active_question,
                           active_index=active_index,
                           results=results,
                           total_votes=total_votes)


@bp.route('/present/<survey_id>/activate', methods=['POST'])
def activate_survey(survey_id):
    """Start the presentation — set status to active, show first question."""
    Survey.update(survey_id, {'status': 'active', 'active_question_index': 0})
    return redirect(url_for('admin.present', survey_id=survey_id))


@bp.route('/present/<survey_id>/next', methods=['POST'])
def next_question(survey_id):
    """Advance to the next question."""
    survey = Survey.get_by_id(survey_id)
    questions = Question.get_for_survey(survey_id)
    current = survey.get('active_question_index', -1)
    new_index = min(current + 1, len(questions) - 1)
    Survey.update(survey_id, {'active_question_index': new_index})
    return redirect(url_for('admin.present', survey_id=survey_id))


@bp.route('/present/<survey_id>/prev', methods=['POST'])
def prev_question(survey_id):
    """Go back to the previous question."""
    survey = Survey.get_by_id(survey_id)
    current = survey.get('active_question_index', 0)
    new_index = max(current - 1, 0)
    Survey.update(survey_id, {'active_question_index': new_index})
    return redirect(url_for('admin.present', survey_id=survey_id))


@bp.route('/present/<survey_id>/jump/<int:index>', methods=['POST'])
def jump_to_question(survey_id, index):
    """Jump to a specific question index."""
    questions = Question.get_for_survey(survey_id)
    if 0 <= index < len(questions):
        Survey.update(survey_id, {'active_question_index': index})
    return redirect(url_for('admin.present', survey_id=survey_id))


@bp.route('/present/<survey_id>/close', methods=['POST'])
def close_survey(survey_id):
    """End the survey."""
    Survey.update(survey_id, {'status': 'closed', 'active_question_index': -1})
    flash('Encuesta cerrada.')
    return redirect(url_for('admin.edit', survey_id=survey_id))


@bp.route('/present/<survey_id>/results')
def live_results(survey_id):
    """AJAX endpoint for live results polling from presenter view."""
    survey = Survey.get_by_id(survey_id)
    if not survey:
        return jsonify({'error': 'not_found'}), 404

    questions = Question.get_for_survey(survey_id)
    active_index = survey.get('active_question_index', -1)

    if 0 <= active_index < len(questions):
        q = questions[active_index]
        results = Response.get_results(survey_id, q['id'])
        total = sum(results.values())
        return jsonify({
            'question': q['text'],
            'question_id': q['id'],
            'options': q['options'],
            'results': results,
            'total_votes': total,
            'active_index': active_index,
            'total_questions': len(questions)
        })

    return jsonify({
        'question': None,
        'results': {},
        'total_votes': 0,
        'active_index': active_index,
        'total_questions': len(questions)
    })

@bp.route('/results/<survey_id>/participants')
def survey_participants(survey_id):
    """View list of unique participants who responded to the survey."""
    survey = Survey.get_by_id(survey_id)
    if not survey:
        flash('Encuesta no encontrada.')
        return redirect(url_for('admin.dashboard'))
        
    participants = Response.get_participants(survey_id)
    return render_template('admin/participants.html', survey=survey, participants=participants)

@bp.route('/results/<survey_id>/participant/<participant_id>')
def participant_detail(survey_id, participant_id):
    """View detailed responses of a specific participant."""
    survey = Survey.get_by_id(survey_id)
    if not survey:
        flash('Encuesta no encontrada.')
        return redirect(url_for('admin.dashboard'))
        
    questions = Question.get_for_survey(survey_id)
    responses = Response.get_for_participant(survey_id, participant_id)
    
    # Map question_id to response for easier indexing in template
    # Map question ID to the list of selected options for that question
    participant_responses = {r['question_id']: r['selected_options'] for r in responses}
    
    # Get participant info (from first response found)
    participant_name = "Anónimo"
    participant_company = "N/A"
    if responses:
        # Use info from the first response
        participant_name = responses[0].get('participant_name') or "Anónimo"
        participant_company = responses[0].get('participant_company') or "N/A"
        
    return render_template('admin/participant_detail.html', 
                          survey=survey, 
                          questions=questions, 
                          participant_responses=participant_responses,
                          participant_name=participant_name,
                          participant_company=participant_company)

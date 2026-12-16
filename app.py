from pathlib import Path
import json, os, math
from xml.etree import ElementTree as ET
from flask import Flask, Response, abort, render_template, request, url_for
from matching import calculate_score, explain_recommendation, analyze_gaps

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 65536
BASE = Path(__file__).parent

ORIGIN = 'https://careerkhojo.tech'
GUIDES = json.loads((BASE / 'guides.json').read_text(encoding='utf-8'))
SLUGS = {guide['role']: slug for slug, guide in GUIDES.items()}
CAREERS = json.loads((BASE / 'careers.json').read_text(encoding='utf-8'))
for career in CAREERS:
    career['slug'] = SLUGS[career['name']]

def load_careers():
    return CAREERS

@app.template_filter('skill_name')
def skill_name(key):
    names = {'sql': 'SQL', 'html_css': 'HTML and CSS', 'oop': 'Object-oriented programming',
             'api_development': 'API development', 'backup_recovery': 'Backup and recovery'}
    return names.get(key, key.replace('_', ' ').capitalize())

def public_url(path):
    # Static hosting serves directory indexes. Flask uses its original routes.
    if app.config.get('STATIC_EXPORT') and path != '/':
        path += '/'
    return ORIGIN + path

def public_paths():
    yield url_for('home')
    yield url_for('assessment')
    for career in CAREERS:
        yield url_for('guide', slug=career['slug'])

@app.get('/robots.txt')
def robots():
    return Response(f'User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n', mimetype='text/plain')

@app.get('/sitemap.xml')
def sitemap():
    root = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for path in public_paths():
        ET.SubElement(ET.SubElement(root, 'url'), 'loc').text = public_url(path)
    return Response(ET.tostring(root, encoding='utf-8', xml_declaration=True), mimetype='application/xml')

@app.after_request
def indexing_policy(response):
    if request.endpoint in ('health', 'recommend') or response.status_code >= 400:
        response.headers['X-Robots-Tag'] = 'noindex'
    if request.endpoint == 'recommend':
        response.headers['Cache-Control'] = 'private, no-store'
    return response

def public_page(template, title, description, **context):
    canonical = public_url(url_for(request.endpoint, **request.view_args))
    schema = {'@context': 'https://schema.org', '@type': 'WebSite',
              'name': 'CareerKhojo', 'alternateName': 'CareerKojo', 'url': ORIGIN + '/'}
    if request.endpoint != 'home':
        schema = {'@context': 'https://schema.org', '@type': 'BreadcrumbList',
                  'itemListElement': [
                      {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': ORIGIN + '/'},
                      {'@type': 'ListItem', 'position': 2, 'name': context.get('label', 'Career assessment'), 'item': canonical}
                  ]}
    return render_template(template, title=title, description=description, canonical=canonical,
                           schema=schema, static_export=app.config.get('STATIC_EXPORT', False), **context)

@app.get('/')
def home():
    return public_page('index.html', 'CareerKhojo | Free Career Guidance for College Students',
                       f'Compare {len(CAREERS)} tech careers, try a beginner project and take a free skills assessment. Get a shortlist and a study plan based on your weekly schedule.',
                       careers=CAREERS)

@app.get('/careers/<slug>')
def guide(slug):
    career = next((c for c in CAREERS if c['slug'] == slug), None)
    if career is None:
        abort(404)
    info = GUIDES[slug]
    name = career['name']
    return public_page('guide.html', f'{name} Roadmap for Students | CareerKhojo',
                       info['description'], career=career, guide=info, label=name,
                       related=GUIDES[info['related']])

@app.get('/assessment')
def assessment():
    return public_page('assessment.html', 'Free Career Assessment for Students | CareerKhojo',
                       f'Rate your skills and choose an interest to compare {len(CAREERS)} tech roles. See your strongest matches, skill gaps and estimated study weeks. No sign-up needed.',
                       careers=CAREERS, skills=sorted({s for c in CAREERS for s in c['skills']}))

@app.post('/recommend')
def recommend():
    careers = load_careers()
    skills = sorted({s for c in careers for s in c['skills']})
    try:
        student = {k: request.form.get(k, '').strip()[:120] for k in ['name', 'degree', 'branch', 'interests']}
        if not all(student.values()) or student['interests'] not in {c['interest'] for c in careers}:
            raise ValueError()
        student['hours'] = int(request.form.get('hours', '8'))
        if not 1 <= student['hours'] <= 80:
            raise ValueError()
        for skill in skills:
            student[skill] = int(request.form.get(skill, '1'))
            if not 1 <= student[skill] <= 5:
                raise ValueError()
    except (ValueError, TypeError):
        return render_template('error.html'), 400
    results = []
    for c in careers:
        gaps = sorted(analyze_gaps(student, c), key=lambda g: g['gap'], reverse=True)
        results.append(dict(name=c['name'], slug=c['slug'], description=c['description'], score=calculate_score(student, c), reasons=explain_recommendation(student, c), gaps=gaps, weeks=max(1, math.ceil(sum(g['gap'] for g in gaps) * 6 / student['hours']))))
    results.sort(key=lambda c: c['score'], reverse=True)
    return render_template('result.html', student=student, recommendations=results)

@app.get('/health')
def health():
    return {'status': 'ok'}

if __name__ == '__main__':
    from waitress import serve
    serve(app, host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))

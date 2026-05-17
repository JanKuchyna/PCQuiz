#!/usr/bin/env python3
"""PSZ Quiz - Flask Web App"""

from flask import Flask, render_template, redirect, url_for, request, session
import subprocess
import json
import os
import random

app = Flask(__name__)
app.secret_key = 'psz-quiz-2024-secret'

PDF_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'PSZ-1-2.pdf')
PROGRESS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'quiz_progress.json')
CHAPTER_SIZE = 50
TEST_SIZE = 30

_questions = None


# ─── PDF Parser ──────────────────────────────────────────────────────────────

def parse_pdf():
    result = subprocess.run(
        ['pdftotext', '-layout', PDF_PATH, '-'],
        capture_output=True, text=True
    )

    questions = []
    lines = result.stdout.split('\n')

    current_q = None
    current_opt = None
    current_correct = None

    def flush_option():
        nonlocal current_opt, current_correct
        if current_opt is not None and current_q is not None:
            text = ' '.join(current_opt).strip()
            if text:
                current_q['options'].append({'text': text, 'correct': current_correct})
        current_opt = None
        current_correct = None

    def flush_question():
        flush_option()
        if current_q and current_q['options']:
            questions.append(current_q)

    for line in lines:
        s = line.strip()
        if not s:
            continue
        if s[0] == '#':
            flush_question()
            current_q = {'question': s[1:].strip(), 'options': []}
            current_opt = None
            current_correct = None
        elif current_q is not None:
            if s[0] in '+-':
                flush_option()
                current_correct = (s[0] == '+')
                current_opt = [s[1:].strip()]
            elif current_opt is not None:
                current_opt.append(s)
            else:
                current_q['question'] += ' ' + s

    flush_question()
    return questions


def get_questions():
    global _questions
    if _questions is None:
        _questions = parse_pdf()
    return _questions


def get_chapters():
    qs = get_questions()
    return [qs[i:i + CHAPTER_SIZE] for i in range(0, len(qs), CHAPTER_SIZE)]


# ─── Progress helpers ─────────────────────────────────────────────────────────

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE) as f:
            return json.load(f)
    return {}


def save_progress(p):
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(p, f, ensure_ascii=False, indent=2)


def ckey(n):
    return f'chapter_{n}'


def get_cp(progress, n):
    return progress.setdefault(ckey(n), {'answered': [], 'incorrect_indices': []})


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route('/')
def home():
    chapters = get_chapters()
    progress = load_progress()
    stats = []
    for i, qs in enumerate(chapters, 1):
        cp = progress.get(ckey(i), {'answered': [], 'incorrect_indices': []})
        answered = len(cp['answered'])
        incorrect = len(cp['incorrect_indices'])
        total = len(qs)
        stats.append({
            'num': i,
            'total': total,
            'answered': answered,
            'incorrect': incorrect,
            'pct': int(answered / total * 100) if total else 0,
            'complete': answered >= total,
        })
    return render_template('home.html', chapters=stats)


@app.route('/chapter/<int:n>')
def chapter(n):
    chapters = get_chapters()
    if n < 1 or n > len(chapters):
        return redirect(url_for('home'))
    progress = load_progress()
    cp = progress.get(ckey(n), {'answered': [], 'incorrect_indices': []})
    total = len(chapters[n - 1])
    answered = len(cp['answered'])
    answered_set = set(cp['answered'])
    next_q = next((i for i in range(total) if i not in answered_set), None)
    return render_template('chapter.html',
        num=n,
        total=total,
        answered=answered,
        incorrect=len(cp['incorrect_indices']),
        pct=int(answered / total * 100) if total else 0,
        complete=answered >= total,
        next_q=next_q,
    )


@app.route('/chapter/<int:n>/start', methods=['POST'])
def start_quiz(n):
    chapters = get_chapters()
    if n < 1 or n > len(chapters):
        return redirect(url_for('home'))
    total = len(chapters[n - 1])
    order = list(range(total))
    if request.form.get('random'):
        random.shuffle(order)
    session[f'order_{n}'] = order
    return redirect(url_for('quiz', n=n))


@app.route('/chapter/<int:n>/start-retake', methods=['POST'])
def start_retake(n):
    chapters = get_chapters()
    if n < 1 or n > len(chapters):
        return redirect(url_for('home'))
    progress = load_progress()
    cp = progress.get(ckey(n), {'answered': [], 'incorrect_indices': []})
    indices = list(cp['incorrect_indices'])
    if request.form.get('random'):
        random.shuffle(indices)
    session[f'retake_{n}'] = {
        'remaining': indices,
        'total': len(indices),
        'fixed': 0,
    }
    return redirect(url_for('retake', n=n))


@app.route('/chapter/<int:n>/quiz')
def quiz(n):
    chapters = get_chapters()
    if n < 1 or n > len(chapters):
        return redirect(url_for('home'))
    chapter_qs = chapters[n - 1]
    progress = load_progress()
    cp = progress.get(ckey(n), {'answered': [], 'incorrect_indices': []})
    answered_set = set(cp['answered'])

    # If showing result from last answer
    result = session.pop('quiz_result', None)
    if result:
        q_idx = result['q_idx']
        q = chapter_qs[q_idx]
        multi = sum(1 for o in q['options'] if o['correct']) > 1
        return render_template('quiz.html',
            n=n, q_idx=q_idx, q=q, multi=multi,
            result=result,
            answered=len(cp['answered']),
            total=len(chapter_qs),
            incorrect=len(cp['incorrect_indices']),
            pct=int(len(cp['answered']) / len(chapter_qs) * 100),
        )

    # Use stored order (set by /start) or fall back to sequential
    order = session.get(f'order_{n}', list(range(len(chapter_qs))))
    q_idx = next((i for i in order if i not in answered_set), None)
    if q_idx is None:
        return redirect(url_for('chapter', n=n))

    q = chapter_qs[q_idx]
    multi = sum(1 for o in q['options'] if o['correct']) > 1
    return render_template('quiz.html',
        n=n, q_idx=q_idx, q=q, multi=multi,
        result=None,
        answered=len(cp['answered']),
        total=len(chapter_qs),
        incorrect=len(cp['incorrect_indices']),
        pct=int(len(cp['answered']) / len(chapter_qs) * 100),
    )


@app.route('/chapter/<int:n>/answer', methods=['POST'])
def answer(n):
    chapters = get_chapters()
    chapter_qs = chapters[n - 1]
    q_idx = int(request.form['q_idx'])
    q = chapter_qs[q_idx]

    progress = load_progress()
    cp = get_cp(progress, n)

    i_dont_know = 'i_dont_know' in request.form
    correct_set = set(i for i, o in enumerate(q['options']) if o['correct'])

    if i_dont_know:
        selected = set()
        is_correct = False
    else:
        raw = request.form.getlist('answer')
        selected = set(int(s) for s in raw if s.isdigit())
        is_correct = selected == correct_set

    if q_idx not in cp['answered']:
        cp['answered'].append(q_idx)
    if not is_correct and q_idx not in cp['incorrect_indices']:
        cp['incorrect_indices'].append(q_idx)

    save_progress(progress)

    session['quiz_result'] = {
        'is_correct': is_correct,
        'i_dont_know': i_dont_know,
        'selected': list(selected),
        'correct_indices': sorted(correct_set),
        'q_idx': q_idx,
    }
    return redirect(url_for('quiz', n=n))


@app.route('/chapter/<int:n>/review')
def review(n):
    chapters = get_chapters()
    if n < 1 or n > len(chapters):
        return redirect(url_for('home'))
    chapter_qs = chapters[n - 1]
    progress = load_progress()
    cp = progress.get(ckey(n), {'answered': [], 'incorrect_indices': []})

    page = request.args.get('p', 0, type=int)
    incorrect_indices = cp['incorrect_indices']
    if not incorrect_indices:
        return render_template('review.html', n=n, q=None, page=0, total=0)

    page = max(0, min(page, len(incorrect_indices) - 1))
    q_idx = incorrect_indices[page]
    q = chapter_qs[q_idx]
    correct_indices = [i for i, o in enumerate(q['options']) if o['correct']]

    return render_template('review.html',
        n=n, q=q, q_idx=q_idx,
        page=page,
        total=len(incorrect_indices),
        correct_indices=correct_indices,
    )


@app.route('/chapter/<int:n>/retake')
def retake(n):
    chapters = get_chapters()
    if n < 1 or n > len(chapters):
        return redirect(url_for('home'))
    chapter_qs = chapters[n - 1]
    progress = load_progress()
    cp = progress.get(ckey(n), {'answered': [], 'incorrect_indices': []})

    incorrect_indices = cp['incorrect_indices']
    if not incorrect_indices:
        return redirect(url_for('chapter', n=n))

    # Session tracks which indices remain to answer in this retake round
    skey = f'retake_{n}'
    if skey not in session or not session[skey]['remaining']:
        session[skey] = {
            'remaining': list(incorrect_indices),
            'total': len(incorrect_indices),
            'fixed': 0,
        }

    state = session[skey]

    result = session.pop('retake_result', None)
    if result:
        q_idx = result['q_idx']
        q = chapter_qs[q_idx]
        multi = sum(1 for o in q['options'] if o['correct']) > 1
        return render_template('retake.html',
            n=n, q_idx=q_idx, q=q, multi=multi,
            result=result,
            remaining=len(state['remaining']),
            total=state['total'],
            fixed=state['fixed'],
        )

    # Pick next question from remaining
    q_idx = state['remaining'][0]
    q = chapter_qs[q_idx]
    multi = sum(1 for o in q['options'] if o['correct']) > 1
    return render_template('retake.html',
        n=n, q_idx=q_idx, q=q, multi=multi,
        result=None,
        remaining=len(state['remaining']),
        total=state['total'],
        fixed=state['fixed'],
    )


@app.route('/chapter/<int:n>/retake/answer', methods=['POST'])
def retake_answer(n):
    chapters = get_chapters()
    chapter_qs = chapters[n - 1]
    q_idx = int(request.form['q_idx'])
    q = chapter_qs[q_idx]

    progress = load_progress()
    cp = get_cp(progress, n)

    i_dont_know = 'i_dont_know' in request.form
    correct_set = set(i for i, o in enumerate(q['options']) if o['correct'])

    if i_dont_know:
        selected = set()
        is_correct = False
    else:
        raw = request.form.getlist('answer')
        selected = set(int(s) for s in raw if s.isdigit())
        is_correct = selected == correct_set

    skey = f'retake_{n}'
    state = session.get(skey, {'remaining': [], 'total': 0, 'fixed': 0})

    # Remove from remaining regardless
    remaining = [i for i in state['remaining'] if i != q_idx]

    if is_correct:
        # Remove from incorrect_indices — they got it right
        cp['incorrect_indices'] = [i for i in cp['incorrect_indices'] if i != q_idx]
        state['fixed'] = state.get('fixed', 0) + 1
    # If wrong, keep in incorrect_indices (already there)

    state['remaining'] = remaining
    session[skey] = state
    save_progress(progress)

    session['retake_result'] = {
        'is_correct': is_correct,
        'i_dont_know': i_dont_know,
        'selected': list(selected),
        'correct_indices': sorted(correct_set),
        'q_idx': q_idx,
        'done': len(remaining) == 0,
        'fixed': state['fixed'],
        'total': state['total'],
    }
    return redirect(url_for('retake', n=n))


@app.route('/chapter/<int:n>/reset-incorrect', methods=['POST'])
def reset_incorrect(n):
    progress = load_progress()
    cp = get_cp(progress, n)
    cp['incorrect_indices'] = []
    save_progress(progress)
    session.pop(f'retake_{n}', None)
    return redirect(url_for('chapter', n=n))


@app.route('/chapter/<int:n>/restart', methods=['POST'])
def restart(n):
    progress = load_progress()
    cp = get_cp(progress, n)
    cp['incorrect_indices'] = []
    cp['answered'] = []
    save_progress(progress)
    session.pop(f'retake_{n}', None)
    session.pop(f'order_{n}', None)
    return redirect(url_for('chapter', n=n))


# ─── Random test from all chapters ───────────────────────────────────────────

@app.route('/test/start', methods=['POST'])
def test_start():
    qs = get_questions()
    size = min(TEST_SIZE, len(qs))
    indices = random.sample(range(len(qs)), size)
    session['test'] = {
        'questions': indices,
        'answers': {},
    }
    return redirect(url_for('test'))


@app.route('/test')
def test():
    state = session.get('test')
    if not state:
        return redirect(url_for('home'))

    qs = get_questions()
    q_indices = state['questions']
    answers = state['answers']

    result = session.pop('test_result', None)
    if result:
        q_abs = result['q_abs_idx']
        q = qs[q_abs]
        multi = sum(1 for o in q['options'] if o['correct']) > 1
        position = q_indices.index(q_abs) + 1
        is_last = position == len(q_indices)
        return render_template('test.html',
            q=q, q_abs_idx=q_abs, multi=multi,
            result=result,
            position=position,
            total=len(q_indices),
            answered=len(answers),
            is_last=is_last,
        )

    next_q = next((i for i in q_indices if str(i) not in answers), None)
    if next_q is None:
        return redirect(url_for('test_summary'))

    q = qs[next_q]
    multi = sum(1 for o in q['options'] if o['correct']) > 1
    position = q_indices.index(next_q) + 1
    return render_template('test.html',
        q=q, q_abs_idx=next_q, multi=multi,
        result=None,
        position=position,
        total=len(q_indices),
        answered=len(answers),
        is_last=False,
    )


@app.route('/test/answer', methods=['POST'])
def test_answer():
    qs = get_questions()
    q_abs = int(request.form['q_abs_idx'])
    q = qs[q_abs]

    i_dont_know = 'i_dont_know' in request.form
    correct_set = set(i for i, o in enumerate(q['options']) if o['correct'])

    if i_dont_know:
        selected = set()
        is_correct = False
    else:
        raw = request.form.getlist('answer')
        selected = set(int(s) for s in raw if s.isdigit())
        is_correct = selected == correct_set

    state = session.get('test')
    if state:
        state['answers'][str(q_abs)] = {
            'is_correct': is_correct,
            'selected': list(selected),
            'correct_indices': sorted(correct_set),
            'i_dont_know': i_dont_know,
        }
        session['test'] = state

    session['test_result'] = {
        'is_correct': is_correct,
        'i_dont_know': i_dont_know,
        'selected': list(selected),
        'correct_indices': sorted(correct_set),
        'q_abs_idx': q_abs,
    }
    return redirect(url_for('test'))


@app.route('/test/summary')
def test_summary():
    state = session.get('test')
    if not state:
        return redirect(url_for('home'))

    qs = get_questions()
    q_indices = state['questions']
    answers = state['answers']

    correct_count = sum(1 for a in answers.values() if a.get('is_correct'))
    total = len(q_indices)

    results = []
    for q_idx in q_indices:
        a = answers.get(str(q_idx))
        results.append({
            'q_idx': q_idx,
            'chapter': q_idx // CHAPTER_SIZE + 1,
            'q': qs[q_idx],
            'answer': a,
        })

    return render_template('test_summary.html',
        results=results,
        correct=correct_count,
        total=total,
        pct=int(correct_count / total * 100) if total else 0,
    )


if __name__ == '__main__':
    print(f'Loading {len(get_questions())} questions from PDF...')
    app.run(debug=True, port=5050)

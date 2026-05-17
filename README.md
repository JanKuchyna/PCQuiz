# PSZ Quiz

A web-based quiz app for studying questions from `PSZ-1-2.pdf`. Questions are auto-extracted from the PDF, split into chapters of 50, and presented one at a time with progress tracking, an incorrect-answer review mode, a "retake incorrect" quiz, and a random 30-question test across all chapters.

## Requirements

- **Python 3.9+**
- The file **`PSZ-1-2.pdf`** in the same directory as `quiz_app.py`

That's it — PDF parsing is done with `pypdf` (pure Python), no system tools needed. Works on **Linux, macOS, and Windows** out of the box.

---

## Setup

### 1. Install Python

If you don't have Python 3.9+:

- **Windows / macOS:** <https://www.python.org/downloads/> — during the Windows installer, check **"Add Python to PATH"**.
- **Linux:** use your package manager, e.g. `sudo apt install python3 python3-pip`.

Verify:
```bash
python --version       # Windows / sometimes macOS
python3 --version      # Linux / macOS
```

### 2. Install the Python dependencies

From the project folder:

```bash
pip install -r requirements.txt
```

> On Linux/macOS you may need `pip3` instead of `pip`.
> On some Linux distros (Arch, recent Debian) `pip` refuses to install system-wide; either use a virtualenv (`python -m venv .venv && source .venv/bin/activate`) or pass `--break-system-packages`.

### 3. Run the app

```bash
python quiz_app.py
```

Open <http://localhost:5050> in your browser.

---

## Usage

- **Home page** — list of chapters with progress bars, plus a "🎲 Náhodný test" button that picks 30 random questions from all chapters.
- **Chapter page** — choose to start/continue the chapter, retake incorrect answers as a quiz, or browse incorrect answers in read-only mode. Each start button has a **"Náhodné pořadí"** toggle for shuffled question order.
- **Quiz** — radio buttons for single-correct questions, checkboxes for multi-correct. Submit with **Potvrdit**, skip with **Nevím** (counts as wrong). Keyboard: `1–9` to select, `Enter` to confirm, `→` to advance after the result.
- **Incorrect answers** are stored per chapter; you can reset them or restart the whole chapter from the chapter menu. Answering an incorrect question correctly in retake mode automatically removes it from the list.

## Files

| File | Purpose |
|---|---|
| `quiz_app.py` | Flask app + PDF parser + routes |
| `templates/` | HTML templates |
| `PSZ-1-2.pdf` | The source question PDF |
| `quiz_progress.json` | Per-chapter progress (auto-created on first answer) |
| `requirements.txt` | Python dependencies (`flask`, `pypdf`) |

## Resetting progress

Delete `quiz_progress.json` and restart the app — all chapters will be empty again.

## Changing the port

Edit the last line of `quiz_app.py`:
```python
app.run(debug=True, port=5050)
```
Avoid browser-restricted ports (e.g. `6000`, `6666`).

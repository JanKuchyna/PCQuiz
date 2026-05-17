# PSZ Quiz

A web-based quiz app for studying questions from `PSZ-1-2.pdf`. Questions are auto-extracted from the PDF, split into chapters of 50, and presented one at a time with progress tracking, an incorrect-answer review mode, a "retake incorrect" quiz, and a random 30-question test across all chapters.

## Requirements

- **Python 3.9+**
- **Flask** (installed via `requirements.txt`)
- **pdftotext** (a command-line tool from Poppler) — must be on your `PATH`
- The file **`PSZ-1-2.pdf`** in the same directory as `quiz_app.py`

---

## Setup — Linux / macOS

`pdftotext` is usually preinstalled or one package away.

```bash
# Linux (Debian/Ubuntu)
sudo apt install poppler-utils

# Linux (Arch)
sudo pacman -S poppler

# macOS
brew install poppler
```

Then install Python deps and run:

```bash
pip install -r requirements.txt
python quiz_app.py
```

Open <http://localhost:5050> in your browser.

---

## Setup — Windows

Windows doesn't ship `pdftotext`, so you have to install Poppler manually. It's a one-time setup.

### 1. Install Python

If you don't have it: <https://www.python.org/downloads/windows/>
During the installer, **check "Add Python to PATH"**.

Verify:
```powershell
python --version
```

### 2. Install Poppler (provides `pdftotext.exe`)

1. Download the latest Windows release from
   <https://github.com/oschwartz10612/poppler-windows/releases>
   (grab the `Release-XX.XX.X-0.zip` file)
2. Extract it somewhere permanent, e.g. `C:\Program Files\poppler\`
3. You should now have a folder like `C:\Program Files\poppler\poppler-XX.XX.X\Library\bin\` that contains `pdftotext.exe`
4. **Add that `bin` folder to your PATH:**
   - Press <kbd>Win</kbd>, search for *"environment variables"* → open **"Edit the system environment variables"**
   - Click **Environment Variables…**
   - Under **User variables**, select **Path** → **Edit** → **New**
   - Paste the path to the `bin` folder (e.g. `C:\Program Files\poppler\poppler-24.08.0\Library\bin`)
   - Click **OK** on every dialog
5. **Open a new PowerShell / Command Prompt window** (PATH changes don't apply to already-open shells) and verify:
   ```powershell
   pdftotext -v
   ```
   You should see a version line. If you get "not recognized as a command", the PATH isn't set up yet — re-check step 4 and reopen the terminal.

### 3. Install the Python dependencies

```powershell
cd path\to\siteTesting
pip install -r requirements.txt
```

### 4. Run the app

```powershell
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
| `requirements.txt` | Python dependencies |

## Resetting progress

Delete `quiz_progress.json` and restart the app — all chapters will be empty again.

## Changing the port

Edit the last line of `quiz_app.py`:
```python
app.run(debug=True, port=5050)
```
Avoid browser-restricted ports (e.g. `6000`, `6666`).

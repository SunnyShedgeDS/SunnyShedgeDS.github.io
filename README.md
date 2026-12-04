# sunnyshedgeds.github.io

My personal portfolio site, generated with Python.

## How it's built

| File | What it does |
|---|---|
| `content.json` | All the text: intro, projects, skills, experience |
| `template.html` | The page design (HTML/CSS/JS with Jinja2 placeholders) |
| `build.py` | Reads the content, draws an SVG chart for each project in pure Python, and writes `index.html` |
| `index.html` | The generated site that GitHub Pages serves |

The **Python lab** section runs real Python (NumPy) in the visitor's browser using [Pyodide](https://pyodide.org). It loads only when someone clicks **Run**, so the page stays fast.

## Updating the site

```bash
pip install jinja2
# edit content.json
python build.py
git add . && git commit -m "Update portfolio" && git push
```

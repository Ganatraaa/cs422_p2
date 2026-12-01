# Team Tasks: Eugene Music Show Finder

Jacob Ganatra, Dylan Moe, Chris Warner
12/1/2026

What's done, and what each person finishes before the 12/1 8 PM submission and the 12/2 presentation.

## Done (Jacob)

Everything in the SRS works: accounts and login, posting, editing, and deleting shows, the duplicate warning, search, artist pages, comments, sample data, the status page, 25 passing tests, and the README. The pages work but are plain.

## Dylan: UI

Make the pages look good. **Only edit `templates/` and `static/style.css`**, so you can't break the Python.

1. Pull the repo and run `sh run.sh`, then open http://127.0.0.1:5001 and log in as `sample_artist` / `samplepass`.
2. Restyle `static/style.css`: colors, fonts, spacing, show cards, the header. Class names are listed at the top of each template.
3. Improve the layout in `templates/` if you want (for example a two-column show page). Keep every `{{ ... }}` and `{% ... %}` tag and every form field `name=` exactly as they are; the Python depends on them.
4. Check every page: home, search, show page, post and edit form, login, create account, artist page, status page.
5. Run the tests before pushing: `.venv/bin/python -m unittest discover tests` (all should pass).
6. Push on a branch and open a pull request.

## Chris: presentation and documentation

1. **Slides for 12/2** (8 minutes, all three of us present): the user group and what we learned, a live demo (search, post a show, comment), the architecture (Figure 1 from the SDS), and testing (25 tests).
2. **Update the SDS to match what was built.** Use the Code structure and Database sections of the README; the modules match the SDS's architecture.
3. **Library report:** Flask is our only added library: why we need it (it handles web requests), why the standard library alone isn't enough, the impact without it, and the risk (low; a widely used and stable library).
4. **Task log and hours:** record who did what and when.
5. **Linux install test:** if you have Linux, follow only the README on a fresh copy and note the result in the README.

## Submission checklist (whoever submits)

- [ ] All tests pass
- [ ] Fresh install works by following only the README
- [ ] Zip contains no `.venv/`, `data/`, or `__pycache__/` folders
- [ ] SRS, SDS, project plan, library report, and README included as PDF or text

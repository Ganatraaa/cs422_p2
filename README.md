# Eugene Music Show Finder

Jacob Ganatra, Dylan Moe, Chris Warner
12/1/2026

A local web application where people post upcoming music shows and house shows in Eugene, Oregon, find shows by artist, date, or location, and comment on them. Built for CS 422 Software Methodologies (Project 2).

## Requirements

- Python 3.10 or newer (`python3 --version` to check)
- A web browser
- One added library, Flask 3.1.3, which the install step puts in a Python virtual environment (venv). Nothing is installed outside the project folder, and no online accounts are needed.

Tested on macOS (Python 3.13) and Linux (Python 3.13).

## Install and run

From a terminal in the project folder:

    sh run.sh

The first run creates the venv, installs Flask, and loads sample shows (about 30 seconds). Then open **http://127.0.0.1:5001** in a web browser. Press Ctrl+C in the terminal to stop the app.

To run the steps by hand instead:

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python app.py

## Sample accounts

The sample data includes three accounts, all with the password `samplepass`:

| Username | Posted |
| --- | --- |
| sample_artist | 3 shows |
| sample_host | 4 shows (one in the past, to show past shows are hidden) |
| sample_fan | 1 show and 2 comments |

The sample artists and venues are made up. You can also create your own account.

## Using the app

- **Upcoming shows** (home page): every upcoming show, soonest first. Past shows are hidden but kept in the database.
- **Search**: any mix of artist, date, and location. Artist and location match part of a name ("junip" finds "Juniper Static").
- **Show page**: select a show for its details and comments. Select the artist's name to see all of their upcoming shows.
- **Post a show** (log in first): artist, date, start time, and location are required. If the same artist, date, and location is already listed, the app warns you and asks you to confirm.
- **Edit or delete**: only the person who posted a show sees these options on its page.
- **Comments** (log in first): add comments under any show, and delete your own.
- **System status** (link at the bottom of every page): checks that each module and the database are working.

## Code structure

The app follows the architecture in the SDS: a web layer calls the feature modules, and only the data store reads or writes the database.

| File | Module | What it does |
| --- | --- | --- |
| `app.py` | Web layer | Flask routes: turns each browser request into calls to the modules below and picks the page to show. No database code. |
| `accounts.py` | Accounts | Registration, salted password hashing (PBKDF2, from the standard library), and login. |
| `shows.py` | Shows | Checking show details, posting, editing, deleting, duplicate warnings, and an artist's upcoming shows. |
| `search.py` | Search | The upcoming list and searches by artist, date, and location. |
| `comments.py` | Comments | Adding, listing, and deleting comments. |
| `data_store.py` | Data store | The only module that runs SQL, against the SQLite database at `data/showfinder.db`. |
| `status.py` | Status and sample data | Loads sample data and checks each module. Run `.venv/bin/python status.py` for a status report in the terminal. |
| `templates/` | Pages | One HTML template per page; `base.html` holds the shared header and navigation. |
| `static/style.css` | Styles | The look of every page. |
| `tests/` | Tests | 25 unit tests for the modules and the web pages. |

### Database

Three tables, created automatically on first run in `data/showfinder.db`:

- `users`: id, username (unique, any capitalization), password_hash, created_at
- `shows`: id, user_id, artist, show_date (YYYY-MM-DD), start_time (HH:MM), location, description, created_at
- `comments`: id, show_id, user_id, body, created_at

Deleting a show deletes its comments. To start over with fresh sample data, stop the app, delete the `data/` folder, and run it again.

## Running the tests

    .venv/bin/python -m unittest discover tests

Each test uses a temporary database, so your data is never touched.

## Troubleshooting

- **"python3: command not found"**: install Python from python.org.
- **Port 5001 already in use**: run on another port with `PORT=5050 .venv/bin/python app.py` and open http://127.0.0.1:5050.

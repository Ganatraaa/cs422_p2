"""
data_store.py
12/1/2026
Jacob Ganatra

The only module that reads or writes the SQLite database (data/showfinder.db),
every other module calls these functions instead of running sql itself
"""

#built-in sqlite database library
import sqlite3
#file path helper
from pathlib import Path

#database file, data/ is in .gitignore so it won't be committed
DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "showfinder.db"

#sql that creates the tables, "IF NOT EXISTS" makes it safe to run every time
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS shows (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    artist      TEXT NOT NULL,
    show_date   TEXT NOT NULL,
    start_time  TEXT NOT NULL,
    location    TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_shows_date ON shows (show_date, start_time);

CREATE TABLE IF NOT EXISTS comments (
    id         INTEGER PRIMARY KEY,
    show_id    INTEGER NOT NULL REFERENCES shows(id) ON DELETE CASCADE,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    body       TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

#columns returned for a show, with the poster's username
SHOW_COLUMNS = """
    shows.id, shows.user_id, shows.artist, shows.show_date, shows.start_time,
    shows.location, shows.description, shows.created_at, users.username AS poster
"""


#connecting

def connect(db_path=None):
    """
    Opens the database, creating the file and tables if they don't exist yet
    """
    #use the default database unless given one
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    #make data/ if missing
    path.parent.mkdir(parents=True, exist_ok=True)
    #open the database file
    conn = sqlite3.connect(path)
    #lets rows be read by column name, row["artist"]
    conn.row_factory = sqlite3.Row
    #turn on foreign keys so deleting a show deletes its comments
    conn.execute("PRAGMA foreign_keys = ON")
    #create the tables on first use
    conn.executescript(SCHEMA)
    #hand back the open connection
    return conn


def _run(sql, params=(), db_path=None, fetch=None):
    """
    Runs one sql statement in a transaction, fetch is None, 'one', or 'all'
    """
    #open the database
    conn = connect(db_path)
    try:
        #commits on success, undoes the change on an error
        with conn:
            #run the statement with its values filled in safely
            cur = conn.execute(sql, params)
            #return one row
            if fetch == "one":
                return cur.fetchone()
            #return every row
            if fetch == "all":
                return cur.fetchall()
            #return the id of an inserted row
            return cur.lastrowid
    finally:
        #always close the database
        conn.close()


#users

def create_user(username, password_hash, db_path=None):
    """
    Adds a user and returns their id, raises sqlite3.IntegrityError if the username is taken
    """
    #insert the new user row
    return _run("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash), db_path)


def get_user_by_name(username, db_path=None):
    """
    Returns the user with this username (any capitalization), or None
    """
    #look up one user by name
    return _run("SELECT * FROM users WHERE username = ?", (username,), db_path, "one")


def get_user(user_id, db_path=None):
    """
    Returns the user with this id, or None
    """
    #look up one user by id
    return _run("SELECT * FROM users WHERE id = ?", (user_id,), db_path, "one")


#shows

def create_show(user_id, artist, show_date, start_time, location, description, db_path=None):
    """
    Adds a show posted by a user and returns its id
    """
    #insert the new show row
    return _run("INSERT INTO shows (user_id, artist, show_date, start_time, location, description) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, artist, show_date, start_time, location, description), db_path)


def update_show(show_id, artist, show_date, start_time, location, description, db_path=None):
    """
    Replaces the details of a show
    """
    #overwrite the show's fields
    _run("UPDATE shows SET artist = ?, show_date = ?, start_time = ?, location = ?, description = ? "
         "WHERE id = ?",
         (artist, show_date, start_time, location, description, show_id), db_path)


def delete_show(show_id, db_path=None):
    """
    Deletes a show and its comments
    """
    #remove the show, its comments go with it
    _run("DELETE FROM shows WHERE id = ?", (show_id,), db_path)


def get_show(show_id, db_path=None):
    """
    Returns one show with its poster's username, or None
    """
    #look up one show and who posted it
    return _run(f"SELECT {SHOW_COLUMNS} FROM shows JOIN users ON users.id = shows.user_id "
                "WHERE shows.id = ?", (show_id,), db_path, "one")


def find_shows(today, artist="", show_date="", location="", exact_artist=False, db_path=None):
    """
    Returns upcoming shows (on or after today), soonest first, filtered by any
    criteria given; artist and location match partially unless exact_artist is set
    """
    #only upcoming shows
    where = ["shows.show_date >= ?"]
    #value for the upcoming check
    params = [today]
    #exact artist match, used by artist pages
    if artist and exact_artist:
        #compare the whole name, ignoring capitalization
        where.append("shows.artist = ? COLLATE NOCASE")
        #the artist to match
        params.append(artist)
    #partial artist match, used by search
    elif artist:
        #match any name containing the text
        where.append("shows.artist LIKE ?")
        #wrap the text in wildcards
        params.append(f"%{artist}%")
    #date filter
    if show_date:
        #match the exact date
        where.append("shows.show_date = ?")
        #the date to match
        params.append(show_date)
    #location filter, partial match
    if location:
        #match any location containing the text
        where.append("shows.location LIKE ?")
        #wrap the text in wildcards
        params.append(f"%{location}%")
    #run the search, soonest show first
    return _run(f"SELECT {SHOW_COLUMNS} FROM shows JOIN users ON users.id = shows.user_id "
                f"WHERE {' AND '.join(where)} ORDER BY shows.show_date, shows.start_time, shows.id",
                params, db_path, "all")


def find_duplicate(artist, show_date, location, exclude_id=None, db_path=None):
    """
    Returns an existing show with the same artist, date, and location, or None
    """
    #look for a matching show, skipping the one being edited
    return _run("SELECT * FROM shows WHERE artist = ? COLLATE NOCASE AND show_date = ? "
                "AND location = ? COLLATE NOCASE AND id != ?",
                (artist, show_date, location, exclude_id or -1), db_path, "one")


#comments

def create_comment(show_id, user_id, body, db_path=None):
    """
    Adds a comment on a show and returns its id
    """
    #insert the new comment row
    return _run("INSERT INTO comments (show_id, user_id, body) VALUES (?, ?, ?)",
                (show_id, user_id, body), db_path)


def get_comment(comment_id, db_path=None):
    """
    Returns one comment, or None
    """
    #look up one comment by id
    return _run("SELECT * FROM comments WHERE id = ?", (comment_id,), db_path, "one")


def list_comments(show_id, db_path=None):
    """
    Returns a show's comments with usernames, oldest first
    """
    #every comment on the show with its writer's name
    return _run("SELECT comments.*, users.username FROM comments "
                "JOIN users ON users.id = comments.user_id "
                "WHERE comments.show_id = ? ORDER BY comments.created_at, comments.id",
                (show_id,), db_path, "all")


def delete_comment(comment_id, db_path=None):
    """
    Deletes one comment
    """
    #remove the comment row
    _run("DELETE FROM comments WHERE id = ?", (comment_id,), db_path)


#status

def table_counts(db_path=None):
    """
    Returns how many rows each table holds
    """
    #open the database
    conn = connect(db_path)
    try:
        #count the rows in each table
        return {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in ("users", "shows", "comments")}
    finally:
        #always close the database
        conn.close()

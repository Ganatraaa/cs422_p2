"""
app.py
12/1/2026
Jacob Ganatra

Web layer for the Eugene Music Show Finder: the Flask routes that turn browser
requests into calls to the accounts, shows, search, and comments modules.
It holds no database code. Run with: python app.py, then open http://127.0.0.1:5001
"""

#reads the PORT setting
import os
#makes a random secret key
import secrets
#formats dates and times for display
from datetime import datetime
#keeps a view's name when wrapping it
from functools import wraps
#file path helper
from pathlib import Path

#flask pieces used by the routes
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for

#feature modules
import accounts
import comments
import data_store as store
import search
import shows
import status

#file holding the secret key that signs login sessions, kept in data/ so it isn't committed
SECRET_KEY_FILE = Path(__file__).resolve().parent / "data" / "secret_key"


def load_secret_key():
    """
    Returns the session secret key, creating and saving one on first run
    """
    #make data/ if missing
    SECRET_KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    #create a random key the first time
    if not SECRET_KEY_FILE.exists():
        SECRET_KEY_FILE.write_text(secrets.token_hex(32))
    #read the saved key
    return SECRET_KEY_FILE.read_text().strip()


def create_app(db_path=None, secret_key=None):
    """
    Builds the Flask app, db_path lets tests use a temporary database
    """
    #make the flask app
    app = Flask(__name__)
    #key that signs the session cookie
    app.secret_key = secret_key or load_secret_key()
    #database used by every route
    app.config["DB_PATH"] = db_path

    #template filter for dates
    @app.template_filter("nice_date")
    def nice_date(value):
        #'2026-12-05' -> 'Sat, Dec 5, 2026'
        try:
            #read the stored date
            d = datetime.strptime(value, "%Y-%m-%d")
            #write it out readably
            return f"{d:%a, %b} {d.day}, {d.year}"
        except (TypeError, ValueError):
            #leave bad values as they are
            return value

    #template filter for times
    @app.template_filter("nice_time")
    def nice_time(value):
        #'20:00' -> '8:00 PM'
        try:
            #read the stored time
            t = datetime.strptime(value, "%H:%M")
            #write it as 12-hour time
            return f"{t.hour % 12 or 12}:{t:%M %p}"
        except (TypeError, ValueError):
            #leave bad values as they are
            return value

    def db():
        #database path for this app
        return app.config["DB_PATH"]

    #runs before every request
    @app.before_request
    def load_user():
        #look up the logged-in user, if any, for every request
        user_id = session.get("user_id")
        #save the user for templates and routes, None if logged out
        g.user = store.get_user(user_id, db()) if user_id else None

    def login_required(view):
        #send visitors who aren't logged in to the login page
        @wraps(view)
        def wrapped(*args, **kwargs):
            #not logged in
            if g.user is None:
                flash("Please log in first.")
                #go to login, then come back here after
                return redirect(url_for("login", next=request.path))
            #logged in, run the page normally
            return view(*args, **kwargs)
        #the wrapped page
        return wrapped

    #home and search

    #home page
    @app.route("/")
    def home():
        #upcoming shows, soonest first
        return render_template("home.html", shows=search.upcoming(db()))

    #search page
    @app.route("/search")
    def search_page():
        #search fields from the url
        artist = request.args.get("artist", "")
        show_date = request.args.get("date", "")
        location = request.args.get("location", "")
        #nothing found yet
        results, errors = [], []
        #only search once the form was submitted
        searched = "submitted" in request.args
        if searched:
            #run the search
            results, errors = search.search(artist, show_date, location, db())
        #show the form and any results
        return render_template("search.html", results=results, errors=errors, searched=searched,
                               artist=artist, show_date=show_date, location=location)

    #accounts

    #sign up page
    @app.route("/register", methods=["GET", "POST"])
    def register():
        #no problems yet
        errors = []
        #try to create the account when the form is submitted
        if request.method == "POST":
            user_id, errors = accounts.register(request.form.get("username"),
                                                request.form.get("password"), db())
            #log in the new user
            if user_id:
                #start a fresh session
                session.clear()
                #remember who is logged in
                session["user_id"] = user_id
                flash("Account created. You're logged in.")
                #go home
                return redirect(url_for("home"))
        #show the form, keeping the typed username
        return render_template("register.html", errors=errors,
                               username=request.form.get("username", ""))

    #log in page
    @app.route("/login", methods=["GET", "POST"])
    def login():
        #no problem yet
        error = None
        #check the username and password when the form is submitted
        if request.method == "POST":
            user = accounts.login(request.form.get("username"), request.form.get("password"), db())
            #correct login
            if user:
                #start a fresh session
                session.clear()
                #remember who is logged in
                session["user_id"] = user["id"]
                flash(f"Welcome back, {user['username']}.")
                #return to the page that asked for login, only if it's on this site
                target = request.args.get("next", "")
                return redirect(target if target.startswith("/") and not target.startswith("//")
                                else url_for("home"))
            #wrong username or password
            error = "Incorrect username or password."
        #show the form, keeping the typed username
        return render_template("login.html", error=error, username=request.form.get("username", ""))

    #log out button
    @app.route("/logout", methods=["POST"])
    def logout():
        #end the session
        session.clear()
        flash("You're logged out.")
        #go home
        return redirect(url_for("home"))

    #shows

    #post a show page
    @app.route("/shows/new", methods=["GET", "POST"])
    @login_required
    def post_show():
        #no problems or duplicate yet
        errors, duplicate = [], None
        #try to post the show when the form is submitted
        if request.method == "POST":
            #the checkbox confirms posting a possible duplicate
            show_id, errors, duplicate = shows.post_show(
                g.user["id"], request.form, request.form.get("confirm_duplicate") == "yes", db())
            #posted, go to the new show
            if show_id:
                flash("Show posted.")
                return redirect(url_for("show_detail", show_id=show_id))
        #show the form with any errors or duplicate warning
        return render_template("show_form.html", errors=errors, duplicate=duplicate,
                               form=request.form, editing=False)

    #one show's page
    @app.route("/shows/<int:show_id>")
    def show_detail(show_id):
        #load the show
        show = store.get_show(show_id, db())
        #unknown show
        if show is None:
            abort(404)
        #show it with its comments and edit buttons if allowed
        return render_template("show.html", show=show,
                               comments=comments.show_comments(show_id, db()),
                               can_change=shows.can_change(g.user["id"] if g.user else None, show))

    #edit a show page
    @app.route("/shows/<int:show_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_show(show_id):
        #load the show
        show = store.get_show(show_id, db())
        #only the poster may edit
        if not shows.can_change(g.user["id"], show):
            abort(403)
        #no problems yet
        errors = []
        #save the changes when the form is submitted
        if request.method == "POST":
            errors = shows.edit_show(g.user["id"], show_id, request.form, db())
            #saved, go back to the show
            if not errors:
                flash("Show updated.")
                return redirect(url_for("show_detail", show_id=show_id))
        #fill the form with the submitted values, or the saved ones the first time
        form = request.form if request.method == "POST" else show
        #show the edit form
        return render_template("show_form.html", errors=errors, duplicate=None, form=form,
                               editing=True, show=show)

    #delete a show button
    @app.route("/shows/<int:show_id>/delete", methods=["POST"])
    @login_required
    def delete_show(show_id):
        #only the poster may delete
        if not shows.remove_show(g.user["id"], show_id, db()):
            abort(403)
        flash("Show deleted.")
        #go home
        return redirect(url_for("home"))

    #artist page
    @app.route("/artist/<path:artist>")
    def artist_page(artist):
        #upcoming shows for one artist
        return render_template("artist.html", artist=artist, shows=shows.artist_shows(artist, db()))

    #comments

    #add a comment form
    @app.route("/shows/<int:show_id>/comments", methods=["POST"])
    @login_required
    def add_comment(show_id):
        #try to save the comment
        errors = comments.add_comment(g.user["id"], show_id, request.form.get("body"), db())
        #show any problem as a message
        for error in errors:
            flash(error)
        #back to the show's comment section
        return redirect(url_for("show_detail", show_id=show_id) + "#comments")

    #delete a comment button
    @app.route("/comments/<int:comment_id>/delete", methods=["POST"])
    @login_required
    def delete_comment(comment_id):
        #load the comment
        comment = store.get_comment(comment_id, db())
        #only the writer may delete
        if comment is None or not comments.remove_comment(g.user["id"], comment_id, db()):
            abort(403)
        flash("Comment deleted.")
        #back to the show's comment section
        return redirect(url_for("show_detail", show_id=comment["show_id"]) + "#comments")

    #status

    #status page
    @app.route("/status")
    def status_page():
        #health of each module
        return render_template("status.html", results=status.check_all(db()))

    #not allowed page
    @app.errorhandler(403)
    def forbidden(e):
        #error page with a 403 code
        return render_template("error.html", message="You don't have permission to do that."), 403

    #not found page
    @app.errorhandler(404)
    def not_found(e):
        #error page with a 404 code
        return render_template("error.html", message="That page or show doesn't exist."), 404

    #the finished app
    return app


#run the app when this file is run directly
if __name__ == "__main__":
    #load sample shows on first run so there's something to see
    if store.table_counts()["shows"] == 0:
        print(f"Loaded {status.load_sample_data()} sample shows.")
    #only reachable from this computer
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", 5001)), debug=False)

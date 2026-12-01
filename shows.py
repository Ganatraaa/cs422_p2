"""
shows.py
12/1/2026
Jacob Ganatra

Music show listings: checking show details, posting, editing, and deleting
shows, and listing an artist's upcoming shows
"""

#date tools for today's date and checking formats
from datetime import date, datetime

#database functions
import data_store as store

#longest allowed length of each text field
MAX_LENGTHS = {"artist": 100, "location": 150, "description": 2000}


def today():
    """
    Returns today's date as 'YYYY-MM-DD'
    """
    #today's date as text
    return date.today().isoformat()


def clean(form):
    """
    Returns the show fields from a form with spaces trimmed
    """
    #pull each field out of the form, blank if missing
    return {field: (form.get(field) or "").strip()
            for field in ("artist", "show_date", "start_time", "location", "description")}


def validate(fields):
    """
    Returns a list of problems with a show's fields, empty if they are fine
    """
    #problems found so far
    errors = []
    #required fields
    for field, label in (("artist", "Artist"), ("show_date", "Date"),
                         ("start_time", "Start time"), ("location", "Location")):
        #flag a blank required field
        if not fields[field]:
            errors.append(f"{label} is required.")
    #text length limits
    for field, limit in MAX_LENGTHS.items():
        #flag a field that is too long
        if len(fields[field]) > limit:
            errors.append(f"{field.capitalize()} must be {limit} characters or fewer.")
    #date must be a real date
    if fields["show_date"]:
        try:
            #fails if the date isn't real or isn't YYYY-MM-DD
            datetime.strptime(fields["show_date"], "%Y-%m-%d")
        except ValueError:
            errors.append("Date must be a real date in the form YYYY-MM-DD.")
    #time must be a real time
    if fields["start_time"]:
        try:
            #fails if the time isn't real or isn't HH:MM
            datetime.strptime(fields["start_time"], "%H:%M")
        except ValueError:
            errors.append("Start time must be a real time in the form HH:MM.")
    #every problem found
    return errors


def post_show(user_id, form, allow_duplicate=False, db_path=None):
    """
    Posts a show, returns (show id, errors, duplicate); a possible duplicate is
    only posted when allow_duplicate is True
    """
    #get the trimmed fields
    fields = clean(form)
    #stop on invalid details
    errors = validate(fields)
    if errors:
        return None, errors, None
    #warn about a show with the same artist, date, and location
    duplicate = store.find_duplicate(fields["artist"], fields["show_date"], fields["location"],
                                     db_path=db_path)
    #send the duplicate back unless the user already confirmed
    if duplicate and not allow_duplicate:
        return None, [], duplicate
    #save the show
    show_id = store.create_show(user_id, fields["artist"], fields["show_date"],
                                fields["start_time"], fields["location"],
                                fields["description"], db_path)
    #new show's id, no errors, no duplicate
    return show_id, [], None


def can_change(user_id, show):
    """
    Returns True if this user posted the show and may edit or delete it
    """
    #the show exists, someone is logged in, and they posted it
    return show is not None and user_id is not None and show["user_id"] == user_id


def edit_show(user_id, show_id, form, db_path=None):
    """
    Updates a show the user posted, returns a list of errors (empty on success)
    """
    #load the show being edited
    show = store.get_show(show_id, db_path)
    #only the poster may edit
    if not can_change(user_id, show):
        return ["You can only edit shows you posted."]
    #get the trimmed fields
    fields = clean(form)
    #stop on invalid details
    errors = validate(fields)
    if errors:
        return errors
    #save the changes
    store.update_show(show_id, fields["artist"], fields["show_date"], fields["start_time"],
                      fields["location"], fields["description"], db_path)
    #no errors
    return []


def remove_show(user_id, show_id, db_path=None):
    """
    Deletes a show the user posted, returns True if it was deleted
    """
    #only the poster may delete
    if not can_change(user_id, store.get_show(show_id, db_path)):
        return False
    #delete the show and its comments
    store.delete_show(show_id, db_path)
    #deleted
    return True


def artist_shows(artist, db_path=None):
    """
    Returns an artist's upcoming shows, soonest first
    """
    #upcoming shows matching the artist's exact name
    return store.find_shows(today(), artist=artist, exact_artist=True, db_path=db_path)

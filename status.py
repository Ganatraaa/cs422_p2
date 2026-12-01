"""
status.py
12/1/2026
Jacob Ganatra

Sample data and status checks: loads realistic sample shows so the whole
system can be seen working, and reports whether each module and the
database are working (run directly: python status.py --sample)
"""

#reads command line arguments
import sys
#used to date sample shows relative to today
from datetime import date, timedelta

#the modules being checked
import accounts
import comments
import data_store as store
import search
import shows

#sample accounts, the password is in the README so graders can log in
SAMPLE_PASSWORD = "samplepass"
#usernames of the sample accounts
SAMPLE_USERS = ["sample_artist", "sample_fan", "sample_host"]

#sample shows: (days from today, poster, artist, time, location, description)
#artists and venues are made up for testing
SAMPLE_SHOWS = [
    (2, "sample_artist", "The Willamette Echoes", "20:00", "Ferry Street House, Eugene",
     "Indie rock house show. Bring a friend, all ages."),
    (3, "sample_host", "Juniper Static", "19:30", "Blue Heron Cafe, Eugene",
     "Acoustic set with a local opener."),
    (5, "sample_artist", "Moss & Mallard", "21:00", "Riverbend Basement, Springfield",
     "Folk duo touring their first EP."),
    (7, "sample_host", "The Willamette Echoes", "20:30", "Hilyard Garage, Eugene",
     "Second night, new songs."),
    (10, "sample_fan", "DJ Coastline", "22:00", "Maple Hall, Eugene",
     "Electronic night, 21+."),
    (14, "sample_host", "Juniper Static", "18:00", "Campus Green Stage, Eugene",
     "Free outdoor set."),
    (21, "sample_artist", "Slow Tide Collective", "20:00", "Ferry Street House, Eugene",
     "Jazz improv night, donations welcome."),
    (-5, "sample_host", "Past Show Band", "20:00", "Blue Heron Cafe, Eugene",
     "Already happened, should not show up in upcoming lists."),
]

#sample comments: (index into SAMPLE_SHOWS, commenter, text)
SAMPLE_COMMENTS = [
    (0, "sample_fan", "Saw them last month, great live band."),
    (0, "sample_host", "Doors open at 7:30."),
    (2, "sample_fan", "Is there parking nearby?"),
]


def load_sample_data(db_path=None):
    """
    Adds the sample accounts, shows, and comments if they aren't already there,
    returns how many shows were added
    """
    #username -> user id
    user_ids = {}
    #create or find each sample account
    for name in SAMPLE_USERS:
        #check if the account already exists
        user = store.get_user_by_name(name, db_path)
        #make the account if it doesn't
        if user is None:
            user_id, _ = accounts.register(name, SAMPLE_PASSWORD, db_path)
        #otherwise reuse its id
        else:
            user_id = user["id"]
        #remember the id
        user_ids[name] = user_id

    #skip if the sample shows were already loaded
    if store.find_shows("0000-00-00", artist="Past Show Band", exact_artist=True, db_path=db_path):
        return 0

    #ids of the new shows, in order
    show_ids = []
    #add each sample show, dated relative to today so they stay upcoming
    for days, poster, artist, time, location, description in SAMPLE_SHOWS:
        #today plus the offset
        show_date = (date.today() + timedelta(days=days)).isoformat()
        #save the show and keep its id
        show_ids.append(store.create_show(user_ids[poster], artist, show_date, time,
                                          location, description, db_path))
    #add the sample comments
    for index, commenter, text in SAMPLE_COMMENTS:
        #save the comment on its show
        store.create_comment(show_ids[index], user_ids[commenter], text, db_path)
    #number of shows added
    return len(show_ids)


def check_all(db_path=None):
    """
    Runs a quick check of each module and returns a list of (module, ok, detail)
    """
    #(module, ok, detail) for each check
    results = []

    def check(name, test):
        #run one check and record whether it worked
        try:
            #passed, keep its detail text
            results.append((name, True, test()))
        except Exception as e:
            #failed, keep the error
            results.append((name, False, f"{type(e).__name__}: {e}"))

    #database opens and has its tables
    check("Data store", lambda: ", ".join(f"{k}: {v}" for k, v in store.table_counts(db_path).items()))
    #password hashing works both ways
    check("Accounts", lambda: "password hashing OK" if accounts.check_password(
        "x" * 8, accounts.hash_password("x" * 8)) else (_ for _ in ()).throw(ValueError("hash mismatch")))
    #show validation catches a bad show
    check("Shows", lambda: f"{len(shows.validate(shows.clean({})))} validation rules active")
    #search returns upcoming shows
    check("Search", lambda: f"{len(search.upcoming(db_path))} upcoming shows")
    #comment validation rejects empty comments
    check("Comments", lambda: "empty comments rejected" if comments.add_comment(0, 0, "", db_path)
          else (_ for _ in ()).throw(ValueError("empty comment accepted")))
    #every check's result
    return results


#load sample data and print the status when run directly
if __name__ == "__main__":
    #only load samples when asked
    if "--sample" in sys.argv:
        print(f"Added {load_sample_data()} sample shows.")
    #print one line per module
    for name, ok, detail in check_all():
        print(f"{'OK  ' if ok else 'FAIL'} {name}: {detail}")

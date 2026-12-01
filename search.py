"""
search.py
12/1/2026
Jacob Ganatra

Finding upcoming shows: the full upcoming list and searches by any mix of
artist, date, and location
"""

#used to check the date format
from datetime import datetime

#database functions
import data_store as store
#today's date as YYYY-MM-DD
from shows import today


def upcoming(db_path=None):
    """
    Returns every upcoming show, soonest first
    """
    #all shows from today on
    return store.find_shows(today(), db_path=db_path)


def search(artist="", show_date="", location="", db_path=None):
    """
    Returns (matching upcoming shows, errors); artist and location match partially
    """
    #trim spaces
    artist, show_date, location = (v.strip() for v in (artist or "", show_date or "", location or ""))
    #at least one search field is needed
    if not (artist or show_date or location):
        return [], ["Enter an artist, a date, or a location to search."]
    #date must be a real date
    if show_date:
        try:
            #fails if the date isn't real or isn't YYYY-MM-DD
            datetime.strptime(show_date, "%Y-%m-%d")
        except ValueError:
            return [], ["Date must be a real date in the form YYYY-MM-DD."]
    #matching upcoming shows, no errors
    return store.find_shows(today(), artist, show_date, location, db_path=db_path), []

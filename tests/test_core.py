"""
test_core.py
12/1/2026
Jacob Ganatra

Unit tests for the data store, accounts, shows, search, comments, and status
modules, each test uses a temporary database.
Run from the project folder with: python -m unittest discover tests
"""

#used to add the project folder to the import path
import sys
#makes throwaway folders for test databases
import tempfile
#python's testing framework
import unittest
#used to make dates relative to today
from datetime import date, timedelta
#file path helper
from pathlib import Path

#lets the tests find the project's modules
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
#the modules being tested
import accounts
import comments
import data_store as store
import search
import shows
import status


def day(offset):
    """
    Returns the date offset days from today as 'YYYY-MM-DD'
    """
    #today plus the offset as text
    return (date.today() + timedelta(days=offset)).isoformat()


def show_form(artist="Test Band", offset=3, time="20:00", location="Ferry Street House", description=""):
    """
    Builds a show form like the post-a-show page sends
    """
    #the same fields the form sends
    return {"artist": artist, "show_date": day(offset), "start_time": time,
            "location": location, "description": description}


#tests for every module below the web layer
class CoreTests(unittest.TestCase):

    def setUp(self):
        """
        Makes a temporary database with two users before each test
        """
        #temporary folder for the test database
        self.tmp = tempfile.TemporaryDirectory()
        #test database inside it
        self.db = Path(self.tmp.name) / "test.db"
        #two accounts to post and comment with
        self.alice, _ = accounts.register("alice", "password1", self.db)
        self.bob, _ = accounts.register("bob", "password2", self.db)

    def tearDown(self):
        """
        Deletes the temporary database after each test
        """
        #remove the temporary folder
        self.tmp.cleanup()

    #accounts

    def test_passwords_are_hashed(self):
        """
        Passwords are never stored as plain text (FR-3)
        """
        #what was saved for alice's password
        stored = store.get_user(self.alice, self.db)["password_hash"]
        #the real password isn't in it
        self.assertNotIn("password1", stored)
        #but it still checks out
        self.assertTrue(accounts.check_password("password1", stored))

    def test_duplicate_username_rejected(self):
        """
        A taken username, in any capitalization, is rejected (FR-2)
        """
        #try to reuse alice in caps
        user_id, errors = accounts.register("ALICE", "another1", self.db)
        #no account made
        self.assertIsNone(user_id)
        #and the right message
        self.assertIn("already taken", errors[0])

    def test_bad_registration_inputs(self):
        """
        Missing or too-short inputs give errors
        """
        #blank username and password
        self.assertTrue(accounts.register("", "", self.db)[1])
        #username too short
        self.assertTrue(accounts.register("ab", "longpassword", self.db)[1])
        #password too short
        self.assertTrue(accounts.register("validname", "123", self.db)[1])

    def test_login(self):
        """
        Correct credentials log in, wrong ones don't (FR-4)
        """
        #right password logs in as alice
        self.assertEqual(accounts.login("alice", "password1", self.db)["id"], self.alice)
        #wrong password fails
        self.assertIsNone(accounts.login("alice", "wrong", self.db))
        #unknown user fails
        self.assertIsNone(accounts.login("nobody", "password1", self.db))

    #shows

    def test_post_show(self):
        """
        A valid show is saved and linked to its poster (FR-10, FR-14)
        """
        #alice posts a show
        show_id, errors, duplicate = shows.post_show(self.alice, show_form(), db_path=self.db)
        #no errors
        self.assertEqual(errors, [])
        #saved under alice's name
        self.assertEqual(store.get_show(show_id, self.db)["poster"], "alice")

    def test_invalid_show_rejected(self):
        """
        Missing fields and impossible dates or times are rejected (FR-12, FR-13)
        """
        #blank artist and location
        form = show_form(artist="", location="")
        #impossible date and time
        form["show_date"], form["start_time"] = "2026-02-30", "25:61"
        #try to post it
        show_id, errors, _ = shows.post_show(self.alice, form, db_path=self.db)
        #nothing saved
        self.assertIsNone(show_id)
        #one error for each problem
        self.assertEqual(len(errors), 4)

    def test_duplicate_show_warning(self):
        """
        A matching artist, date, and location is flagged unless confirmed (FR-19)
        """
        #alice posts the original
        shows.post_show(self.alice, show_form(), db_path=self.db)
        #bob posts the same show with different caps
        show_id, _, duplicate = shows.post_show(self.bob, show_form(artist="test band"), db_path=self.db)
        #not saved yet
        self.assertIsNone(show_id)
        #the match is reported
        self.assertIsNotNone(duplicate)
        #bob confirms and posts anyway
        show_id, _, _ = shows.post_show(self.bob, show_form(), allow_duplicate=True, db_path=self.db)
        #now it's saved
        self.assertIsNotNone(show_id)

    def test_only_poster_can_edit_or_delete(self):
        """
        Only the poster can change a show (FR-9, FR-15, FR-16)
        """
        #alice posts a show
        show_id, _, _ = shows.post_show(self.alice, show_form(), db_path=self.db)
        #bob's edit is refused
        self.assertTrue(shows.edit_show(self.bob, show_id, show_form(artist="Hacked"), self.db))
        #bob's delete is refused
        self.assertFalse(shows.remove_show(self.bob, show_id, self.db))
        #alice's edit works
        self.assertEqual(shows.edit_show(self.alice, show_id, show_form(artist="Renamed"), self.db), [])
        #and was saved
        self.assertEqual(store.get_show(show_id, self.db)["artist"], "Renamed")
        #alice's delete works
        self.assertTrue(shows.remove_show(self.alice, show_id, self.db))
        #and the show is gone
        self.assertIsNone(store.get_show(show_id, self.db))

    def test_artist_shows(self):
        """
        An artist page lists only that artist's upcoming shows, soonest first (FR-32)
        """
        #two upcoming shows for the artist
        shows.post_show(self.alice, show_form(offset=9), db_path=self.db)
        shows.post_show(self.alice, show_form(offset=2, location="Other"), db_path=self.db)
        #a different artist
        shows.post_show(self.alice, show_form(artist="Someone Else"), db_path=self.db)
        #a past show for the artist
        shows.post_show(self.alice, show_form(offset=-3, location="Past"), db_path=self.db)
        #get the artist's shows
        found = shows.artist_shows("test band", self.db)
        #only the two upcoming ones, soonest first
        self.assertEqual([s["show_date"] for s in found], [day(2), day(9)])

    #search

    def test_upcoming_is_sorted_and_excludes_past(self):
        """
        The home list is soonest first and leaves out past shows (FR-21, FR-28)
        """
        #post shows out of order, one in the past
        for offset in (5, -1, 1, 3):
            shows.post_show(self.alice, show_form(offset=offset, location=f"L{offset}"), db_path=self.db)
        #sorted with the past show left out
        self.assertEqual([s["show_date"] for s in search.upcoming(self.db)], [day(1), day(3), day(5)])

    def test_past_shows_are_kept(self):
        """
        Past shows stay in the database (FR-29)
        """
        #post a past show
        shows.post_show(self.alice, show_form(offset=-10), db_path=self.db)
        #it's still stored
        self.assertEqual(store.table_counts(self.db)["shows"], 1)

    def test_search_partial_and_combined(self):
        """
        Artist and location match partially and criteria combine (FR-22 to FR-26)
        """
        #two shows by the same artist at different places
        shows.post_show(self.alice, show_form(artist="Juniper Static", location="Blue Heron Cafe"), db_path=self.db)
        shows.post_show(self.alice, show_form(artist="Juniper Static", offset=6, location="Maple Hall"), db_path=self.db)
        #part of the artist name finds both
        self.assertEqual(len(search.search(artist="junip", db_path=self.db)[0]), 2)
        #adding a location narrows it to one
        self.assertEqual(len(search.search(artist="junip", location="heron", db_path=self.db)[0]), 1)
        #searching by date finds one
        self.assertEqual(len(search.search(show_date=day(6), db_path=self.db)[0]), 1)
        #no match gives an empty list
        self.assertEqual(search.search(artist="nobody", db_path=self.db)[0], [])

    def test_search_needs_input(self):
        """
        An empty search or bad date gives a message instead of results
        """
        #empty search gives an error
        self.assertTrue(search.search(db_path=self.db)[1])
        #bad date gives an error
        self.assertTrue(search.search(show_date="not-a-date", db_path=self.db)[1])

    #comments

    def test_comments(self):
        """
        Comments are saved in order, empty ones are rejected, and only the writer can delete (FR-35 to FR-42)
        """
        #alice posts a show
        show_id, _, _ = shows.post_show(self.alice, show_form(), db_path=self.db)
        #a blank comment is rejected
        self.assertTrue(comments.add_comment(self.bob, show_id, "   ", self.db))
        #two real comments
        comments.add_comment(self.bob, show_id, "first", self.db)
        comments.add_comment(self.alice, show_id, "second", self.db)
        #get the comments
        listed = comments.show_comments(show_id, self.db)
        #oldest first with usernames
        self.assertEqual([(c["username"], c["body"]) for c in listed], [("bob", "first"), ("alice", "second")])
        #alice can't delete bob's comment
        self.assertFalse(comments.remove_comment(self.alice, listed[0]["id"], self.db))
        #bob can
        self.assertTrue(comments.remove_comment(self.bob, listed[0]["id"], self.db))
        #one comment left
        self.assertEqual(len(comments.show_comments(show_id, self.db)), 1)

    def test_deleting_show_deletes_comments(self):
        """
        A deleted show takes its comments with it
        """
        #post a show with a comment
        show_id, _, _ = shows.post_show(self.alice, show_form(), db_path=self.db)
        comments.add_comment(self.bob, show_id, "hi", self.db)
        #delete the show
        shows.remove_show(self.alice, show_id, self.db)
        #the comment is gone too
        self.assertEqual(store.table_counts(self.db)["comments"], 0)

    #status and sample data

    def test_sample_data_and_status(self):
        """
        Sample data loads once and every module reports working
        """
        #first load adds every sample show
        self.assertEqual(status.load_sample_data(self.db), len(status.SAMPLE_SHOWS))
        #second load adds nothing
        self.assertEqual(status.load_sample_data(self.db), 0)
        #every module check passes
        self.assertTrue(all(ok for name, ok, detail in status.check_all(self.db)))


#run the tests when the file is run directly
if __name__ == "__main__":
    unittest.main()

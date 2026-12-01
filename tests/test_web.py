"""
test_web.py
12/1/2026
Jacob Ganatra

Tests for the web layer using Flask's test client, each test uses a temporary database.
Run from the project folder with: python -m unittest discover tests
"""

#used to add the project folder to the import path
import sys
#makes throwaway folders for test databases
import tempfile
#python's testing framework
import unittest
#file path helper
from pathlib import Path

#lets the tests find the project's modules
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
#sample data loader
import status
#builds the web app
from app import create_app


#tests that go through the web pages
class WebTests(unittest.TestCase):

    def setUp(self):
        """
        Makes an app with a temporary database holding the sample data
        """
        #temporary folder for the test database
        self.tmp = tempfile.TemporaryDirectory()
        #test database inside it
        db = Path(self.tmp.name) / "test.db"
        #sample shows, comments, and accounts
        status.load_sample_data(db)
        #app and a fake browser
        self.client = create_app(db, "test-key").test_client()

    def tearDown(self):
        """
        Deletes the temporary database after each test
        """
        #remove the temporary folder
        self.tmp.cleanup()

    def login(self, username="sample_artist"):
        """
        Logs in as a sample account
        """
        #submit the login form
        return self.client.post("/login", data={"username": username, "password": status.SAMPLE_PASSWORD})

    def text(self, response):
        """
        Returns a response's html as text
        """
        #page html as a string
        return response.get_data(as_text=True)

    def test_home_lists_upcoming_only(self):
        """
        The home page lists upcoming shows and hides past ones (FR-20, FR-28)
        """
        #load the home page
        page = self.text(self.client.get("/"))
        #an upcoming show is listed
        self.assertIn("The Willamette Echoes", page)
        #the past show isn't
        self.assertNotIn("Past Show Band", page)

    def test_posting_requires_login(self):
        """
        Visitors are sent to the login page (FR-6)
        """
        #open the post page while logged out
        response = self.client.get("/shows/new")
        #it redirects
        self.assertEqual(response.status_code, 302)
        #to the login page
        self.assertIn("/login", response.headers["Location"])

    def test_login_logout(self):
        """
        Logging in starts a session that logging out ends (FR-4, FR-5, FR-7)
        """
        #log in
        self.login()
        #the header shows who is logged in
        self.assertIn("Logged in as sample_artist", self.text(self.client.get("/")))
        #log out
        self.client.post("/logout")
        #nobody is logged in now
        self.assertNotIn("Logged in as", self.text(self.client.get("/")))

    def test_post_and_view_show(self):
        """
        A logged-in user can post a show and see it (FR-10, FR-17, FR-30)
        """
        #log in
        self.login()
        #post a show with html in the description
        response = self.client.post("/shows/new", follow_redirects=True, data={
            "artist": "New Band", "show_date": "2099-06-01", "start_time": "19:00",
            "location": "Test Hall", "description": "<b>bold?</b>"})
        #the show's page
        page = self.text(response)
        #it was posted
        self.assertIn("Show posted.", page)
        #user text is escaped, not run as html (NFR-12)
        self.assertIn("&lt;b&gt;bold?&lt;/b&gt;", page)

    def test_cannot_change_other_users_show(self):
        """
        Editing or deleting someone else's show is refused (FR-9, NFR-11)
        """
        #log in as someone who didn't post show 1
        self.login("sample_fan")
        #delete is refused
        self.assertEqual(self.client.post("/shows/1/delete").status_code, 403)
        #edit is refused
        self.assertEqual(self.client.get("/shows/1/edit").status_code, 403)

    def test_search_page(self):
        """
        Search shows matching results and a message when there are none (FR-22, FR-27)
        """
        #a search with matches
        self.assertIn("2 upcoming shows found", self.text(self.client.get("/search?submitted=1&artist=willamette")))
        #a search with no matches
        self.assertIn("No upcoming shows match", self.text(self.client.get("/search?submitted=1&artist=zzz")))

    def test_comment_flow(self):
        """
        A logged-in user can comment and the comment appears with their name (FR-35, FR-38)
        """
        #log in
        self.login("sample_fan")
        #post a comment and follow back to the show
        page = self.text(self.client.post("/shows/2/comments", data={"body": "See you there"}, follow_redirects=True))
        #the comment is on the page
        self.assertIn("See you there", page)

    def test_status_page(self):
        """
        The status page reports every module working
        """
        #load the status page
        page = self.text(self.client.get("/status"))
        #nothing failed
        self.assertNotIn("FAILED", page)
        #all five modules working
        self.assertEqual(page.count("Working"), 5)

    def test_missing_show(self):
        """
        An unknown show gives a 404 page
        """
        #a show id that doesn't exist
        self.assertEqual(self.client.get("/shows/9999").status_code, 404)


#run the tests when the file is run directly
if __name__ == "__main__":
    unittest.main()

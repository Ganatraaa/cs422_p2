"""
comments.py
12/1/2026
Jacob Ganatra

Comments under a show: adding them, listing them, and letting a user delete
their own comments
"""

#database functions
import data_store as store

#longest allowed comment
MAX_COMMENT = 1000


def add_comment(user_id, show_id, body, db_path=None):
    """
    Adds a comment, returns a list of errors (empty on success)
    """
    #trim spaces
    body = (body or "").strip()
    #empty comments aren't allowed
    if not body:
        return ["Comment can't be empty."]
    #length limit
    if len(body) > MAX_COMMENT:
        return [f"Comment must be {MAX_COMMENT} characters or fewer."]
    #the show must exist
    if store.get_show(show_id, db_path) is None:
        return ["That show no longer exists."]
    #save the comment
    store.create_comment(show_id, user_id, body, db_path)
    #no errors
    return []


def show_comments(show_id, db_path=None):
    """
    Returns a show's comments, oldest first
    """
    #every comment on the show
    return store.list_comments(show_id, db_path)


def remove_comment(user_id, comment_id, db_path=None):
    """
    Deletes a comment if this user wrote it, returns True if it was deleted
    """
    #load the comment
    comment = store.get_comment(comment_id, db_path)
    #only the writer may delete
    if comment is None or comment["user_id"] != user_id:
        return False
    #delete the comment
    store.delete_comment(comment_id, db_path)
    #deleted
    return True

"""
accounts.py
12/1/2026
Jacob Ganatra

Local user accounts: registering, checking passwords, and logging in, with
passwords stored as salted hashes (no outside login services)
"""

#password hashing functions
import hashlib
#safe comparison of hashes
import hmac
#random bytes for salts
import os
#used to catch a taken username
import sqlite3

#database functions
import data_store as store

#number of hashing rounds, more rounds make guessing passwords slower
ITERATIONS = 200_000
#allowed username length
MIN_USERNAME, MAX_USERNAME = 3, 30
#minimum password length
MIN_PASSWORD = 6


def hash_password(password):
    """
    Returns a salted hash of a password as 'salt$hash' in hex
    """
    #random salt so two equal passwords get different hashes
    salt = os.urandom(16)
    #slow hash of the password with the salt
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    #store the salt and hash together
    return f"{salt.hex()}${digest.hex()}"


def check_password(password, stored):
    """
    Returns True if a password matches a stored 'salt$hash'
    """
    #split the stored value into salt and hash
    salt_hex, digest_hex = stored.split("$")
    #hash the given password with the same salt
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), ITERATIONS)
    #compare in constant time
    return hmac.compare_digest(digest.hex(), digest_hex)


def validate(username, password):
    """
    Returns a list of problems with a username and password, empty if they are fine
    """
    #problems found so far
    errors = []
    #username is required
    if not username:
        errors.append("Username is required.")
    #username length
    elif not MIN_USERNAME <= len(username) <= MAX_USERNAME:
        errors.append(f"Username must be {MIN_USERNAME} to {MAX_USERNAME} characters.")
    #username characters
    elif not all(c.isalnum() or c in "_-." for c in username):
        errors.append("Username can only use letters, numbers, and _ - .")
    #password is required
    if not password:
        errors.append("Password is required.")
    #password length
    elif len(password) < MIN_PASSWORD:
        errors.append(f"Password must be at least {MIN_PASSWORD} characters.")
    #every problem found
    return errors


def register(username, password, db_path=None):
    """
    Creates an account, returns (user id, []) on success or (None, errors)
    """
    #trim spaces around the username
    username = (username or "").strip()
    #check the inputs first
    errors = validate(username, password)
    #stop if anything is wrong
    if errors:
        return None, errors
    #save the account
    try:
        #new user's id and no errors
        return store.create_user(username, hash_password(password), db_path), []
    #the username is already in use
    except sqlite3.IntegrityError:
        return None, ["That username is already taken. Please choose another."]


def login(username, password, db_path=None):
    """
    Returns the user if the username and password are correct, otherwise None
    """
    #look up the account
    user = store.get_user_by_name((username or "").strip(), db_path)
    #wrong username or password
    if user is None or not check_password(password or "", user["password_hash"]):
        return None
    #correct, return the user
    return user

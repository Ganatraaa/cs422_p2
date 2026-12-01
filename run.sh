#!/bin/sh
#run.sh
#12/1/2026
#Jacob Ganatra
#
#sets up the virtual environment on first run, then starts the Eugene Music
#Show Finder at http://127.0.0.1:5001 (stop it with Ctrl+C)

#stop on the first error
set -e
#run from the project folder
cd "$(dirname "$0")"
#create the virtual environment the first time
if [ ! -d .venv ]; then
    #make the venv
    python3 -m venv .venv
    #install flask into it
    .venv/bin/pip install -r requirements.txt
fi
#start the app
.venv/bin/python app.py

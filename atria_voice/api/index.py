# FILE: atria_voice/api/index.py  (Raju)
# What it does : On Vercel, every /api/... request comes here and is answered by the same code as on a computer (server.py),
#                with the hosted Postgres from DATABASE_URL. The voice assistant itself is not here: it needs a computer.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402


class handler(server.make_handler(None, None, 443)):  # Vercel looks for a class named handler
    pass

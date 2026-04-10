# SimpleChat

A minimal group chat app. Create a room, share the 6-letter code, and chat instantly with up to 8 people.

**Stack:** Python · Flask · SQLite · Bootstrap 5 · jQuery

---

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Download Bootstrap + jQuery locally
python download_vendor.py

# 3. Create your .env file
cp .env.example .env
# Then open .env and set a real SECRET_KEY

# 4. Initialize the database
flask --app run init-db

# 5. Run the app
python run.py
```

Visit **http://localhost:5000**

---

## How It Works

| Step | Action |
|------|--------|
| 1 | Enter a username and click **Create Room** — you get a 6-letter code |
| 2 | Share the code with others — they enter it on the home page to join |
| 3 | Everyone in the room sees messages in real time (1.5 second polling) |
| 4 | Click the room code to copy it to your clipboard |
| 5 | Click **Leave Room** when you're done |

- Max **8 members** per room
- Usernames must be unique within a room
- Rooms and messages persist in the SQLite database until the DB is deleted

---

## Running Tests

```bash
pytest
pytest -v        # verbose output
```

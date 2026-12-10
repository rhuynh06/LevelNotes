# LevelNotes

LevelNotes is a full-stack note-taking app with rich-text and task blocks, account sessions, light/dark themes, and writing progress levels.

## Features

- Register, sign in, and sign out with cookie-based sessions
- Create, rename, and delete pages
- Drag pages to reorder them, or use the up/down controls
- Add rich-text or task blocks
- Use the Tiptap editor or switch to the classic contentEditable editor
- Keep existing plain-text notes readable and editable
- Track lifetime writing progress: newly added or replaced words count, while shortening and deleting notes do not reduce the total
- Choose light or dark appearance

## Stack

- **Frontend:** React 18, Vite, Tiptap, CSS
- **Backend:** Python, Flask, Flask-SQLAlchemy
- **Database:** SQLite by default
- **Authentication:** Flask cookie sessions

## Run locally

Start the backend:

```bash
cd backend
python3 -m pip install -r requirements.txt
python3 app.py
```

In another terminal, start the frontend:

```bash
cd frontend
npm install
npm run dev
```

The frontend runs at `http://localhost:5173`; the backend runs at `http://localhost:5050`.

The deployed frontend and backend must use HTTPS and compatible credentialed CORS origins for cookie sessions.

# Frontend lint and production build
cd ../frontend
npm run lint
npm run build
```

Vite writes the production frontend into `docs/`.

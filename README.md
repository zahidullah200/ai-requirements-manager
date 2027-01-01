<img src="frontend/public/requirements-logo.svg" alt="" width="72">

# AI Requirements Generator

A web application that turns a short description of a software system into a first draft of its
requirements. A team reviews and improves the draft, and the application turns it into a system design
with diagrams and database tables. Everything can be exported as a PDF.

Built with **Django REST Framework** and **React**.

**[See the project page](https://zahidullah200.github.io/ai-requirements-manager/)** to try the quality check and see how
the app works.

![A project with its requirements under review](docs/project.png)

## Features

- **Draft with AI.** Describe a system and its users, and a language model writes an introduction, an
  overview, and about 20, 40 or 65 requirements. The layout is based on IEEE 830.
- **Bring your own AI key.** Use Claude, OpenAI (the company behind ChatGPT) or Together AI.
- **Review together.** Invite people as viewers or editors, comment on a requirement, and accept or
  reject one or many at a time.
- **System design.** Turn the requirements into use case, architecture, main flow and database diagrams,
  and see which functional requirements no use case covers.
- **Database tables.** Edit the proposed tables, columns, keys and relationships. The diagram, the
  PostgreSQL code and the Django models follow every change.
- **Quality check.** Fixed rules point out vague words, missing numbers, combined sentences, and
  dependencies that were rejected or go in a circle.
- **Linked requirements.** A requirement links to the ones it depends on. Links follow a renamed code,
  and the API refuses a link that would create a loop.
- **Versions.** Save the whole document at a milestone, see what changed since then, and download that
  version as a PDF.
- **History.** Every change is recorded with who made it, when, and the old and new values.
- **Demo mode.** Try everything without an API key, using clearly labelled sample content.

![The database diagram of a system design](docs/design.png)

| Comments | Versions |
| --- | --- |
| ![Comments on a requirement](docs/comments.png) | ![Saved versions](docs/versions.png) |

For a tour of the code and the reasons behind it, read the [guide](docs/GUIDE.md).

## Technology

| Part | Tools |
| --- | --- |
| Backend | Python, Django 5.2, Django REST Framework, token authentication, django-filter |
| Database | SQLite for local use, PostgreSQL through `DATABASE_URL` |
| AI | Anthropic, OpenAI or Together AI, with a configurable model |
| Frontend | React 19, Vite, Material UI, React Router, Formik and Yup, Axios, Mermaid, jsPDF |
| Quality | Django test suite, Vitest, Ruff, ESLint, GitHub Actions, OpenAPI documentation |

## Run it locally

You need Python 3.11 or newer and Node.js 20.19 or newer.

### On Windows

Double-click `start.bat`. The first start installs everything, which takes a few minutes. After that
it starts both servers and opens the app.

### By hand

#### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS or Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
python create_env.py            # writes .env with a new secret key
```

Then create the database and start the server:

```bash
python manage.py migrate
python manage.py seed_demo      # optional: two demo accounts that share a project
python manage.py runserver
```

#### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173> and create an account.

### Use the real AI

Demo mode is on at first and shows sample content. **For real results, use your own API key.** A
stronger model, such as the newest ones from Anthropic (Claude) or OpenAI, can write more specific
requirements and better designs than a small one.

1. Create a key with one of these services:

   | `AI_PROVIDER` | Create a key at | Setting for the key | Default model |
   | --- | --- | --- | --- |
   | `anthropic` | [platform.claude.com](https://platform.claude.com) | `ANTHROPIC_API_KEY` | `claude-opus-5-6` |
   | `openai` | [platform.openai.com](https://platform.openai.com) | `OPENAI_API_KEY` | `gpt-6.3-astra` |
   | `together` | [api.together.ai](https://api.together.ai) | `TOGETHER_API_KEY` | `deepseek-ai/DeepSeek-V4.1-Flash` |

2. Change `backend/.env`. For Claude:

   ```ini
   AI_DEMO_MODE=false
   AI_PROVIDER=anthropic
   ANTHROPIC_API_KEY=your-key
   ```

3. Restart the backend and create a new project.

Each request is paid from that API account. A ChatGPT or Claude chat subscription is separate from it.
To use another model, such as a cheaper one, set `ANTHROPIC_MODEL`, `OPENAI_MODEL` or `TOGETHER_MODEL`.

The automated tests run the official libraries against a local server that imitates these services.
Generation with a live key has not been tested yet.

The key stays on the server. The browser never receives it, and Git ignores `.env`.

## How generation works

1. The API checks the name and description, and builds a prompt. It asks for a fixed layout, lists the
   areas to cover, and forbids the vague words that the quality check looks for.
2. [`ai_client.py`](backend/api/services/ai_client.py) sends it to the chosen service. The model answers with one requirement per line, such as
   `FR-02 | Parents can view attendance. | High | FR-01`.
3. A parser reads the sections and skips headers, malformed rows and repeated requirements.
4. The project and its requirements are saved in one database transaction, so a failure never leaves
   half a document behind.

This lives in [`srs_generator.py`](backend/api/services/srs_generator.py), separate from the views
and the database, so it can be tested without calling the AI.

## How the system design works

1. The requirements that were not rejected go into a prompt that asks for actors, use cases,
   components, one main flow and tables, again with one item per line.
2. [`design.py`](backend/api/services/design.py) reads the answer and keeps only names that exist, so
   every line in a diagram has two ends and every foreign key has a table.
3. The result is saved as data. The browser draws the diagrams from it, and
   [`design_code.py`](backend/api/services/design_code.py) writes the PostgreSQL and Django code.

The tests run the generated models through Django's own checks, and create the generated tables in
PostgreSQL.

## API

Interactive documentation is at <http://127.0.0.1:8000/api/docs/> while the backend runs.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/auth/register/`, `/login/`, `/logout/` | Manage the session |
| GET | `/api/auth/me/` | The signed-in user |
| GET, POST | `/api/projects/` | List projects or create an empty one |
| POST | `/api/projects/generate/` | Create a project with AI |
| GET, PUT, PATCH, DELETE | `/api/projects/{id}/` | One project with its requirements |
| POST | `/api/projects/{id}/bulk-status/` | Accept or reject several requirements |
| GET, POST, PATCH | `/api/projects/{id}/design/` | Read or create the design, or change its tables |
| GET | `/api/projects/{id}/quality/` | Quality score and findings |
| GET | `/api/projects/{id}/activity/` | History, 20 entries per page |
| GET | `/api/projects/{id}/export/` | CSV file |
| GET, POST | `/api/projects/{id}/versions/` | Saved versions, with `/{version}/compare/` |
| GET, POST, PATCH, DELETE | `/api/projects/{id}/members/` | The team |
| GET, POST, PUT, PATCH, DELETE | `/api/requirements/` | Filter by `project`, `kind`, `status`, `priority` or `search` |
| GET, POST, DELETE | `/api/requirements/{id}/comments/` | Comments |

Send the token as `Authorization: Token <token>`.

## Tests

```bash
cd backend
python manage.py test
ruff check .

cd ../frontend
npm test
npm run lint
npm run build
```

The backend tests cover access for every role, the requests to each AI service, generation failures, parsing of AI answers, the quality
rules, dependency loops, system designs and the code made from them, versions, and the migrations that move existing data.

## Project structure

```text
backend/
  ai_rec/            Settings and root URLs
  api/               Models, serializers, permissions and migrations
    views/           One module for each group of endpoints
    services/        AI request and parser, quality rules, system design, versions, history, CSV
    tests/           API, service and migration tests
frontend/src/
  api/               Requests to the backend
  auth/              Session state
  components/        Shared interface parts
  pages/             One file per screen
  utils/             Diagrams, PDF export and formatting
```

## Known limits

- Generation runs inside the web request. A busy deployment should move it to a background worker.
- In demo mode the design is a prepared sample chosen by the project name, not an analysis.
- There is no password reset by email yet.
- The AI writes a draft. A person still has to check that the requirements and the design are right.

## License

[MIT](LICENSE)

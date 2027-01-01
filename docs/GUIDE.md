# How the code works

This guide follows one request through the application, explains the database, and gives the reasons
behind the main decisions.

## The big picture

```text
React (browser)  --JSON over HTTP-->  Django REST Framework  -->  database
                                              |
                                              +-->  Claude, OpenAI or Together AI (only the server has the key)
```

The frontend only shows data and sends requests. Every rule that matters, such as who may edit, is
checked by the backend.

## Follow one request

What happens when an editor accepts a requirement:

1. `RequirementsPanel.jsx` calls `updateRequirement`, which sends
   `PATCH /api/requirements/12/` with `{"status": "accepted"}` and the user's token.
2. `api/urls.py` sends it to `RequirementViewSet` in `api/views/requirements.py`.
3. `get_queryset` looks only in projects that the user can see. For anyone else the answer is 404, so
   they cannot even learn that the requirement exists.
4. `ProjectRolePermission` in `api/permissions.py` checks the role. A viewer gets 403.
5. `RequirementSerializer` validates the data.
6. `perform_update` saves the change and a line of history in one transaction. Either both are saved
   or neither is.

## The database

```text
User ---< Project ---< Requirement ---< Comment
  |          |              |
  |          |              +--< depends_on >-- Requirement
  |          +---< ProjectMember >--- User
  |          +---- SystemDesign
  |          +---< ProjectVersion
  |          +---< Activity
```

| Table | What one row is | Worth knowing |
| --- | --- | --- |
| `Project` | One document | The owner is a foreign key. Other people are in `ProjectMember`. |
| `ProjectMember` | One person's role in one project | A constraint allows one row per person and project. |
| `Requirement` | One requirement | `kind` is functional or non-functional. Codes are unique in a project. |
| `depends_on` | One link between two requirements | A many-to-many relationship from the table to itself. |
| `Comment` | One comment | Deleted together with its requirement. |
| `SystemDesign` | The design of one project | One to one with the project. The content is JSON because it is always read and replaced as a whole. |
| `ProjectVersion` | The document at one moment | The content is JSON, so later edits cannot change it. |
| `Activity` | One line of history | Stores the old and new values. The API has no way to edit it. |

## The services

The views stay short because the work is in `api/services/`:

| File | Job |
| --- | --- |
| `ai_client.py` | Send a prompt to Anthropic, OpenAI or Together AI and return the text |
| `srs_generator.py` | Build the prompt and turn the answer into Python objects |
| `documents.py` | Save those objects and link the ones that depend on each other |
| `design.py` | Ask for a system design, read the answer, and remove names that do not exist |
| `design_code.py` | Write the designed tables as PostgreSQL and as Django models |
| `quality.py` | Check wording and dependencies with fixed rules |
| `versions.py` | Save a version and compare it with the document as it is now |
| `history.py` | Record who changed what |
| `exports.py` | Write the CSV file |

## Design decisions

**Why one `Requirement` table instead of two?**
Functional and non-functional requirements had the same fields, so every feature had to be written
twice. With one table and a `kind` field, filters, comments and history work for both. Migration 0005
moved the existing rows.

**How do you change tables without losing data?**
With data migrations. Migration 0006 reads old text such as "FR-01" and creates a real link. Both
migrations can be undone, and `test_migrations.py` runs them with rows in the tables.

**Why is `depends_on` a relationship and not text?**
Text can name something that does not exist, and it goes wrong when a code changes. A link cannot.

**How do you find a dependency loop?**
The requirements are a graph. `reaches` in `quality.py` starts from one requirement and follows the
links. If it comes back to where it started, there is a loop. The API uses it to refuse a new link,
and the quality check uses it to find loops that the AI wrote.

**How do you stop one user from reading another user's project?**
Every query starts from `Project.objects.visible_to(user)`. The tests try each action as a stranger,
a viewer and an editor.

**How do you avoid too many queries?**
`select_related` and `prefetch_related` load related rows together, and the review counts are
calculated in the database with `annotate`. Without them, a project with 70 requirements would need
a separate query for the links of each one.

**How can it work with three AI services?**
Only `ai_client.py` knows about them. Each service has one small function that yields text, and a
dictionary connects its name to that function and its settings. This is the strategy pattern. To add a
service, write one more function. The rest of the app only calls `request_completion(prompt)`.

**How do you get better requirements from the AI?**
The prompt asks for the users and their work first, lists the areas to cover, and tells the model to
stop before it repeats itself. It also forbids the words in `VAGUE_WORDS`, which is the same list that
the quality check uses. The user chooses the amount of detail.

**How do you test AI code without paying for it?**
`test_ai_client.py` starts a small local server that answers like each service. The real libraries
talk to it, so the tests cover the request, the streamed answer and the errors. They cannot show how
good a real answer is.

**Why is the answer streamed?**
A long answer can take minutes. A connection that stays silent for that long is often closed on the
way, so the server reads the answer in pieces and joins them.

**What if the AI returns something broken?**
The parser skips lines it cannot read. If a whole list is missing, or the answer was cut off,
the user gets an error and nothing is saved. Links to codes the AI never wrote are left out.

**What if two people save a version at the same time?**
`save_version` locks the project row with `select_for_update`, so they get different numbers on
PostgreSQL. SQLite has no row locks, but the unique constraint still prevents a repeated number.

**How are the diagrams drawn?**
The AI never draws. It lists actors, components, steps and tables, and the server saves them as data.
`utils/diagrams.js` turns that data into Mermaid text, and Mermaid draws it in the browser. The diagram,
the table list, the SQL and the Django models all come from the same data, so they cannot disagree.

**How do you know that the generated code works?**
`test_design.py` runs the generated models and calls Django's `check()` on each one. On PostgreSQL it
also creates the generated tables. One test design is difficult on purpose: it has names such as
`class` and `order`, two links to the same table, and two tables that refer to each other.

**How does the app know that a design is out of date?**
It saves a hash of the codes and texts that the design was made from. If the hash of the current
requirements is different, the page shows a warning.

**Is it safe to draw text that people and the AI wrote?**
Names are escaped before they go into the Mermaid text, and Mermaid runs in strict mode, which removes
scripts. In the generated Python, quotes in a description are replaced so that they cannot end the
string.

**Where is the API key?**
In `backend/.env`, which Git ignores. The server reads it and calls the AI, so it is never sent to the
browser.

**What comes next?**
Run both kinds of generation in a background worker such as Celery, because it can take minutes and holds a web
request open. Then add password reset by email.

## Explore the code

1. Run `python manage.py seed_demo` and sign in as both demo users in two browsers.
2. Open `/api/docs/` and call an endpoint by hand.
3. Add a word to `VAGUE_WORDS` in `quality.py`, and write a test for it.
4. Put `breakpoint()` in `perform_update` and accept a requirement.

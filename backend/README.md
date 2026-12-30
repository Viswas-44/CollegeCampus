# Events API

Flask API backed by Supabase, ready to deploy as a Render web service.

## Deploy on Render

Create a **Web Service** from this folder (or upload this folder as the service repository root).

- Runtime: **Python 3**
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn --bind 0.0.0.0:$PORT app:app`

Add these environment variables in the Render service settings:

- `SUPABASE_URL`: your Supabase project URL
- `SUPABASE_PUBLISHABLE_KEY`: your Supabase publishable key

Do not upload `.env` or put secret keys in source control. The included `.gitignore` excludes `.env` and local virtual environments.

After deployment, visit `/` on the service URL. A healthy service responds with:

```json
{"message":"Events API is running"}
```

## Local run

Install dependencies with `pip install -r requirements.txt`, set the two environment variables above (or create a local `.env`), then run `python app.py`.

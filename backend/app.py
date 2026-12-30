import os

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from postgrest import APIError
from supabase import Client, create_client

load_dotenv()

app = Flask(__name__)

supabase_url = os.environ.get("SUPABASE_URL")
supabase_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY")
supabase: Client | None = (
    create_client(supabase_url, supabase_key)
    if supabase_url and supabase_key
    else None
)


@app.after_request
def add_cors_headers(response):
    """Allow browser clients from any origin to call this API."""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


@app.route("/api/<path:_path>", methods=["OPTIONS"])
def cors_preflight(_path):
    return ("", 204)


def database():
    if supabase is None:
        return None, (jsonify({"error": "Supabase is not configured"}), 500)
    return supabase, None


def database_error(error: APIError):
    return jsonify({"error": error.message}), 500


@app.get("/")
def index():
    return jsonify({"message": "Events API is running"})


@app.get("/api/events")
def list_events():
    client, error = database()
    if error:
        return error
    try:
        response = client.table("events").select("*").execute()
        return jsonify(response.data)
    except APIError as exc:
        return database_error(exc)


@app.get("/api/events/<event_id>")
def get_event(event_id):
    client, error = database()
    if error:
        return error
    try:
        response = (
            client.table("events")
            .select("*")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )
        if response.data is None:
            return jsonify({"error": "Event not found"}), 404
        return jsonify(response.data)
    except APIError as exc:
        return database_error(exc)


@app.post("/api/registrations")
def create_registration():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    user_id = payload.get("user_id")
    event_id = payload.get("event_id")
    if not user_id or not event_id:
        return jsonify({"error": "user_id and event_id are required"}), 400

    client, error = database()
    if error:
        return error
    try:
        existing = (
            client.table("registration")
            .select("id")
            .eq("user_id", user_id)
            .eq("event_id", event_id)
            .limit(1)
            .execute()
        )
        if existing.data:
            return jsonify({"error": "User is already registered for this event"}), 409

        inserted = (
            client.table("registration")
            .insert({"user_id": user_id, "event_id": event_id})
            .execute()
        )
        registration = inserted.data[0] if inserted.data else {
            "user_id": user_id,
            "event_id": event_id,
        }
        return jsonify(registration), 201
    except APIError as exc:
        # A uniqueness constraint may catch a duplicate submitted concurrently.
        if getattr(exc, "code", None) == "23505":
            return jsonify({"error": "User is already registered for this event"}), 409
        return database_error(exc)


@app.get("/api/me/registrations")
def current_user_registrations():
    # With authentication disabled there is no session identity to infer.
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "user_id query parameter is required"}), 400

    client, error = database()
    if error:
        return error
    try:
        response = (
            client.table("registration")
            .select("*, events(*)")
            .eq("user_id", user_id)
            .execute()
        )
        return jsonify(response.data)
    except APIError as exc:
        return database_error(exc)


@app.get("/api/events/<event_id>/registrations")
def event_registrations(event_id):
    client, error = database()
    if error:
        return error
    try:
        response = (
            client.table("registration")
            .select("*, users(id, email, role)")
            .eq("event_id", event_id)
            .execute()
        )
        return jsonify(response.data)
    except APIError as exc:
        return database_error(exc)


if __name__ == "__main__":
    app.run(debug=True)

import os
import sys

from flask import Flask, jsonify, render_template, request, send_from_directory


CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(CURRENT_DIR)
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from logic.analytics import get_summary, log_event
from api.runtime import ensure_session_started, flow_manager
from logic.greeting_handler import is_greeting
from logic.language_identifier import LanguageIdentifier
from logic.language_manager import LanguageManager


app = Flask(
    __name__,
    template_folder=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "templates"
    ),
    static_folder=None,
)

from api.whatsapp import whatsapp_bp

app.register_blueprint(whatsapp_bp)

language_identifier = None


def language_identification_enabled() -> bool:
    return os.environ.get("WASHWIKI_LANG_ID_ENABLED", "false").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def get_language_identifier() -> LanguageIdentifier:
    global language_identifier
    if language_identifier is None:
        language_identifier = LanguageIdentifier.from_environment()
    return language_identifier


@app.post("/message")
def message():
    payload = request.get_json(silent=True) or {}
    session_id = payload.get("session_id")
    user_message = payload.get("user_message")

    if not session_id:
        return jsonify({"error": "session_id is required"}), 400

    if not isinstance(user_message, str) or not user_message.strip():
        return jsonify({"error": "user_message is required"}), 400

    user_message = user_message.strip()

    ensure_session_started(session_id)

    awaiting_follow_up = flow_manager.is_awaiting_follow_up(session_id)
    fm_response = flow_manager.process_message(session_id, user_message)
    intent_id = fm_response.get("intent_id")
    is_fallback = fm_response.get("is_fallback", False)
    is_escalation = fm_response.get("is_escalation", False)

    if intent_id is not None:
        log_event(
            "intent_matched",
            session_id,
            intent_id=intent_id,
            language=fm_response.get("language"),
        )
    if is_fallback is True:
        log_event("intent_not_matched", session_id)
    if is_escalation is True:
        log_event("escalation_triggered", session_id)
    if fm_response.get("is_ai") is True:
        log_event("intent_not_matched", session_id)
        log_event("ai_response", session_id, language=fm_response.get("language"))

    response_dict = {
        "response_text": fm_response.get("short"),
        "steps": fm_response.get("steps"),
        "warning": fm_response.get("warning"),
        "follow_up": fm_response.get("follow_up"),
        "language": fm_response.get("language"),
        "intent_id": intent_id,
        "is_fallback": is_fallback,
        "is_escalation": is_escalation,
        "is_ai": fm_response.get("is_ai", False),
        "is_disambiguation": fm_response.get("is_disambiguation", False),
        "topic_menu": fm_response.get("topic_menu"),
    }

    if language_identification_enabled():
        response_dict["language_suggestion"] = None

        if (
            not is_escalation
            and not is_greeting(user_message)
            and not fm_response.get("is_disambiguation", False)
            and not awaiting_follow_up
            and LanguageManager().detect_language_switch(user_message) is None
            and not flow_manager.language_suggestion_is_declined(session_id)
        ):
            try:
                prediction = get_language_identifier().predict(user_message)
                predicted_language = prediction.get("language")
                current_language = fm_response.get("language")
                if (
                    prediction.get("status") in ("shona", "en")
                    and predicted_language in ("shona", "en")
                    and predicted_language != current_language
                ):
                    if predicted_language == "en":
                        suggestion_message = (
                            "This message may be in English. Switch the chat to English?"
                        )
                    else:
                        suggestion_message = (
                            "Mumharidzo iyi panogona kunge paine chiShona. "
                            "Chinja hurukuro kuti ive muShona?"
                        )
                    response_dict["language_suggestion"] = {
                        "language": predicted_language,
                        "message": suggestion_message,
                    }
            except Exception:
                response_dict["language_suggestion"] = None

    return jsonify(response_dict)


@app.post("/language-selection")
def language_selection():
    payload = request.get_json(silent=True) or {}
    session_id = payload.get("session_id")
    language = payload.get("language")
    action = payload.get("action")

    if not session_id:
        return jsonify({"error": "session_id is required"}), 400
    if language not in ("shona", "en"):
        return jsonify({"error": "language must be 'shona' or 'en'"}), 400
    if action not in ("accept", "decline"):
        return jsonify({"error": "action must be 'accept' or 'decline'"}), 400

    if action == "accept":
        flow_manager.accept_language_suggestion(session_id, language)
        log_event("language_selected", session_id, language=language)
    else:
        flow_manager.decline_language_suggestion(session_id)

    return jsonify(
        {
            "status": "ok",
            "language": (
                language if action == "accept"
                else flow_manager._lang_manager.get_language(session_id)
            ),
        }
    )


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/favicon.ico")
def favicon():
    return send_from_directory(
        os.path.join(REPO_ROOT, "public"),
        "favicon.svg",
        mimetype="image/svg+xml",
    )


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/analytics")
def analytics():
    return jsonify(get_summary())


@app.post("/reload")
def reload_content():
    flow_manager.reload()
    return jsonify({"status": "reloaded"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

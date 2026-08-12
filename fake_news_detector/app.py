"""
app.py
------
Main Flask application for the AI-powered Fake News Detector.
"""

from __future__ import annotations

import json
import logging
import os
import secrets
import smtplib
from email.mime.text import MIMEText
from logging.handlers import RotatingFileHandler
from typing import Any

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

from detector import detector


# ============================================================
# PATHS / ENVIRONMENT
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load .env when running locally.
# On deployment platforms, environment variables are used.
load_dotenv(os.path.join(BASE_DIR, ".env"))


# ============================================================
# FLASK APP
# ============================================================

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    secrets.token_hex(32),
)

app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


# ============================================================
# CONSTANTS
# ============================================================

MIN_ARTICLE_CHARS = 30
MAX_ARTICLE_CHARS = 20_000


# ============================================================
# LOGGING
# ============================================================

LOG_DIR = os.path.join(BASE_DIR, "logs")

try:
    os.makedirs(LOG_DIR, exist_ok=True)
except Exception:
    pass

log_file = os.path.join(LOG_DIR, "app.log")

try:
    log_handler = RotatingFileHandler(
        log_file,
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )

    log_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s"
        )
    )

    if not app.logger.handlers:
        app.logger.addHandler(log_handler)

except Exception:
    # Some serverless environments may not allow file logging.
    pass

app.logger.setLevel(logging.INFO)


# ============================================================
# SAMPLE ARTICLES
# ============================================================

SAMPLE_FAKE = (
    "SHOCKING: Scientists CONFIRM that drinking this one common kitchen "
    "ingredient before bed melts fat overnight! Doctors are FURIOUS because "
    "this discovery threatens a trillion-dollar industry. Big Pharma doesn't "
    "want you to see this video before it gets BANNED. Thousands of people "
    "have already tried it and the results are unbelievable. Click the link "
    "now before the government shuts this down for good. Share this with "
    "everyone you love before it's too late!"
)

SAMPLE_REAL = (
    "The city council voted on Tuesday to approve a new budget allocation "
    "for public transportation upgrades, according to meeting minutes "
    "released by the clerk's office. The plan, which passed by a 6-3 vote, "
    "will fund the replacement of aging buses over the next three years and "
    "was developed in consultation with transit officials and community "
    "representatives. Officials said the upgrades are expected to reduce "
    "maintenance costs and improve service reliability, with the first phase "
    "of implementation scheduled to begin early next year."
)


# ============================================================
# CSRF
# ============================================================

def get_csrf_token() -> str:
    """Create or return the current session CSRF token."""

    token = session.get("csrf_token")

    if not token:
        token = secrets.token_hex(32)
        session["csrf_token"] = token

    return token


def validate_csrf(token: str | None) -> bool:
    """Validate a CSRF token."""

    expected = session.get("csrf_token")

    if not token or not expected:
        return False

    try:
        return secrets.compare_digest(token, expected)
    except TypeError:
        return False


# ============================================================
# INPUT CLEANING
# ============================================================

def sanitize_input(text: Any) -> str:
    """
    Convert input into a safe string.

    Prevents None and invalid values from reaching the ML detector.
    """

    if text is None:
        return ""

    if not isinstance(text, str):
        text = str(text)

    text = text.replace("\x00", "")

    text = "".join(
        character
        for character in text
        if character.isprintable()
        or character in "\n\t "
    )

    return text.strip()


# ============================================================
# TEMPLATE GLOBALS
# ============================================================

@app.context_processor
def inject_globals():
    """Make common variables available to all templates."""

    try:
        model_ready = detector.is_ready()

    except Exception as error:
        app.logger.exception(
            "Detector readiness check failed: %s",
            error,
        )

        model_ready = False

    return {
        "csrf_token": get_csrf_token(),
        "model_ready": model_ready,
    }


# ============================================================
# HOME
# ============================================================

@app.route("/")
def index():
    return render_template(
        "index.html",
        page="home",
    )


# ============================================================
# DETECTOR PAGE
# ============================================================

@app.route("/detector")
def detector_page():
    return render_template(
        "index.html",
        page="detector",
    )


# ============================================================
# ABOUT
# ============================================================

@app.route("/about")
def about():
    return render_template(
        "about.html",
        page="about",
    )


# ============================================================
# MODEL INFORMATION
# ============================================================

@app.route("/model-info")
def model_info():
    metrics = {}

    metrics_path = os.path.join(
        BASE_DIR,
        "model",
        "metrics.json",
    )

    if os.path.exists(metrics_path):
        try:
            with open(
                metrics_path,
                "r",
                encoding="utf-8",
            ) as file:
                metrics = json.load(file)

        except Exception as error:
            app.logger.exception(
                "Unable to load metrics.json: %s",
                error,
            )

    return render_template(
        "model.html",
        page="model",
        metrics=metrics,
    )


# ============================================================
# CONTACT PAGE
# ============================================================

@app.route("/contact", methods=["GET", "POST"])
def contact():

    # --------------------------------------------------------
    # GET
    # --------------------------------------------------------

    if request.method == "GET":
        return render_template(
            "contact.html",
            page="contact",
        )

    # --------------------------------------------------------
    # CSRF
    # --------------------------------------------------------

    csrf_token = request.form.get("csrf_token")

    if not validate_csrf(csrf_token):
        return render_template(
            "contact.html",
            page="contact",
            error=(
                "Invalid or expired security token. "
                "Please refresh the page and try again."
            ),
        ), 403

    # --------------------------------------------------------
    # FORM DATA
    # --------------------------------------------------------

    name = sanitize_input(
        request.form.get("name")
    )

    email = sanitize_input(
        request.form.get("email")
    )

    subject = sanitize_input(
        request.form.get("subject")
    )

    message = sanitize_input(
        request.form.get("message")
    )

    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    if not name or not email or not message:
        return render_template(
            "contact.html",
            page="contact",
            error="Please fill in all required fields.",
        )

    if len(message) < 10:
        return render_template(
            "contact.html",
            page="contact",
            error="Message must be at least 10 characters long.",
        )

    # --------------------------------------------------------
    # EMAIL CONFIGURATION
    # --------------------------------------------------------

    sender_email = os.environ.get("MAIL_USERNAME")
    app_password = os.environ.get("MAIL_PASSWORD")

    if not sender_email or not app_password:

        app.logger.error(
            "MAIL_USERNAME or MAIL_PASSWORD is missing."
        )

        return render_template(
            "contact.html",
            page="contact",
            error=(
                "Email service is not configured. "
                "Please check your environment variables."
            ),
        )

    # --------------------------------------------------------
    # EMAIL BODY
    # --------------------------------------------------------

    body = (
        f"Name: {name}\n\n"
        f"Email: {email}\n\n"
        f"Subject: {subject}\n\n"
        f"Message:\n{message}"
    )

    msg = MIMEText(
        body,
        "plain",
        "utf-8",
    )

    msg["Subject"] = (
        f"Fake News Detector Contact - {subject}"
        if subject
        else "Fake News Detector Contact"
    )

    msg["From"] = sender_email
    msg["To"] = sender_email
    msg["Reply-To"] = email

    server = None

    # --------------------------------------------------------
    # SEND EMAIL
    # --------------------------------------------------------

    try:

        server = smtplib.SMTP(
            "smtp.gmail.com",
            587,
            timeout=20,
        )

        server.ehlo()
        server.starttls()
        server.ehlo()

        server.login(
            sender_email,
            app_password,
        )

        server.send_message(msg)

        app.logger.info(
            "Contact message sent successfully from %s",
            email,
        )

        return render_template(
            "contact.html",
            page="contact",
            success="Message sent successfully.",
        )

    except smtplib.SMTPAuthenticationError:

        app.logger.exception(
            "Gmail authentication failed."
        )

        return render_template(
            "contact.html",
            page="contact",
            error=(
                "Gmail authentication failed. "
                "Please check your Google App Password."
            ),
        )

    except Exception as error:

        app.logger.exception(
            "Failed to send contact email."
        )

        return render_template(
            "contact.html",
            page="contact",
            error="Unable to send message. Please try again later.",
        )

    finally:

        if server is not None:
            try:
                server.quit()
            except Exception:
                pass


# ============================================================
# API DOCUMENTATION
# ============================================================

@app.route("/api/docs")
def api_docs():
    return render_template(
        "api_docs.html",
        page="api-docs",
    )


# ============================================================
# PREDICTION API
# ============================================================

@app.route("/api/predict", methods=["POST"])
def api_predict():

    try:

        # ----------------------------------------------------
        # JSON
        # ----------------------------------------------------

        payload = request.get_json(
            silent=True
        )

        if not isinstance(payload, dict):

            return jsonify({
                "success": False,
                "error": "Invalid JSON request.",
            }), 400

        # ----------------------------------------------------
        # CSRF
        # ----------------------------------------------------

        token = (
            payload.get("csrf_token")
            or request.headers.get("X-CSRF-Token")
        )

        # Only validate if a token was supplied.
        # This keeps external API usage possible.
        if token and not validate_csrf(token):

            return jsonify({
                "success": False,
                "error": "Invalid CSRF token.",
            }), 403

        # ----------------------------------------------------
        # ARTICLE
        # ----------------------------------------------------

        text = sanitize_input(
            payload.get("text")
        )

        # ----------------------------------------------------
        # LENGTH VALIDATION
        # ----------------------------------------------------

        if len(text) < MIN_ARTICLE_CHARS:

            return jsonify({
                "success": False,
                "error": (
                    f"Article text must be at least "
                    f"{MIN_ARTICLE_CHARS} characters long."
                ),
            }), 400

        if len(text) > MAX_ARTICLE_CHARS:

            return jsonify({
                "success": False,
                "error": (
                    f"Article text must not exceed "
                    f"{MAX_ARTICLE_CHARS} characters."
                ),
            }), 400

        # ----------------------------------------------------
        # MODEL CHECK
        # ----------------------------------------------------

        if not detector.is_ready():

            app.logger.error(
                "Prediction requested but detector is not ready."
            )

            return jsonify({
                "success": False,
                "error": (
                    "The AI model is not ready. "
                    "Please train or load the model first."
                ),
            }), 503

        # ----------------------------------------------------
        # PREDICTION
        # ----------------------------------------------------

        result = detector.predict(text)

        if result is None:

            app.logger.error(
                "detector.predict() returned None."
            )

            return jsonify({
                "success": False,
                "error": "The detector did not return a prediction.",
            }), 500

        if not isinstance(result, dict):

            app.logger.error(
                "Unexpected detector result type: %s",
                type(result).__name__,
            )

            return jsonify({
                "success": False,
                "error": "Invalid prediction result returned by model.",
            }), 500

        # ----------------------------------------------------
        # RESULT
        # ----------------------------------------------------

        label = result.get("label")

        confidence = result.get(
            "confidence",
            0,
        )

        if label is None:

            app.logger.error(
                "Prediction result has no label: %s",
                result,
            )

            return jsonify({
                "success": False,
                "error": "Prediction label is missing.",
            }), 500

        response_data = {
            "label": label,
            "confidence": confidence,
        }

        # Keep additional detector fields.
        for key, value in result.items():

            if key not in response_data:
                response_data[key] = value

        app.logger.info(
            "Prediction made: label=%s confidence=%s",
            label,
            confidence,
        )

        return jsonify({
            "success": True,
            "data": response_data,
        }), 200

    # --------------------------------------------------------
    # MODEL ERROR
    # --------------------------------------------------------

    except RuntimeError as error:

        app.logger.exception(
            "Model runtime error: %s",
            error,
        )

        return jsonify({
            "success": False,
            "error": str(error),
        }), 503

    # --------------------------------------------------------
    # VALUE ERROR
    # --------------------------------------------------------

    except ValueError as error:

        app.logger.exception(
            "Prediction value error: %s",
            error,
        )

        return jsonify({
            "success": False,
            "error": str(error),
        }), 400

    # --------------------------------------------------------
    # UNEXPECTED ERROR
    # --------------------------------------------------------

    except Exception as error:

        app.logger.exception(
            "Unexpected prediction error: %s",
            error,
        )

        return jsonify({
            "success": False,
            "error": (
                "An unexpected error occurred. "
                "Please try again."
            ),
        }), 500


# ============================================================
# SAMPLE ARTICLE API
# ============================================================

@app.route("/api/sample/<kind>")
def api_sample(kind: str):

    kind = kind.lower().strip()

    if kind == "fake":

        return jsonify({
            "success": True,
            "text": SAMPLE_FAKE,
        })

    if kind == "real":

        return jsonify({
            "success": True,
            "text": SAMPLE_REAL,
        })

    return jsonify({
        "success": False,
        "error": (
            "Invalid sample type. "
            "Use 'fake' or 'real'."
        ),
    }), 400


# ============================================================
# CSRF TOKEN API
# ============================================================

@app.route("/api/csrf-token")
def api_csrf_token():

    return jsonify({
        "success": True,
        "csrf_token": get_csrf_token(),
    })


# ============================================================
# HEALTH CHECK
# ============================================================

@app.route("/api/health")
def health():

    try:
        ready = detector.is_ready()

    except Exception as error:

        app.logger.exception(
            "Health check detector error: %s",
            error,
        )

        ready = False

    return jsonify({
        "success": True,
        "status": "ok",
        "model_ready": ready,
    })


# ============================================================
# 404 ERROR
# ============================================================

@app.errorhandler(404)
def not_found(_error):

    return render_template(
        "404.html",
        message="The page you're looking for does not exist.",
    ), 404


# ============================================================
# 413 ERROR
# ============================================================

@app.errorhandler(413)
def too_large(_error):

    return jsonify({
        "success": False,
        "error": "Request payload too large.",
    }), 413


# ============================================================
# 500 ERROR
# ============================================================

@app.errorhandler(500)
def server_error(error):

    app.logger.exception(
        "Internal server error: %s",
        error,
    )

    return render_template(
        "404.html",
        message=(
            "Internal server error. "
            "Please try again later."
        ),
    ), 500


# ============================================================
# SECURITY HEADERS
# ============================================================

@app.after_request
def set_security_headers(response):

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "SAMEORIGIN"

    response.headers["Referrer-Policy"] = (
        "strict-origin-when-cross-origin"
    )

    return response


# ============================================================
# START FLASK
# ============================================================

if __name__ == "__main__":

    debug_mode = (
        os.environ
        .get("FLASK_DEBUG", "false")
        .lower()
        == "true"
    )

    port = int(
        os.environ.get(
            "PORT",
            5000,
        )
    )

    print()
    print("=" * 60)
    print("             FAKE NEWS DETECTOR")
    print("=" * 60)

    try:

        print(
            "Detector ready:",
            detector.is_ready(),
        )

    except Exception as error:

        print(
            "Detector check failed:",
            error,
        )

    print(
        f"Server: http://127.0.0.1:{port}"
    )

    print("=" * 60)
    print()

    app.run(
        host="0.0.0.0",
        port=port,
        debug=debug_mode,
    )
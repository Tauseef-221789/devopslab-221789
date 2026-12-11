import csv
import os

from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": [
    "http://localhost:4200",
    "http://127.0.0.1:4200",
]}})

RESULTS_FILE = os.path.join(os.path.dirname(__file__), "flight_delay_results.csv")


def load_results():
    with open(RESULTS_FILE, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    numeric_fields = (
        "train_rows", "cv_accuracy", "cv_accuracy_std", "cv_f1_macro", "cv_mcc",
        "cv_roc_auc", "test_accuracy", "test_precision_macro", "test_recall_macro",
        "test_f1_macro", "test_f1_weighted", "test_mcc", "test_roc_auc", "seconds"
    )
    for row in rows:
        for field in numeric_fields:
            row[field] = float(row[field])
        row["train_rows"] = int(row["train_rows"])
    return rows


@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to the Flight Delay Benchmark API!",
        "status": "success"
    })


@app.route("/api/health")
def health():
    return jsonify({
        "message": "Flask backend is healthy",
        "status": "success",
        "source": "CSV benchmark results"
    })


@app.route("/api/results")
def results():
    rows = load_results()
    setting = request.args.get("setting", "paper_style")
    model = request.args.get("model")

    filtered = [row for row in rows if row["Setting"] == setting]
    if model:
        filtered = [row for row in filtered if row["Model"].lower() == model.lower()]

    if not filtered:
        return jsonify({"status": "error", "message": "No benchmark rows match the requested filters."}), 404

    best = max(filtered, key=lambda row: row["test_accuracy"])
    average_accuracy = sum(row["test_accuracy"] for row in filtered) / len(filtered)

    return jsonify({
        "status": "success",
        "source": "backend/flight_delay_results.csv",
        "setting": setting,
        "count": len(filtered),
        "average_test_accuracy": round(average_accuracy, 4),
        "best": best,
        "results": filtered,
    })


@app.route("/api/summary")
def summary():
    rows = load_results()
    paper_rows = [row for row in rows if row["Setting"] == "paper_style"]
    pre_departure_rows = [row for row in rows if row["Setting"] == "pre_departure"]
    best_paper = max(paper_rows, key=lambda row: row["test_accuracy"])
    best_pre_departure = max(pre_departure_rows, key=lambda row: row["test_accuracy"])

    return jsonify({
        "status": "success",
        "source": "backend/flight_delay_results.csv",
        "experiment_count": len(rows),
        "paper_style_count": len(paper_rows),
        "pre_departure_count": len(pre_departure_rows),
        "best_paper": best_paper,
        "best_pre_departure": best_pre_departure,
        "published_comparison": {
            "accuracy": 0.90,
            "f1_macro": 0.90,
            "mcc": 0.73,
            "roc_auc": 0.87,
        },
    })


@app.route("/api/model-status")
def model_status():
    return jsonify({
        "status": "success",
        "stage_1_delay_classifier": "not_available",
        "stage_2_duration_regressor": "not_available",
        "explainable_ai": "not_available",
        "message": "A raw flight training dataset and trained model artifacts are required. No prediction is produced without them."
    })


@app.route("/api/predict/staged", methods=["POST"])
def staged_prediction():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"status": "error", "message": "Request body must be valid JSON."}), 400

    required = ("scheduled_hour", "distance_miles", "carrier", "origin", "destination")
    missing = [field for field in required if field not in payload or payload[field] in (None, "")]
    if missing:
        return jsonify({
            "status": "error",
            "message": "Missing required fields.",
            "missing_fields": missing
        }), 400

    try:
        scheduled_hour = float(payload["scheduled_hour"])
        distance_miles = float(payload["distance_miles"])
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "scheduled_hour and distance_miles must be numeric."}), 400

    if not 0 <= scheduled_hour <= 23:
        return jsonify({"status": "error", "message": "scheduled_hour must be between 0 and 23."}), 400
    if distance_miles <= 0:
        return jsonify({"status": "error", "message": "distance_miles must be greater than zero."}), 400

    return jsonify({
        "status": "unavailable",
        "message": "Two-stage prediction is not available because no trained classifier, duration regressor, or explanation artifact is installed.",
        "required_artifacts": [
            "stage1_delay_classifier.joblib",
            "stage2_duration_regressor.joblib",
            "stage2_feature_metadata.json"
        ]
    }), 503


@app.route("/api/hello")
def hello():
    return jsonify({
        "message": "Hello from Flask Backend!",
        "status": "success"
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)

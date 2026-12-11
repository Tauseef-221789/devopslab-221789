from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": ["http://localhost:4200", "http://127.0.0.1:4200"]}})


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
        "status": "success"
    })


@app.route("/api/hello")
def hello():
    return jsonify({
        "message": "Hello from Flask Backend!",
        "status": "success"
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)

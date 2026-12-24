from flask import Flask, jsonify, request, render_template
from datetime import datetime
import random

app = Flask(__name__)

# Demo data: 15 computers arranged in 3 rows.
# IMPORTANT: this is in-memory demo data. Vercel Functions can run on
# different instances, so use a persistent database for reliable shared state.
lab_assets = {}
statuses = ["active", "inactive", "maintenance", "broken"]

def initialize_lab():
    global lab_assets
    lab_assets = {}
    initial_statuses = [
        "active", "inactive", "active", "maintenance", "broken",
        "inactive", "active", "inactive", "active", "maintenance",
        "active", "inactive", "broken", "active", "inactive",
    ]
    for row in range(3):
        for col in range(5):
            number = row * 5 + col + 1
            comp_id = f"comp_{chr(65 + row)}{col + 1}"
            lab_assets[comp_id] = {
                "id": comp_id,
                "type": "desktop",
                "position": {"x": (col - 2) * 6, "y": 0, "z": (row - 1) * 7},
                "status": initial_statuses[number - 1],
                "last_updated": datetime.now().strftime("%H:%M:%S"),
            }

initialize_lab()

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/api/health")
def health():
    return jsonify({"ok": True, "service": "Computer Lab Digital Twin"})

@app.get("/api/lab_data")
def get_lab_data():
    return jsonify(lab_assets)

@app.post("/api/update_computer_status")
def update_computer_status():
    data = request.get_json(silent=True) or {}
    comp_id = data.get("compId")
    new_status = data.get("newStatus")

    if comp_id not in lab_assets:
        return jsonify({"success": False, "message": "Computer not found"}), 404
    if new_status not in statuses:
        return jsonify({"success": False, "message": "Invalid status"}), 400

    lab_assets[comp_id]["status"] = new_status
    lab_assets[comp_id]["last_updated"] = datetime.now().strftime("%H:%M:%S")
    return jsonify({
        "success": True,
        "message": f"{comp_id} status changed to {new_status}",
        "computer": lab_assets[comp_id],
    })

@app.post("/api/lab/refresh")
def refresh_lab():
    # Simulated telemetry only; it does not read real computers on a LAN.
    for computer in lab_assets.values():
        computer["cpu"] = random.randint(5, 95)
        computer["ram"] = random.randint(10, 95)
        computer["last_updated"] = datetime.now().strftime("%H:%M:%S")
    return jsonify({"success": True, "computers": lab_assets})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

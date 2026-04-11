import time
from flask import Flask, jsonify, render_template, Response
from event_engine import GLOBAL_ALERTS, GLOBAL_STATS, GLOBAL_FRAMES, GLOBAL_FIRE_STATES

app = Flask(__name__)

@app.route('/')
def dashboard():
    return render_template('index.html')

@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    return jsonify(GLOBAL_ALERTS)

@app.route('/api/stats', methods=['GET'])
def get_stats():
    return jsonify(GLOBAL_STATS)

@app.route('/fire', methods=['GET'])
def get_fire_status():
    """Real-time endpoint returning the active fire state across cameras."""
    # Find active fire in any camera
    for cam_id, state in GLOBAL_FIRE_STATES.items():
        if state.get("event") == "fire":
            # Strip private keys before returning to Agent
            clean_state = {k: v for k, v in state.items() if not k.startswith('_')}
            return jsonify(clean_state)
    
    # If no fire currently detected
    return jsonify({"event": "none"})

@app.route('/openapi.json', methods=['GET'])
def get_openapi():
    """Returns an OpenAPI 3.0 specification for the agent"""
    spec = {
        "openapi": "3.0.0",
        "info": {
            "title": "Enterprise Safety Intelligence API",
            "version": "1.0.0",
            "description": "API for AI agents to retrieve live safety stats and alerts."
        },
        "paths": {
            "/api/alerts": {
                "get": {
                    "summary": "Get latest safety alerts",
                    "operationId": "getAlerts",
                    "responses": {
                        "200": {"description": "List of recent alerts"}
                    }
                }
            },
            "/api/stats": {
                "get": {
                    "summary": "Get global safety statistics",
                    "operationId": "getStats",
                    "responses": {
                        "200": {"description": "Current KPIs and stats"}
                    }
                }
            }
        }
    }
    return jsonify(spec)

def generate_frames(camera_id):
    """
    Generator yielding jpeg encoded frames for standard stream logic.
    """
    while True:
        frame = GLOBAL_FRAMES.get(camera_id)
        if frame is None:
            time.sleep(0.1)
            continue
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        # Limiting rate ensures it doesn't overload older browsers
        time.sleep(0.03)

@app.route('/video_feed/<camera_id>')
def video_feed(camera_id):
    return Response(generate_frames(camera_id),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

def run_flask_app(host, port):
    app.run(host=host, port=port, debug=False, use_reloader=False)

if __name__ == '__main__':
    from config import AppConfig
    run_flask_app(AppConfig.FLASK_HOST, AppConfig.FLASK_PORT)

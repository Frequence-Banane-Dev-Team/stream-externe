import subprocess
import threading
import time
from flask import Flask, render_template_string, jsonify, request

# -----------------------
# CONFIGURATION DES FLUX
# -----------------------
streams = [
    {"name": "FB_GVA", "url": "https://player.frequencebanane.ch/fb_GVA", "device": "Axia Audio 1"},
    {"name": "FB_MOBIL_LSN", "url": "https://player.frequencebanane.ch/fb_MOBIL_LSN", "device": "Axia Audio 2"},
    {"name": "FB_MOBIL_GVA", "url": "https://player.frequencebanane.ch/fb_MOBIL_GVA", "device": "Axia Audio 3"},
]


processes = [None] * len(streams)
targetstate = [0] * len(streams)
lock = threading.Lock()


def start_stream(index):
    with lock:
        if targetstate[index] == 0:
            targetstate[index] = 1

def stop_stream(index):
    with lock:
        if targetstate[index] == 1:
            targetstate[index] = 0

def stream_loop():
    while True:
        with lock:
            for i, stream in enumerate(streams):
                # démarrage
                if targetstate[i] == 1 and (processes[i] is None or processes[i].poll() is not None):
                    cmd = [
                        "ffmpeg",
                        "-re",
                        "-i", stream["url"],
                        "-f", "dshow",           # DirectShow sous Windows
                        "-ac", "2",
                        f"audio={stream['device']}"
                    ]
                    processes[i] = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                # arrêt
                if targetstate[i] == 0 and processes[i] is not None and processes[i].poll() is None:
                    processes[i].terminate()
                    processes[i] = None
        time.sleep(1)

# -----------------------
# FLASK POUR L'INTERFACE WEB
# -----------------------
app = Flask(__name__)

TEMPLATE = """
<!doctype html>
<title>Axia Stream Manager</title>
<h1>Flux Audio Icecast → Axia</h1>
<table border="1" cellpadding="5">
<tr><th>Nom du flux</th><th>Etat</th><th>Action</th></tr>
{% for i, stream in streams %}
<tr>
    <td>{{stream.name}}</td>
    <td>{{ "ON" if targetstate[i] else "OFF" }}</td>
    <td>
        {% if targetstate[i] %}
        <button onclick="toggle({{i}}, 'stop')">Stop</button>
        {% else %}
        <button onclick="toggle({{i}}, 'start')">Start</button>
        {% endif %}
    </td>
</tr>
{% endfor %}
</table>
<script>
function toggle(index, action){
    fetch('/'+action+'/'+index).then(()=>location.reload());
}
</script>
"""

@app.route("/")
def index():
    return render_template_string(TEMPLATE, streams=streams, targetstate=targetstate)

@app.route("/start/<int:index>")
def start(index):
    start_stream(index)
    return jsonify({"status": "started", "index": index})

@app.route("/stop/<int:index>")
def stop(index):
    stop_stream(index)
    return jsonify({"status": "stopped", "index": index})

# -----------------------
# MAIN(start the loop and the web server)
# -----------------------
if __name__ == "__main__":
    threading.Thread(target=stream_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=8080)

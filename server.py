import os
import time
import threading
import json
from flask import Flask, send_from_directory, jsonify, render_template
import xml.etree.ElementTree as ET

app = Flask(__name__)

# Pasta onde estão o manifest.mpd e os segmentos .m4s
DASH_DIR = os.path.join("live", "app")
HTTP_PORT = 8080

# Carregar metadados do JSON
with open("metadata.json", "r", encoding="utf-8") as f:
    metadata_array = json.load(f)

@app.route('/live/app/<path:filename>')
def serve_dash(filename):
    return send_from_directory(DASH_DIR, filename)

@app.route('/metadata_feed')
def metadata_feed():
    return jsonify({"messages": metadata_array})

@app.route('/watch')
def watch_page():
    return render_template("live.html")

def write_vod_manifest(mpd_path, ns, persistent_events, live_mpd_path):
    try:
        if not os.path.exists(mpd_path) or os.path.getsize(mpd_path) == 0:
            return False

        tree = ET.parse(mpd_path)
        root = tree.getroot()

        period = root.find("mpd:Period", ns)
        if period is None:
            return False

        # Criar EventStream
        event_stream = ET.Element("{%s}EventStream" % ns["mpd"], {
            "schemeIdUri": "urn:metadata",
            "timescale": "1",
            "value": "metadata"
        })

        # Inserir eventos do JSON
        for idx, item in enumerate(metadata_array):
            tempo = int(item["time"])  # tempo em segundos
            texto = item["metadata"]
            ev = {
                "presentationTime": tempo,
                "duration": 1,
                "text": texto
            }
            persistent_events.append(ev)

            ET.SubElement(event_stream, "{%s}Event" % ns["mpd"], {
                "presentationTime": str(tempo),
                "duration": "1",
                "id": str(idx)
            }).text = texto

            print(f"[MPD] Added event: {texto} at {tempo}s")

        # Remove EventStreams antigos e adiciona o novo
        for old_es in period.findall("mpd:EventStream", ns):
            period.remove(old_es)
        period.append(event_stream)

        tree.write(live_mpd_path, encoding="utf-8", xml_declaration=True)
        return True
    except Exception as e:
        print("[MPD] Error updating manifest.mpd:", e)
        return False

def update_vod_manifest():
    ns = {"mpd": "urn:mpeg:dash:schema:mpd:2011"}
    ET.register_namespace("", ns["mpd"])

    mpd_path = os.path.join(DASH_DIR, "video_multi.mpd")
    live_mpd_path = os.path.join(DASH_DIR, "live-manifest.mpd")


    persistent_events = []
    # Escreve uma vez os eventos no manifesto
    write_vod_manifest(mpd_path, ns, persistent_events, live_mpd_path)

if __name__ == "__main__":
    os.makedirs(DASH_DIR, exist_ok=True)
    # Atualiza o manifesto com os metadados do JSON
    threading.Thread(target=update_vod_manifest, daemon=True).start()
    app.run(host="0.0.0.0", port=HTTP_PORT, debug=False, use_reloader=False)

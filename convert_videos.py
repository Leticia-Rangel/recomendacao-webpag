import json
import os
import subprocess

INPUT_JSON = "videos_corte.json"        # JSON de entrada com MP4s
OUTPUT_JSON = "static/videos_dash.json" # JSON de saída para o frontend
BASE_DIR = "video_corte"                # pasta onde estão os MP4s
OUTPUT_DIR = "static/dash_output"       # pasta onde os DASH serão gerados

def resolve_path(mp4_path):
    """Garante caminho absoluto ou relativo correto"""
    if os.path.isabs(mp4_path):
        return mp4_path
    return os.path.join(BASE_DIR, os.path.basename(mp4_path))

def convert_to_dash_ffmpeg(mp4_path, category):
    full_mp4 = resolve_path(mp4_path)
    video_name = os.path.splitext(os.path.basename(mp4_path))[0]

    # Pasta do vídeo
    video_dir = os.path.join(OUTPUT_DIR, category, video_name)
    os.makedirs(video_dir, exist_ok=True)

    mpd_file = os.path.join(video_dir, f"{video_name}.mpd")

    if os.path.exists(mpd_file):
        print(f"📌 Vídeo {video_name} já convertido, pulando...")
        return "/" + mpd_file.replace(os.sep, "/")

    cmd = [
        "ffmpeg",
        "-y",
        "-i", full_mp4,
        # Vídeo compatível com live
        "-c:v", "libx264",
        "-profile:v", "high",
        "-level", "3.1",
        "-pix_fmt", "yuv420p",
        # Áudio compatível com live
        "-c:a", "aac",
        "-b:a", "128k",
        "-ac", "2",          # estéreo
        "-ar", "44100",      # 44.1 kHz
        "-f", "dash",
        "-seg_duration", "4",
        "-use_template", "1",
        "-use_timeline", "1",
        "-init_seg_name", f"{video_name}_init-stream$RepresentationID$.m4s",
        "-media_seg_name", f"{video_name}_chunk-stream$RepresentationID$-$Number%05d$.m4s",

        mpd_file
    ]

    print(f"🎬 Convertendo: {full_mp4} -> {mpd_file}")
    subprocess.run(cmd, check=True)

    return "/" + mpd_file.replace(os.sep, "/")


def main():
    # Lê JSON de entrada
    with open(INPUT_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    new_data = {}

    for category, videos in data.items():
        new_data[category] = []
        for v in videos:
            mp4_file = v["file"]
            try:
                mpd_file = convert_to_dash_ffmpeg(mp4_file, category)
                new_data[category].append({"file": mpd_file})
            except subprocess.CalledProcessError:
                print(f"❌ Erro ao converter {mp4_file}, pulando...")

    # Salva JSON de saída
    os.makedirs(os.path.dirname(OUTPUT_JSON), exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(new_data, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Conversão concluída! JSON gerado em: {OUTPUT_JSON}")

if __name__ == "__main__":
    main()

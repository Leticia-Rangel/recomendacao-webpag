import json
import subprocess
import os

with open("videos.json") as f:
    data = json.load(f)

# garante que as pastas de saída existem
output_dir = "video_corte1"
thumb_dir = os.path.join(output_dir, "thumbnails")
os.makedirs(output_dir, exist_ok=True)
os.makedirs(thumb_dir, exist_ok=True)

for category, videos in data.items():
    for item in videos:
        file = item["url"]      # caminho do arquivo com extensão
        start = item["start"]
        duration = item["duration"]

        base, ext = os.path.splitext(os.path.basename(file))
        output_video = os.path.join(output_dir, f"{base}_cut{ext}")
        
        # 1️⃣ corta o vídeo
        subprocess.run([
            "ffmpeg",
            "-ss", str(start),
            "-i", file,
            "-t", str(duration),
            "-c", "copy",
            "-y",  # sobrescreve se já existir
            output_video
        ], check=True)

        # 2️⃣ calcula o tempo para o thumbnail (metade do trecho)
        thumb_time = start + duration / 2
        output_thumb = os.path.join(thumb_dir, f"{base}_thumb.jpg")

        # 3️⃣ gera thumbnail
        subprocess.run([
            "ffmpeg",
            "-ss", str(thumb_time),
            "-i", file,
            "-vframes", "1",
            "-q:v", "2",      # qualidade do JPEG (1-31, menor é melhor)
            "-y",
            output_thumb
        ], check=True)

        # 4️⃣ adiciona o thumbnail ao item do JSON
        item["thumbnail"] = output_thumb.replace("\\", "/")  # caminhos compatíveis

        print(f"{category}: trecho salvo em {output_video}, thumbnail gerado em {output_thumb}")

# opcional: salvar JSON atualizado
with open("videos_with_thumbs.json", "w") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

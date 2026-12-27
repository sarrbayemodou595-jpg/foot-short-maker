import os
import subprocess
import whisper

# --- RÉGLAGES ---
VIDEO_ENTREE = "match.mp4"       # Nom de ta vidéo de base (16:9)
VOIX_OFF = "voix.mp3"            # Nom de ton audio de voix off
VIDEO_SORTIE = "short_final.mp4" # Nom de la vidéo finale
VOLUME_STADE = 0.12              # Volume du son d'origine (12%)
TAILLE_FLOU = 25                 # Intensité du flou en arrière-plan
MODELE_WHISPER = "base"          # "base" (rapide) ou "small" (plus précis)

def format_temps_srt(secondes):
    """Convertit les secondes en format SRT (00:00:00,000)."""
    heures = int(secondes // 3600)
    minutes = int((secondes % 3600) // 60)
    secs = int(secondes % 60)
    millis = int((secondes - int(secondes)) * 1000)
    return f"{heures:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

def generer_sous_titres(audio_path, srt_path="sous_titres.srt"):
    """Transcrit la voix off avec Whisper et crée un fichier .srt."""
    print("⏳ 1/3 - Génération des sous-titres avec Whisper...")
    model = whisper.load_model(MODELE_WHISPER)
    result = model.transcribe(audio_path, language="fr")

    with open(srt_path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(result["segments"], start=1):
            debut = format_temps_srt(seg["start"])
            fin = format_temps_srt(seg["end"])
            texte = seg["text"].strip().upper()
            f.write(f"{i}\n{debut} --> {fin}\n{texte}\n\n")
    print(f"✅ Sous-titres créés : {srt_path}")
    return srt_path

def monter_video(video_in, audio_in, srt_in, video_out):
    """Monte la vidéo en 9:16 avec fond flouté, mix audio et sous-titres."""
    print("🎬 2/3 - Montage 9:16 + fond flouté + mixage audio...")

    # Filtre FFmpeg :
    # - bg : vidéo agrandie en 1080x1920 + flou
    # - fg : vidéo nette centrée en 1080px de large
    # - overlay : superposition fg sur bg
    # - subtitles : incrustation des sous-titres en bas/centre
    filtre_video = (
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        f"crop=1080:1920,boxblur={TAILLE_FLOU}:2[bg];"
        f"[0:v]scale=1080:-1[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2,"
        f"subtitles={srt_in}:force_style='Fontsize=18,PrimaryColour=&H00FFFFFF,"
        f"OutlineColour=&H00000000,Outline=2,Alignment=2,MarginV=120'[v]"
    )

    # Mixage audio : son du match réduit + voix off à 100%
    filtre_audio = (
        f"[0:a]volume={VOLUME_STADE}[stade];"
        f"[1:a]volume=1.0[voix];"
        f"[stade][voix]amix=inputs=2:duration=shortest:dropout_transition=2[a]"
    )

    commande = [
        "ffmpeg", "-y",
        "-i", video_in,
        "-i", audio_in,
        "-filter_complex", f"{filtre_video};{filtre_audio}",
        "-map", "[v]",
        "-map", "[a]",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-shortest",
        video_out
    ]

    subprocess.run(commande, check=True)
    print(f"🎉 3/3 - Terminé ! Vidéo exportée : {video_out}")

if __name__ == "__main__":
    if not os.path.exists(VIDEO_ENTREE) or not os.path.exists(VOIX_OFF):
        print(f"❌ Erreur : assure-toi que '{VIDEO_ENTREE}' et '{VOIX_OFF}' sont bien présents.")
    else:
        srt = generer_sous_titres(VOIX_OFF)
        monter_video(VIDEO_ENTREE, VOIX_OFF, srt, VIDEO_SORTIE)

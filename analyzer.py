"""
ChordLens — Backend de análise de áudio
Detecta acordes, BPM, tonalidade e gera partitura a partir de MP3/MP4/WAV.
"""

import os
import tempfile
import warnings
import numpy as np
from pathlib import Path

warnings.filterwarnings("ignore")


class ChordAnalyzer:

    # Notas cromáticas
    NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

    # Templates de acordes (intervalos em semitons a partir da raiz)
    CHORD_TEMPLATES = {
        "maj":  [1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0],
        "min":  [1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0],
        "dim":  [1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0],
        "aug":  [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0],
        "7":    [1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0],
        "maj7": [1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1],
        "m7":   [1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0],
        "sus2": [1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0],
        "sus4": [1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0],
    }

    def analyze(self, file_path: str, progress_callback=None) -> dict:
        def prog(msg, val):
            if progress_callback:
                progress_callback(msg, val)

        import librosa

        prog("Convertendo arquivo...", 0.05)
        audio_path = self._extract_audio(file_path)

        prog("Carregando áudio...", 0.15)
        y, sr = librosa.load(audio_path, sr=22050, mono=True)

        prog("Detectando BPM...", 0.25)
        tempo_val, _ = librosa.beat.beat_track(y=y, sr=sr)
        bpm = float(np.round(np.atleast_1d(tempo_val)[0], 1))

        prog("Analisando harmonia...", 0.35)
        key = self._detect_key(y, sr)

        prog("Extraindo acordes...", 0.45)
        chords = self._detect_chords(y, sr)

        prog("Removendo duplicatas...", 0.50)
        chords = self._smooth_chords(chords)

        prog("Transcrevendo letras (IA)...", 0.60)
        lyrics_segments = []
        try:
            import whisper
            model = whisper.load_model("tiny")
            transcription = model.transcribe(audio_path, word_timestamps=True)
            for seg in transcription.get("segments", []):
                words = [{"word": w["word"].strip(), "start": w["start"], "end": w["end"]} for w in seg.get("words", [])]
                lyrics_segments.append({
                    "text": seg["text"].strip(),
                    "start": seg["start"],
                    "end": seg["end"],
                    "words": words
                })
        except Exception as e:
            print(f"Erro no Whisper: {e}")
            pass

        prog("Gerando partitura...", 0.85)
        score_path = self._generate_score_image(chords, key, bpm)

        # Limpar arquivo temporário se criado
        if audio_path != file_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except Exception:
                pass

        return {
            "chords": chords,
            "key": key,
            "bpm": bpm,
            "score_path": score_path,
            "lyrics": lyrics_segments,
        }

    # ── Extração de áudio de MP4 ──────────────────────────────────────
    def _extract_audio(self, file_path: str) -> str:
        ext = Path(file_path).suffix.lower()

        if ext == ".mp4":
            try:
                import subprocess
                tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
                tmp.close()
                subprocess.run(
                    ["ffmpeg", "-y", "-i", file_path, "-vn", "-ar", "22050",
                     "-ac", "1", tmp.name],
                    capture_output=True, timeout=120
                )
                return tmp.name
            except Exception:
                # fallback: moviepy
                try:
                    from moviepy import VideoFileClip
                    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
                    tmp.close()
                    clip = VideoFileClip(file_path)
                    clip.audio.write_audiofile(tmp.name, fps=22050, verbose=False, logger=None)
                    clip.close()
                    return tmp.name
                except Exception as e:
                    raise RuntimeError(f"Não foi possível extrair áudio do MP4: {e}")
        return file_path

    # ── Detecção de tonalidade ─────────────────────────────────────────
    def _detect_key(self, y, sr) -> str:
        import librosa

        chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
        chroma_mean = np.mean(chroma, axis=1)

        # Krumhansl-Schmuckler key profiles
        major_profile = np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
        minor_profile = np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])

        best_score = -np.inf
        best_key = "C"

        for i in range(12):
            for profile, suffix in [(major_profile, ""), (minor_profile, "m")]:
                rotated = np.roll(profile, i)
                score = np.corrcoef(chroma_mean, rotated)[0, 1]
                if score > best_score:
                    best_score = score
                    best_key = self.NOTE_NAMES[i] + suffix

        return best_key

    # ── Detecção de acordes por frames ────────────────────────────────
    def _detect_chords(self, y, sr) -> list:
        import librosa

        hop = 4096
        chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop)
        times = librosa.frames_to_time(np.arange(chroma.shape[1]), sr=sr, hop_length=hop)

        chords = []
        for i, t in enumerate(times):
            frame = chroma[:, i]
            chord_name = self._match_chord(frame)
            chords.append({"chord": chord_name, "time": float(t)})

        return chords

    def _match_chord(self, chroma_frame: np.ndarray) -> str:
        """Match a chroma frame against chord templates."""
        threshold = 0.3

        if np.max(chroma_frame) < threshold:
            return "N"

        # Normalizar
        frame = chroma_frame / (np.max(chroma_frame) + 1e-8)

        best_score = -np.inf
        best_name = "N"

        for root in range(12):
            for quality, template in self.CHORD_TEMPLATES.items():
                rotated = np.roll(template, root)
                score = np.dot(frame, rotated)

                if score > best_score:
                    best_score = score
                    note = self.NOTE_NAMES[root]
                    if quality == "maj":
                        best_name = note
                    elif quality == "min":
                        best_name = note + "m"
                    else:
                        best_name = note + quality

        return best_name

    # ── Suavização: remove transições muito rápidas ────────────────────
    def _smooth_chords(self, chords: list, min_duration: float = 0.5) -> list:
        if not chords:
            return chords

        smoothed = [chords[0]]
        for c in chords[1:]:
            if c["chord"] == "N":
                continue
            if c["chord"] != smoothed[-1]["chord"]:
                # Verificar duração mínima
                if c["time"] - smoothed[-1]["time"] >= min_duration:
                    smoothed.append(c)
                else:
                    # Substituir o último se tiver duração muito curta
                    smoothed[-1] = c

        return smoothed

    # ── Gerar imagem da partitura ──────────────────────────────────────
    def _generate_score_image(self, chords: list, key: str, bpm: float):
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import matplotlib.patches as mpatches
            from matplotlib.patches import FancyBboxPatch

            # Preparar dados
            unique_chords = []
            seen = set()
            for c in chords:
                if c["chord"] != "N" and c["chord"] not in seen:
                    unique_chords.append(c)
                    seen.add(c["chord"])
                if len(unique_chords) >= 32:
                    break

            # Acordes visíveis (max 32 por linha, 4 por linha)
            max_show = min(len(unique_chords), 32)
            visible = unique_chords[:max_show]
            cols = 8
            rows = max(1, (max_show + cols - 1) // cols)

            fig_h = max(3, rows * 1.6 + 2)
            fig, ax = plt.subplots(figsize=(12, fig_h))
            fig.patch.set_facecolor("#12121A")
            ax.set_facecolor("#12121A")
            ax.axis("off")

            # Título
            ax.text(0.5, 1.0, f"Partitura de Acordes  —  Tom: {key}  |  BPM: {int(bpm)}",
                    transform=ax.transAxes,
                    fontsize=13, color="#E8E8F0", ha="center", va="top",
                    fontweight="bold", fontfamily="monospace")

            # Desenhar linhas de pauta (5 linhas) por linha de acordes
            staff_colors = ["#2A2A3E"]
            cell_w = 1.0 / cols
            cell_h = 1.0 / (rows + 1)

            CHORD_COLORS_MAP = {
                "m": "#F76AB4", "dim": "#F7A26A", "aug": "#F76A6A",
                "7": "#6AF7C8", "maj7": "#C86AF7", "m7": "#6ACFF7",
                "sus": "#F7E26A",
            }

            def get_color(ch):
                for k, v in CHORD_COLORS_MAP.items():
                    if k in ch:
                        return v
                return "#7C6AF7"

            for idx, entry in enumerate(visible):
                row = idx // cols
                col = idx % cols
                chord_name = entry["chord"]
                mins = int(entry["time"] // 60)
                secs = entry["time"] % 60
                time_str = f"{mins}:{secs:04.1f}"

                x = col * cell_w + 0.01
                y_pos = 0.88 - row * (cell_h + 0.05)
                w = cell_w - 0.02
                h = cell_h + 0.02

                color = get_color(chord_name)
                alpha = 0.15

                # Box fundo
                fancy = FancyBboxPatch(
                    (x, y_pos - h + 0.02), w, h,
                    boxstyle="round,pad=0.01",
                    transform=ax.transAxes,
                    facecolor=color, alpha=alpha,
                    edgecolor=color, linewidth=1.5,
                )
                ax.add_patch(fancy)

                # Nome do acorde
                ax.text(
                    x + w / 2, y_pos - h / 2 + 0.05, chord_name,
                    transform=ax.transAxes,
                    fontsize=16, color=color, ha="center", va="center",
                    fontweight="bold", fontfamily="monospace",
                )
                # Timestamp
                ax.text(
                    x + w / 2, y_pos - h / 2 - 0.04, time_str,
                    transform=ax.transAxes,
                    fontsize=7, color="#6E6E8A", ha="center", va="center",
                    fontfamily="monospace",
                )

            # Rodapé
            ax.text(0.5, 0.01,
                    f"Gerado por ChordLens  •  {len(chords)} frames analisados  •  {len(unique_chords)} acordes únicos detectados",
                    transform=ax.transAxes,
                    fontsize=8, color="#3A3A5A", ha="center", va="bottom",
                    fontfamily="monospace")

            plt.tight_layout(pad=0.5)

            out_path = tempfile.NamedTemporaryFile(suffix=".png", delete=False).name
            plt.savefig(out_path, dpi=120, bbox_inches="tight",
                        facecolor=fig.get_facecolor())
            plt.close()
            return out_path

        except Exception as e:
            print(f"Score generation error: {e}")
            return None

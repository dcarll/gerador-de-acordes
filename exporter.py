"""
ChordLens — Módulo de exportação
Gera PDF de partitura, PDF de cifra e TXT de acordes.
"""

import os
from datetime import datetime


class Exporter:

    CHORD_COLORS_MAP = {
        "m7":   (108, 175, 247),
        "maj7": (200, 106, 247),
        "m":    (247, 106, 180),
        "dim":  (247, 162, 106),
        "aug":  (247, 106, 106),
        "7":    (106, 247, 200),
        "sus":  (247, 226, 106),
    }

    def _chord_rgb(self, chord_name: str):
        for k, v in self.CHORD_COLORS_MAP.items():
            if k in chord_name:
                return tuple(c / 255 for c in v)
        return (124 / 255, 106 / 255, 247 / 255)  # accent purple

    # ── Partitura PDF ──────────────────────────────────────────────────
    def export_score_pdf(self, chords: list, key: str, bpm: float, out_path: str):
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            from matplotlib.patches import FancyBboxPatch
            from reportlab.pdfgen import canvas as rl_canvas
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors as rl_colors
            import tempfile

            W, H = A4
            c = rl_canvas.Canvas(out_path, pagesize=A4)

            # Background escuro
            c.setFillColorRGB(0.039, 0.039, 0.059)  # #0A0A0F
            c.rect(0, 0, W, H, fill=1, stroke=0)

            # Header gradient strip
            c.setFillColorRGB(0.071, 0.071, 0.098)
            c.rect(0, H - 80, W, 80, fill=1, stroke=0)

            # Linha accent
            c.setFillColorRGB(0.486, 0.416, 0.969)
            c.rect(0, H - 82, W, 3, fill=1, stroke=0)

            # Título
            c.setFillColorRGB(0.91, 0.91, 0.94)
            c.setFont("Helvetica-Bold", 22)
            c.drawString(40, H - 45, "ChordLens — Partitura de Acordes")

            c.setFillColorRGB(0.43, 0.43, 0.54)
            c.setFont("Helvetica", 11)
            c.drawString(40, H - 65, f"Tom: {key}   |   BPM: {int(bpm)}   |   {datetime.now().strftime('%d/%m/%Y %H:%M')}")

            # Corpo: grade de acordes
            chrono_chords = self._chronological_chords(chords)
            cols = 6
            margin = 40
            usable_w = W - 2 * margin
            usable_h = H - 80 - 60
            cell_w = usable_w / cols
            cell_h = 70
            max_rows = int(usable_h / cell_h)
            max_chords = min(len(chrono_chords), cols * max_rows)

            for idx in range(max_chords):
                row = idx // cols
                col = idx % cols
                chord_name = chrono_chords[idx]["chord"]
                mins = int(chrono_chords[idx]["time"] // 60)
                secs = chrono_chords[idx]["time"] % 60
                time_str = f"{mins}:{secs:04.1f}"

                x = margin + col * cell_w
                y = H - 80 - 40 - row * cell_h - cell_h

                r, g, b = self._chord_rgb(chord_name)

                # Box
                c.setStrokeColorRGB(r, g, b, 0.6)
                c.setFillColorRGB(r, g, b, 0.08)
                c.roundRect(x + 4, y + 4, cell_w - 8, cell_h - 8, 10, fill=1, stroke=1)

                # Chord name
                c.setFillColorRGB(r, g, b)
                c.setFont("Helvetica-Bold", 18)
                c.drawCentredString(x + cell_w / 2, y + cell_h / 2 + 2, chord_name)

                # Timestamp
                c.setFillColorRGB(0.43, 0.43, 0.54)
                c.setFont("Courier", 8)
                c.drawCentredString(x + cell_w / 2, y + 10, time_str)

                # Número
                c.setFillColorRGB(0.43, 0.43, 0.54)
                c.setFont("Courier", 7)
                c.drawString(x + 8, y + cell_h - 14, str(idx + 1))

            # Footer
            c.setFillColorRGB(0.23, 0.23, 0.35)
            c.rect(0, 0, W, 32, fill=1, stroke=0)
            c.setFillColorRGB(0.43, 0.43, 0.54)
            c.setFont("Helvetica", 9)
            c.drawString(40, 10, f"ChordLens  •  {len(chrono_chords)} acordes na progressão  •  {len(chords)} frames analisados")
            c.drawRightString(W - 40, 10, "Página 1")

            c.save()

        except Exception as e:
            raise RuntimeError(f"Erro ao gerar PDF da partitura: {e}")

    # ── Cifra PDF ──────────────────────────────────────────────────────
    def export_chords_pdf(self, chords: list, key: str, bpm: float, out_path: str, lyrics: list = None):
        from reportlab.pdfgen import canvas as rl_canvas
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.pdfbase import pdfmetrics
        from reportlab.lib import colors

        W, H = A4
        c = rl_canvas.Canvas(out_path, pagesize=A4)

        bg_color = (1, 1, 1)
        text_color = (0.1, 0.1, 0.1)
        chord_color = (0.9, 0.4, 0.0) # Laranja estilo Cifra Club

        c.setFillColorRGB(*bg_color)
        c.rect(0, 0, W, H, fill=1, stroke=0)

        c.setFillColorRGB(*text_color)
        c.setFont("Helvetica-Bold", 22)
        c.drawString(40, H - 45, "ChordLens — Cifra")

        c.setFont("Helvetica", 11)
        c.drawString(40, H - 65, f"Tom: {key}   |   BPM: {int(bpm)}   |   {datetime.now().strftime('%d/%m/%Y %H:%M')}")

        c.setStrokeColorRGB(0.8, 0.8, 0.8)
        c.line(40, H - 75, W - 40, H - 75)

        y_cursor = H - 100
        x_margin = 40

        lines = []
        aligned_lines = self._align_chords_to_lyrics(chords, lyrics)
        if aligned_lines:
            lines = aligned_lines
        else:
            chrono_chords = self._chronological_chords(chords)
            row = []
            for ch in chrono_chords:
                row.append(ch["chord"])
                if len(row) == 4:
                    lines.append("    ".join(row))
                    lines.append("")
                    lines.append("")
                    row = []
            if row:
                lines.append("    ".join(row))
                lines.append("")
                lines.append("")

        for i, line in enumerate(lines):
            if y_cursor < 180: # Espaço para diagramas no rodapé da última página (ou quebra)
                c.showPage()
                c.setFillColorRGB(*bg_color)
                c.rect(0, 0, W, H, fill=1, stroke=0)
                y_cursor = H - 60

            if i % 3 == 0:
                c.setFillColorRGB(*chord_color)
                c.setFont("Courier-Bold", 12)
            elif i % 3 == 1:
                c.setFillColorRGB(*text_color)
                c.setFont("Courier", 12)
            else:
                y_cursor -= 16
                continue

            c.drawString(x_margin, y_cursor, line)
            y_cursor -= 16

        # Rodapé e Diagramas na última página
        self._draw_diagrams_and_footer(c, chords, key, bpm, W, H)
        c.save()

    def _draw_diagrams_and_footer(self, c, chords, key, bpm, W, H):
        from chord_shapes import get_chord_shape

        simplified = self._simplify_progression(chords)
        unique_chords = []
        for ch in simplified:
            if ch not in unique_chords and ch != "N":
                unique_chords.append(ch)

        # Desenhar linha divisória
        diagrams_y = 140
        c.setStrokeColorRGB(0.8, 0.8, 0.8)
        c.line(40, diagrams_y + 20, W - 40, diagrams_y + 20)

        c.setFillColorRGB(0.1, 0.1, 0.1)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, diagrams_y, "Acordes da música:")

        x_start = 40
        y_start = diagrams_y - 80
        box_w = 40
        box_spacing = 30

        for ch in unique_chords[:12]: # Limitar a 12 na linha
            shape = get_chord_shape(ch)
            
            # Título do Acorde
            c.setFillColorRGB(0.1, 0.1, 0.1)
            c.setFont("Helvetica-Bold", 11)
            c.drawCentredString(x_start + box_w/2, y_start + 65, ch)

            if shape:
                # Desenhar Grade (6 cordas, 5 trastes)
                c.setStrokeColorRGB(0.5, 0.5, 0.5)
                c.setLineWidth(0.5)
                
                string_spacing = box_w / 5
                fret_spacing = 50 / 5

                # Desenhar nut (traste zero) mais grosso
                c.setLineWidth(2)
                c.line(x_start, y_start + 50, x_start + box_w, y_start + 50)
                c.setLineWidth(0.5)

                for fret in range(6): # Linhas horizontais
                    fy = y_start + 50 - (fret * fret_spacing)
                    c.line(x_start, fy, x_start + box_w, fy)
                
                for string in range(6): # Linhas verticais
                    sx = x_start + (string * string_spacing)
                    c.line(sx, y_start, sx, y_start + 50)

                # Desenhar os dedos / notas
                # shape ex: "x02220"
                for string_idx in range(6):
                    sx = x_start + (string_idx * string_spacing)
                    val = shape[string_idx] if string_idx < len(shape) else "x"
                    
                    if val.lower() == "x":
                        c.setFont("Helvetica", 8)
                        c.drawCentredString(sx, y_start + 55, "x")
                    elif val == "0":
                        c.setStrokeColorRGB(0.1, 0.1, 0.1)
                        c.setFillColorRGB(1, 1, 1)
                        c.circle(sx, y_start + 57, 2.5, stroke=1, fill=1)
                    else:
                        try:
                            fret_num = int(val)
                            # Desenhar bolinha preta no traste
                            fy = y_start + 50 - ((fret_num - 0.5) * fret_spacing)
                            c.setFillColorRGB(0.1, 0.1, 0.1)
                            c.circle(sx, fy, 3.5, stroke=0, fill=1)
                        except ValueError:
                            pass
                            
            x_start += box_w + box_spacing

        # Footer
        c.setFillColorRGB(0.95, 0.95, 0.95)
        c.rect(0, 0, W, 32, fill=1, stroke=0)
        c.setFillColorRGB(0.4, 0.4, 0.4)
        c.setFont("Helvetica", 9)
        c.drawString(40, 10, f"ChordLens  •  Cifra em Tom de {key}")

    # ── Acordes TXT ────────────────────────────────────────────────────
    def export_chords_txt(self, chords: list, key: str, bpm: float, out_path: str, lyrics: list = None):
        lines = [
            "=" * 60,
            "  ChordLens — Exportação de Cifra (Estilo Cifra Club)",
            "=" * 60,
            f"  Tom / Clave : {key}",
            f"  BPM         : {int(bpm)}",
            f"  Gerado em   : {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            "=" * 60,
            "",
            "CIFRA COM LETRA E TEMPO EXATO:",
            "-" * 40,
            "",
        ]

        chrono_chords = self._chronological_chords(chords)
        
        aligned_lines = self._align_chords_to_lyrics(chords, lyrics)
        if aligned_lines:
            lines.extend(aligned_lines)
        else:
            for i, c in enumerate(chrono_chords):
                mins = int(c["time"] // 60)
                secs = c["time"] % 60
                time_str = f"{mins}:{secs:05.2f}"
                lyric_placeholder = ""
                if i % 4 == 0:
                    lyric_placeholder = "\n  ... (Trecho musical) ..."
                line = f"  [{i+1:3d}]  {time_str}  | {c['chord']:<5} |{lyric_placeholder}"
                lines.append(line)

        lines += [
            "",
            "-" * 40,
            "CIFRA SIMPLIFICADA:",
            "-" * 40,
        ]

        simplified = self._simplify_progression(chords)
        row = []
        for i, ch in enumerate(simplified):
            row.append(ch)
            if len(row) == 8:
                lines.append("  " + "  |  ".join(f"{c:<6}" for c in row))
                row = []
        if row:
            lines.append("  " + "  |  ".join(f"{c:<6}" for c in row))

        lines += [
            "",
            "=" * 60,
            f"  Total de frames analisados : {len(chords)}",
            f"  Total de acordes detectados: {len(chrono_chords)}",
            "=" * 60,
        ]

        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    # ── Helpers ────────────────────────────────────────────────────────
    def _align_chords_to_lyrics(self, chords: list, lyrics: list) -> list:
        if not lyrics:
            return None
        
        cifra_lines = []
        chrono = self._chronological_chords(chords)
        chord_idx = 0
        
        for seg in lyrics:
            seg_start = seg["start"]
            seg_end = seg["end"]
            words = seg["words"]
            
            seg_chords = []
            while chord_idx < len(chrono):
                c = chrono[chord_idx]
                if c["time"] < seg_start - 0.5:
                    chord_idx += 1
                elif c["time"] <= seg_end + 0.5:
                    # Copia para não modificar o original
                    seg_chords.append({"chord": c["chord"], "time": c["time"]})
                    chord_idx += 1
                else:
                    break
                    
            text_line = ""
            chord_line = ""
            
            for w in words:
                word_text = w["word"] + " "
                word_start_col = len(text_line)
                text_line += word_text
                
                for c in seg_chords:
                    diff = abs(w["start"] - c["time"])
                    if diff < 0.6:
                        while len(chord_line) < word_start_col:
                            chord_line += " "
                        chord_line = chord_line[:word_start_col] + c["chord"] + chord_line[word_start_col+len(c["chord"]):]
                        c["time"] = -999 
                        
            # Adiciona os acordes restantes que não casaram exatamente com o início de uma palavra
            for c in seg_chords:
                if c["time"] != -999:
                    if not chord_line.strip():
                        chord_line += c["chord"] + "   "
                    else:
                        chord_line += " " + c["chord"]
                        
            cifra_lines.append(chord_line.rstrip())
            cifra_lines.append(text_line.rstrip())
            cifra_lines.append("")
            
        return cifra_lines

    def _chronological_chords(self, chords: list) -> list:
        result = []
        prev = None
        for c in chords:
            if c["chord"] != "N":
                if c["chord"] != prev:
                    result.append({"chord": c["chord"], "time": c["time"], "duration": 1})
                    prev = c["chord"]
                else:
                    if result:
                        result[-1]["duration"] += 1
        return result

    def _simplify_progression(self, chords: list) -> list:
        return [c["chord"] for c in self._chronological_chords(chords)]

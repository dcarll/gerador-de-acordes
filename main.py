import flet as ft
import threading
import os
import sys
import json
import time
import numpy as np
from pathlib import Path
import flet.canvas as cv

# Import backend
from analyzer import ChordAnalyzer
from exporter import Exporter
from chord_shapes import get_chord_shape


def main(page: ft.Page):
    page.title = "ChordLens — Analisador de Acordes"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0A0A0F"
    page.window_width = 1200
    page.window_height = 820
    page.window_min_width = 900
    page.window_min_height = 650
    page.padding = 0
    page.fonts = {
        "Syne": "https://fonts.gstatic.com/s/syne/v22/8vIS7w4qzmVxsWxjBZRjr0FKM_04uQ.woff2",
        "JetBrains": "https://fonts.gstatic.com/s/jetbrainsmono/v18/tDbY2o-flEEny0FZhsfKu5WU4zr3E_BX0PnT8RD8yKxTOlOTk6OThhvA.woff2",
    }
    page.theme = ft.Theme(font_family="Syne")

    analyzer = ChordAnalyzer()
    exporter = Exporter()

    # ── State ──────────────────────────────────────────────────────────
    state = {
        "file_path": None,
        "chords": [],
        "key": "",
        "bpm": 0,
        "score_image": None,
        "analyzing": False,
    }

    # ── Colors / Style ─────────────────────────────────────────────────
    C = {
        "bg": "#0A0A0F",
        "surface": "#12121A",
        "card": "#1A1A26",
        "border": "#2A2A3E",
        "accent": "#7C6AF7",
        "accent2": "#F76AB4",
        "accent3": "#6AF7C8",
        "text": "#E8E8F0",
        "muted": "#6E6E8A",
        "warn": "#F7A26A",
    }

    def card(content, padding=20, width=None, height=None, border_color=None, expand=False):
        return ft.Container(
            content=content,
            bgcolor=C["card"],
            border_radius=16,
            padding=padding,
            width=width,
            height=height,
            expand=expand,
            border=ft.border.all(1, border_color or C["border"]),
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=20,
                color=ft.colors.with_opacity(0.4, "#000000"),
                offset=ft.Offset(0, 8),
            ),
            animate=ft.animation.Animation(300, "easeOut"),
        )

    def label(text, size=12, color=None, weight=None):
        return ft.Text(
            text,
            size=size,
            color=color or C["muted"],
            weight=weight or ft.FontWeight.W_500,
            font_family="Syne",
        )

    def heading(text, size=24, color=None):
        return ft.Text(
            text,
            size=size,
            color=color or C["text"],
            weight=ft.FontWeight.W_700,
            font_family="Syne",
        )

    # ── Header ─────────────────────────────────────────────────────────
    header = ft.Container(
        content=ft.Row(
            [
                ft.Row(
                    [
                        ft.Container(
                            content=ft.Icon(ft.icons.MUSIC_NOTE_ROUNDED, color="#0A0A0F", size=22),
                            bgcolor=C["accent"],
                            border_radius=12,
                            padding=10,
                        ),
                        ft.Column(
                            [
                                heading("ChordLens", size=22),
                                label("Analisador de Acordes & Partitura", size=11),
                            ],
                            spacing=0,
                        ),
                    ],
                    spacing=12,
                ),
                ft.Row(
                    [
                        ft.Container(
                            content=label("v1.0", size=11, color=C["accent"]),
                            bgcolor=ft.colors.with_opacity(0.1, C["accent"]),
                            border_radius=8,
                            padding=ft.padding.symmetric(6, 12),
                        ),
                    ]
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        bgcolor=C["surface"],
        padding=ft.padding.symmetric(16, 28),
        border=ft.border.only(bottom=ft.BorderSide(1, C["border"])),
    )

    # ── Drop Zone ──────────────────────────────────────────────────────
    drop_icon = ft.Icon(ft.icons.CLOUD_UPLOAD_OUTLINED, color=C["accent"], size=48)
    drop_title = ft.Text(
        "Solte seu arquivo aqui",
        size=18,
        color=C["text"],
        weight=ft.FontWeight.W_600,
        font_family="Syne",
        text_align=ft.TextAlign.CENTER,
    )
    drop_sub = ft.Text(
        "MP3, MP4, WAV, OGG, FLAC",
        size=13,
        color=C["muted"],
        text_align=ft.TextAlign.CENTER,
    )
    selected_file_text = ft.Text(
        "",
        size=13,
        color=C["accent3"],
        text_align=ft.TextAlign.CENTER,
        weight=ft.FontWeight.W_500,
    )

    def on_file_picked(e: ft.FilePickerResultEvent):
        if e.files:
            f = e.files[0]
            state["file_path"] = f.path
            selected_file_text.value = f"✓  {f.name}"
            drop_title.value = "Arquivo selecionado"
            drop_icon.name = ft.icons.AUDIO_FILE_ROUNDED
            drop_icon.color = C["accent3"]
            analyze_btn.disabled = False
            page.update()

    file_picker = ft.FilePicker()
    file_picker.on_result = on_file_picked
    page.overlay.append(file_picker)

    def _on_drop_hover(e):
        is_hovered = e.data == "true"
        dz_container = drop_zone.content
        dz_container.bgcolor = ft.colors.with_opacity(0.08 if is_hovered else 0.03, C["accent"])
        dz_container.border = ft.border.all(2, C["accent"] if is_hovered else ft.colors.with_opacity(0.3, C["accent"]))
        dz_container.scale = 1.02 if is_hovered else 1.0
        dz_container.update()

    drop_zone = ft.GestureDetector(
        content=ft.Container(
            content=ft.Column(
                [drop_icon, drop_title, drop_sub, selected_file_text],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
            ),
            bgcolor=ft.colors.with_opacity(0.03, C["accent"]),
            border=ft.border.all(2, ft.colors.with_opacity(0.3, C["accent"])),
            border_radius=20,
            padding=40,
            width=340,
            alignment=ft.Alignment(0, 0),
            animate=ft.animation.Animation(200, "easeOut"),
            animate_scale=ft.animation.Animation(200, "easeOut"),
            scale=1.0,
        ),
        on_hover=_on_drop_hover,
        on_tap=lambda _: file_picker.pick_files(
            allow_multiple=False,
            allowed_extensions=["mp3", "mp4", "wav", "ogg", "flac", "m4a", "aac"],
        ),
    )

    # ── Stat Cards ─────────────────────────────────────────────────────
    key_value = ft.Text("—", size=28, color=C["accent"], weight=ft.FontWeight.W_700, font_family="Syne")
    bpm_value = ft.Text("—", size=28, color=C["accent2"], weight=ft.FontWeight.W_700, font_family="Syne")
    chords_value = ft.Text("—", size=28, color=C["accent3"], weight=ft.FontWeight.W_700, font_family="Syne")

    def stat_card(title, value_widget, icon, color, width=140):
        return ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                ft.Icon(icon, color=color, size=16),
                                bgcolor=ft.colors.with_opacity(0.15, color),
                                border_radius=8,
                                padding=6,
                            ),
                            label(title, size=11, color=C["muted"]),
                        ],
                        spacing=8,
                    ),
                    value_widget,
                ],
                spacing=8,
            ),
            bgcolor=C["card"],
            border=ft.border.all(1, C["border"]),
            border_radius=14,
            padding=16,
            width=width,
        )

    stats_row = ft.Row(
        [
            stat_card("Tom / Clave", key_value, ft.icons.PIANO_ROUNDED, C["accent"]),
            stat_card("BPM", bpm_value, ft.icons.SPEED_ROUNDED, C["accent2"]),
            stat_card("Acordes", chords_value, ft.icons.LIBRARY_MUSIC_ROUNDED, C["accent3"]),
        ],
        spacing=12,
    )

    # ── Progress ───────────────────────────────────────────────────────
    progress_bar = ft.ProgressBar(
        value=0, color=C["accent"], bgcolor=C["border"], height=4, border_radius=4
    )
    progress_label = ft.Text("", size=12, color=C["muted"])
    progress_container = ft.Column([progress_label, progress_bar], spacing=6, visible=False)

    # ── Analyze Button ─────────────────────────────────────────────────
    analyze_btn = ft.ElevatedButton(
        content=ft.Row(
            [ft.Icon(ft.icons.AUTO_AWESOME_ROUNDED, size=18), ft.Text("Analisar Música", size=14, weight=ft.FontWeight.W_600)],
            spacing=8,
            tight=True,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        disabled=True,
        style=ft.ButtonStyle(
            bgcolor={ft.MaterialState.DEFAULT: C["accent"], ft.MaterialState.DISABLED: C["border"]},
            color={ft.MaterialState.DEFAULT: "#FFFFFF", ft.MaterialState.DISABLED: C["muted"]},
            shape=ft.RoundedRectangleBorder(radius=12),
            padding=ft.padding.symmetric(16, 28),
            elevation=6,
            shadow_color=C["accent"],
            animation_duration=250,
        ),
        height=52,
        width=340,
    )

    # ── Cifra View ─────────────────────────────────────────────────────
    cifra_text_col = ft.Column(spacing=2, scroll=ft.ScrollMode.AUTO)
    diagrams_row = ft.Row(wrap=True, spacing=15)
    
    cifra_scroll = ft.Container(
        content=ft.Column([
            cifra_text_col,
            ft.Divider(height=30, color="transparent"),
            ft.Text("Acordes da Música:", size=16, weight=ft.FontWeight.W_700, color=C["text"], font_family="Syne"),
            diagrams_row
        ]),
        expand=True,
        border_radius=12,
        padding=20,
        bgcolor="#12121A", # Escuro
        border=ft.border.all(1, C["border"]),
    )

    def build_chord_diagram_flet(chord_name):
        shape = get_chord_shape(chord_name)
        c_width = 60
        c_height = 80
        elements = []
        
        if shape:
            string_spacing = 10
            fret_spacing = 12
            x_start = 5
            y_start = 15
            
            elements.append(cv.Line(x_start, y_start, x_start + 50, y_start, paint=ft.Paint(stroke_width=3, color=C["text"])))
            
            for i in range(1, 6):
                y = y_start + i * fret_spacing
                elements.append(cv.Line(x_start, y, x_start + 50, y, paint=ft.Paint(stroke_width=1, color=C["muted"])))
                
            for i in range(6):
                x = x_start + i * string_spacing
                elements.append(cv.Line(x, y_start, x, y_start + 5 * fret_spacing, paint=ft.Paint(stroke_width=1, color=C["muted"])))
                
            for i, val in enumerate(shape):
                x = x_start + i * string_spacing
                if val.lower() == "x":
                    elements.append(cv.Text(x - 3, y_start - 12, "x", style=ft.TextStyle(size=10, color=C["warn"], font_family="JetBrains")))
                elif val == "0":
                    elements.append(cv.Circle(x, y_start - 6, 3, paint=ft.Paint(stroke_width=1, style=ft.PaintingStyle.STROKE, color=C["text"])))
                else:
                    try:
                        fret_num = int(val)
                        y = y_start + (fret_num - 0.5) * fret_spacing
                        elements.append(cv.Circle(x, y, 4, paint=ft.Paint(style=ft.PaintingStyle.FILL, color=C["accent"])))
                    except:
                        pass
                        
        return ft.Container(
            content=ft.Column([
                ft.Text(chord_name, size=15, weight=ft.FontWeight.W_700, color=C["text"], text_align=ft.TextAlign.CENTER, font_family="Syne"),
                cv.Canvas(elements, width=c_width, height=c_height)
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6),
            padding=15,
            border=ft.border.all(1, C["border"]),
            border_radius=12,
            bgcolor=C["card"],
            shadow=ft.BoxShadow(blur_radius=10, color=ft.colors.with_opacity(0.1, C["accent"]), offset=ft.Offset(0, 4))
        )

    # ── Export Buttons ─────────────────────────────────────────────────
    def export_btn(label_txt, icon, color, on_click):
        return ft.OutlinedButton(
            content=ft.Row(
                [ft.Icon(icon, size=20, color=color), ft.Text(label_txt, size=14, color=color, weight=ft.FontWeight.W_700)],
                spacing=8,
                tight=True,
            ),
            style=ft.ButtonStyle(
                side=ft.BorderSide(2, ft.colors.with_opacity(0.8, color)),
                shape=ft.RoundedRectangleBorder(radius=12),
                padding=ft.padding.symmetric(14, 24),
                overlay_color=ft.colors.with_opacity(0.1, color),
                bgcolor=ft.colors.with_opacity(0.05, color),
            ),
            on_click=on_click,
            disabled=True,
        )

    save_chords_pdf_btn = export_btn("Salvar Cifras (PDF)", ft.icons.PICTURE_AS_PDF_ROUNDED, C["accent"], None)
    save_chords_txt_btn = export_btn("Salvar Acordes (TXT)", ft.icons.TEXT_SNIPPET_ROUNDED, C["muted"], None)

    export_row = ft.Row([save_chords_pdf_btn, save_chords_txt_btn], spacing=15, wrap=True, alignment=ft.MainAxisAlignment.END)

    # ── Snackbar helper ────────────────────────────────────────────────
    def snack(msg, color=None):
        page.open(ft.SnackBar(
            content=ft.Text(msg, color="#FFFFFF"),
            bgcolor=color or C["accent"],
            duration=3000,
        ))

    def get_base_name():
        if state["file_path"]:
            return Path(state["file_path"]).stem
        return "musica"

    # ── Save Chords TXT ────────────────────────────────────────────────
    save_chords_picker = ft.FilePicker()
    save_chords_picker.on_result = lambda e: _do_save_chords(e)
    page.overlay.append(save_chords_picker)

    def _do_save_chords(e: ft.FilePickerResultEvent):
        if e.path:
            path = e.path if e.path.endswith(".txt") else e.path + ".txt"
            try:
                exporter.export_chords_txt(state["chords"], state["key"], state["bpm"], path, state.get("lyrics", []))
                snack(f"Acordes salvos em {path}", C["accent3"])
            except Exception as ex:
                snack(f"Erro: {ex}", "#E74C3C")

    save_chords_txt_btn.on_click = lambda _: save_chords_picker.save_file(
        dialog_title="Salvar Acordes TXT",
        file_name=f"{get_base_name()} - Acordes.txt",
        allowed_extensions=["txt"],
    )

    # ── Save Chords PDF ────────────────────────────────────────────────
    save_chords_pdf_picker = ft.FilePicker()
    save_chords_pdf_picker.on_result = lambda e: _do_save_chords_pdf(e)
    page.overlay.append(save_chords_pdf_picker)

    def _do_save_chords_pdf(e: ft.FilePickerResultEvent):
        if e.path:
            path = e.path if e.path.endswith(".pdf") else e.path + ".pdf"
            try:
                exporter.export_chords_pdf(state["chords"], state["key"], state["bpm"], path, state.get("lyrics", []))
                snack(f"Cifra salva em {path}", C["accent"])
            except Exception as ex:
                snack(f"Erro: {ex}", "#E74C3C")

    save_chords_pdf_btn.on_click = lambda _: save_chords_pdf_picker.save_file(
        dialog_title="Salvar Cifra PDF",
        file_name=f"{get_base_name()} - Cifra.pdf",
        allowed_extensions=["pdf"],
    )

    # Removido build_chord_chip antigo, usando a cifra unificada agora

    # ── Analysis Logic ─────────────────────────────────────────────────
    def update_progress(msg, val):
        progress_label.value = msg
        progress_bar.value = val
        page.update()

    def run_analysis():
        state["analyzing"] = True
        analyze_btn.disabled = True
        progress_container.visible = True
        cifra_text_col.controls.clear()
        diagrams_row.controls.clear()
        page.update()

        try:
            update_progress("Carregando arquivo de áudio...", 0.1)
            result = analyzer.analyze(state["file_path"], progress_callback=update_progress)

            state["chords"] = result["chords"]
            state["key"] = result["key"]
            state["bpm"] = result["bpm"]
            state["lyrics"] = result.get("lyrics", [])

            update_progress("Montando interface...", 0.9)

            key_value.value = result["key"] or "?"
            bpm_value.value = str(int(result["bpm"])) if result["bpm"] else "?"
            chords_value.value = str(len(result["chords"]))

            # Build Cifra Text
            cifra_text_col.controls.clear()
            lines = exporter._align_chords_to_lyrics(result["chords"], result.get("lyrics", []))
            
            if not lines:
                chrono = exporter._chronological_chords(result["chords"])
                row_chords = []
                for ch in chrono:
                    row_chords.append(ch["chord"])
                    if len(row_chords) == 4:
                        lines.append("    ".join(row_chords))
                        lines.append("")
                        lines.append("")
                        row_chords = []
                if row_chords:
                    lines.append("    ".join(row_chords))

            for i, line in enumerate(lines):
                if line.strip() == "":
                    cifra_text_col.controls.append(ft.Container(height=8))
                elif i % 3 == 0: # Acorde
                    cifra_text_col.controls.append(ft.Text(line, font_family="JetBrains", size=15, color=C["accent"], weight=ft.FontWeight.BOLD))
                elif i % 3 == 1: # Letra
                    cifra_text_col.controls.append(ft.Text(line, font_family="JetBrains", size=15, color=C["text"]))

            # Build Diagrams
            diagrams_row.controls.clear()
            simplified = exporter._simplify_progression(result["chords"])
            unique_chords = []
            for ch in simplified:
                if ch not in unique_chords and ch != "N":
                    unique_chords.append(ch)
            
            for ch in unique_chords:
                diagrams_row.controls.append(build_chord_diagram_flet(ch))

            # Enable export
            save_chords_txt_btn.disabled = False
            save_chords_pdf_btn.disabled = False

            update_progress("✓  Análise concluída!", 1.0)
            time.sleep(1.5)
            progress_container.visible = False

        except Exception as ex:
            progress_label.value = f"Erro: {ex}"
            progress_bar.value = 0
            progress_bar.color = "#E74C3C"

        finally:
            state["analyzing"] = False
            analyze_btn.disabled = False
            page.update()

    def on_analyze(_):
        if state["analyzing"] or not state["file_path"]:
            return
        threading.Thread(target=run_analysis, daemon=True).start()

    analyze_btn.on_click = on_analyze

    # ── Layout ─────────────────────────────────────────────────────────
    left_panel = ft.Container(
        content=ft.Column(
            [
                card(
                    ft.Column(
                        [
                            heading("Arquivo de Entrada", size=15),
                            ft.Divider(height=1, color=C["border"]),
                            drop_zone,
                            analyze_btn,
                            progress_container,
                        ],
                        spacing=16,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                ),
                stats_row,
            ],
            spacing=16,
        ),
        width=380,
    )

    right_panel = ft.Column(
        [
            card(
                ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Icon(ft.icons.AUTO_AWESOME_ROUNDED, color=C["accent"], size=22),
                                heading("Cifra & Acordes", size=18),
                            ],
                            spacing=10,
                        ),
                        ft.Divider(height=1, color=C["border"]),
                        cifra_scroll,
                        ft.Divider(height=1, color=C["border"]),
                        export_row,
                    ],
                    spacing=12,
                ),
                height=None,
                expand=True,
                border_color=C["accent"]
            ),
        ],
        spacing=16,
        expand=True,
    )

    body = ft.Container(
        content=ft.Row(
            [left_panel, right_panel],
            spacing=20,
            vertical_alignment=ft.CrossAxisAlignment.START,
        ),
        padding=ft.padding.all(24),
        expand=True,
    )

    page.add(
        ft.Column(
            [header, body],
            spacing=0,
            expand=True,
        )
    )


ft.app(target=main)

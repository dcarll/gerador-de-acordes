import flet as ft
def main(page: ft.Page):
    fp = ft.FilePicker()
    page.overlay.append(fp)
    page.update()
    print("Success")
ft.app(target=main)

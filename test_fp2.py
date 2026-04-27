import flet as ft
def main(page: ft.Page):
    fp = ft.FilePicker()
    page.overlay.append(fp)
    page.update()
    
    def on_click(e):
        res = fp.pick_files()
        print("Picked:", res)
        
    page.add(ft.ElevatedButton("Pick", on_click=on_click))
    print("Success")
ft.app(target=main)

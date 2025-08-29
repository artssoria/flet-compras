import flet as ft
import sqlite3
from datetime import datetime

DB = "compras.db"

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )""")
    c.execute("""
    CREATE TABLE IF NOT EXISTS tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        negocio TEXT,
        fecha TEXT,
        total REAL,
        user_id INTEGER
    )""")
    c.execute("""
    CREATE TABLE IF NOT EXISTS compras (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        producto TEXT,
        cantidad INTEGER,
        precio REAL,
        subtotal REAL,
        ticket_id INTEGER
    )""")
    conn.commit()
    conn.close()

def main(page: ft.Page):
    page.title = "Gestor de Compras Flet"
    page.window_width = 500
    page.window_height = 700
    page.vertical_alignment = "start"
    page.scroll = "auto"

    # --- Tema y modo ---
    def set_theme(mode):
        if mode == "dark":
            page.theme_mode = "dark"
            page.bgcolor = ft.Colors.BLUE_GREY_900
            page.theme = ft.Theme(
                color_scheme=ft.ColorScheme(
                    primary=ft.Colors.CYAN_400,
                    secondary=ft.Colors.PINK_200,
                    surface=ft.Colors.BLUE_GREY_800,
                    background=ft.Colors.BLUE_GREY_900,
                    on_primary=ft.Colors.BLACK,
                    on_secondary=ft.Colors.BLACK,
                    on_surface=ft.Colors.WHITE,
                    on_background=ft.Colors.WHITE,
                )
            )
        else:
            page.theme_mode = "light"
            page.bgcolor = ft.Colors.CYAN_50
            page.theme = ft.Theme(
                color_scheme=ft.ColorScheme(
                    primary=ft.Colors.CYAN_600,
                    secondary=ft.Colors.PINK_400,
                    surface=ft.Colors.WHITE,
                    background=ft.Colors.CYAN_50,
                    on_primary=ft.Colors.WHITE,
                    on_secondary=ft.Colors.WHITE,
                    on_surface=ft.Colors.BLACK,
                    on_background=ft.Colors.BLACK,
                )
            )
        page.update()

    set_theme("light")

    def toggle_theme(e):
        set_theme("dark" if page.theme_mode == "light" else "light")

    # --- Estado ---
    page.session.set("user_id", None)
    page.session.set("ticket_id", None)

    def login_view():
        username = ft.TextField(label="Usuario", autofocus=True)
        password = ft.TextField(label="Contraseña", password=True)
        msg = ft.Text("", color="red")
        def do_login(e):
            conn = sqlite3.connect(DB)
            c = conn.cursor()
            c.execute("SELECT id, password FROM users WHERE username=?", (username.value,))
            row = c.fetchone()
            if row and row[1] == password.value:
                page.session.set("user_id", row[0])
                page.go("/compras")
            else:
                msg.value = "Usuario o contraseña incorrectos"
                page.update()
            conn.close()
        def go_register(e):
            page.go("/register")
        return ft.Container(
            ft.Column([
                ft.Row([
                    ft.Text("Iniciar sesión", size=24, weight="bold", expand=True),
                ], alignment="center"),
                username, password,
                ft.Row([
                    ft.ElevatedButton("Entrar", on_click=do_login),
                    ft.TextButton("Registrarse", on_click=go_register)
                ]),
                msg
            ], alignment="center", horizontal_alignment="center", spacing=10),
            padding=30,
            border_radius=16,
            bgcolor=ft.Colors.CYAN_50
        )

    def register_view():
        username = ft.TextField(label="Usuario", autofocus=True)
        password = ft.TextField(label="Contraseña", password=True)
        msg = ft.Text("", color="red")
        def do_register(e):
            conn = sqlite3.connect(DB)
            c = conn.cursor()
            try:
                c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username.value, password.value))
                conn.commit()
                msg.value = "Usuario registrado. Inicia sesión."
            except sqlite3.IntegrityError:
                msg.value = "El usuario ya existe"
            conn.close()
            page.update()
        def go_login(e):
            page.go("/")
        return ft.Container(
            ft.Column([
                ft.Row([
                    ft.Text("Registro", size=24, weight="bold", expand=True),
                ], alignment="center"),
                username, password,
                ft.Row([
                    ft.ElevatedButton("Registrarse", on_click=do_register),
                    ft.TextButton("Volver", on_click=go_login)
                ]),
                msg
            ], alignment="center", horizontal_alignment="center", spacing=10),
            padding=30,
            border_radius=16,
            bgcolor=ft.Colors.CYAN_50
        )

    def compras_view():
        user_id = page.session.get("user_id")
        if not user_id:
            page.go("/")
            return

        negocio = ft.TextField(label="Nombre del negocio", width=page.window_width-60)
        producto = ft.TextField(label="Producto", expand=True)
        cantidad = ft.TextField(label="Cantidad", width=80)
        precio = ft.TextField(label="Precio", width=100)
        compras_list = ft.Column(scroll="auto")
        total_text = ft.Text("Total: $0.00", size=20, weight="bold")
        msg = ft.Text("", color="green")

        edit_mode = {"active": False, "compra_id": None}

        def cargar_ticket():
            conn = sqlite3.connect(DB)
            c = conn.cursor()
            c.execute("SELECT id, negocio FROM tickets WHERE user_id=? ORDER BY id DESC LIMIT 1", (user_id,))
            row = c.fetchone()
            if row:
                page.session.set("ticket_id", row[0])
                negocio.value = row[1] or ""
            else:
                c.execute("INSERT INTO tickets (negocio, fecha, total, user_id) VALUES (?, ?, ?, ?)",
                          ("", datetime.now().isoformat(), 0, user_id))
                conn.commit()
                page.session.set("ticket_id", c.lastrowid)
            conn.close()

        def cargar_compras():
            compras_list.controls.clear()
            conn = sqlite3.connect(DB)
            c = conn.cursor()
            ticket_id = page.session.get("ticket_id")
            c.execute("SELECT id, producto, cantidad, precio, subtotal FROM compras WHERE ticket_id=?", (ticket_id,))
            total = 0
            for row in c.fetchall():
                compra_id, prod, cant, prec, sub = row
                total += sub
                compras_list.controls.append(
                    ft.Container(
                        ft.Row([
                            ft.Text(prod, expand=True, size=16),
                            ft.Text(str(cant), width=40, size=16),
                            ft.Text(f"${prec:.2f}", width=70, size=16),
                            ft.Text(f"${sub:.2f}", width=80, size=16),
                            ft.IconButton(ft.Icons.EDIT, icon_color=ft.Colors.BLUE_400, tooltip="Editar", on_click=lambda e, cid=compra_id: editar_compra(cid)),
                            ft.IconButton(ft.Icons.DELETE, icon_color=ft.Colors.PINK_400, tooltip="Eliminar", on_click=lambda e, cid=compra_id: eliminar_compra(cid))
                        ], alignment="center"),
                        padding=5,
                        border_radius=8,
                        bgcolor=ft.Colors.CYAN_100  # <--- SOLO ESTE COLOR, SIN with_opacity
                    )
                )
            total_text.value = f"Total: ${total:.2f}"
            # Actualiza total en ticket
            c.execute("UPDATE tickets SET total=? WHERE id=?", (total, ticket_id))
            conn.commit()
            conn.close()
            page.update()

        def agregar_compra(e):
            if not producto.value or not cantidad.value or not precio.value:
                msg.value = "Completa todos los campos"
                page.update()
                return
            try:
                cant = int(cantidad.value)
                prec = float(precio.value)
            except:
                msg.value = "Cantidad y precio deben ser numéricos"
                page.update()
                return
            sub = cant * prec
            conn = sqlite3.connect(DB)
            c = conn.cursor()
            ticket_id = page.session.get("ticket_id")
            c.execute("INSERT INTO compras (producto, cantidad, precio, subtotal, ticket_id) VALUES (?, ?, ?, ?, ?)",
                      (producto.value, cant, prec, sub, ticket_id))
            conn.commit()
            conn.close()
            producto.value = ""
            cantidad.value = ""
            precio.value = ""
            msg.value = "Producto agregado"
            cargar_compras()
            page.update()

        def editar_compra(compra_id):
            # Cargar datos en los campos
            conn = sqlite3.connect(DB)
            c = conn.cursor()
            c.execute("SELECT producto, cantidad, precio FROM compras WHERE id=?", (compra_id,))
            row = c.fetchone()
            conn.close()
            if row:
                producto.value = row[0]
                cantidad.value = str(row[1])
                precio.value = str(row[2])
                edit_mode["active"] = True
                edit_mode["compra_id"] = compra_id
                msg.value = "Editando producto"
                page.update()

        def actualizar_compra(e):
            if not producto.value or not cantidad.value or not precio.value:
                msg.value = "Completa todos los campos"
                page.update()
                return
            try:
                cant = int(cantidad.value)
                prec = float(precio.value)
            except:
                msg.value = "Cantidad y precio deben ser numéricos"
                page.update()
                return
            sub = cant * prec
            conn = sqlite3.connect(DB)
            c = conn.cursor()
            c.execute("UPDATE compras SET producto=?, cantidad=?, precio=?, subtotal=? WHERE id=?",
                      (producto.value, cant, prec, sub, edit_mode["compra_id"]))
            conn.commit()
            conn.close()
            producto.value = ""
            cantidad.value = ""
            precio.value = ""
            edit_mode["active"] = False
            edit_mode["compra_id"] = None
            msg.value = "Producto actualizado"
            cargar_compras()
            page.update()

        def cancelar_edicion(e):
            producto.value = ""
            cantidad.value = ""
            precio.value = ""
            edit_mode["active"] = False
            edit_mode["compra_id"] = None
            msg.value = "Edición cancelada"
            page.update()

        def eliminar_compra(compra_id):
            conn = sqlite3.connect(DB)
            c = conn.cursor()
            c.execute("DELETE FROM compras WHERE id=?", (compra_id,))
            conn.commit()
            conn.close()
            if edit_mode["active"] and edit_mode["compra_id"] == compra_id:
                cancelar_edicion(None)
            cargar_compras()

        def guardar_negocio(e):
            conn = sqlite3.connect(DB)
            c = conn.cursor()
            ticket_id = page.session.get("ticket_id")
            c.execute("UPDATE tickets SET negocio=? WHERE id=?", (negocio.value, ticket_id))
            conn.commit()
            conn.close()
            msg.value = "Negocio guardado"
            page.update()

        def finalizar_ticket(e):
            conn = sqlite3.connect(DB)
            c = conn.cursor()
            ticket_id = page.session.get("ticket_id")
            c.execute("UPDATE tickets SET fecha=? WHERE id=?", (datetime.now().isoformat(), ticket_id))
            conn.commit()
            # Crea nuevo ticket vacío
            c.execute("INSERT INTO tickets (negocio, fecha, total, user_id) VALUES (?, ?, ?, ?)",
                      ("", datetime.now().isoformat(), 0, user_id))
            conn.commit()
            page.session.set("ticket_id", c.lastrowid)
            conn.close()
            cargar_compras()
            msg.value = "Compra finalizada y guardada en historial"
            page.update()

        def ver_historial(e):
            page.go("/historial")

        def logout(e):
            page.session.set("user_id", None)
            page.session.set("ticket_id", None)
            page.go("/")

        cargar_ticket()
        cargar_compras()

        return ft.Container(
            ft.Column([
                ft.Row([
                    ft.Text("Compras", size=24, weight="bold", expand=True),
                    ft.IconButton(ft.Icons.LOGOUT, tooltip="Cerrar sesión", on_click=logout)
                ], alignment="center"),
                ft.Divider(),
                negocio,
                ft.Divider(),
                ft.Text("Agregar producto:", size=18, weight="bold"),
                ft.Row([
                    producto,
                ], alignment="center"),
                ft.Row([
                    cantidad,
                    precio,
                    ft.ElevatedButton(
                        "Actualizar" if edit_mode["active"] else "Agregar",
                        on_click=actualizar_compra if edit_mode["active"] else agregar_compra,
                        style=ft.ButtonStyle(padding=ft.padding.symmetric(horizontal=10, vertical=10))
                    ),
                    ft.TextButton("Cancelar", visible=edit_mode["active"], on_click=cancelar_edicion)
                ], alignment="center"),
                msg,
                ft.Divider(),
                ft.Text("Productos agregados:", size=16, weight="bold"),
                ft.Container(
                    compras_list,
                    height=220,
                    expand=False,
                    bgcolor=ft.Colors.CYAN_100,
                    border_radius=10,
                    padding=10
                ),
                total_text,
                ft.Divider(),
                ft.Container(
                    ft.Column([
                        ft.Row([
                            ft.ElevatedButton("Guardar negocio", on_click=guardar_negocio, expand=True),
                            ft.ElevatedButton("Finalizar y guardar compra", on_click=finalizar_ticket, expand=True),
                        ], alignment="center", vertical_alignment="center"),
                        ft.ElevatedButton("Historial de compras", on_click=ver_historial, style=ft.ButtonStyle(padding=ft.padding.symmetric(vertical=12)), expand=True),
                    ], horizontal_alignment="center", spacing=10),
                    padding=10
                ),
            ], scroll="auto", horizontal_alignment="center", spacing=8),
            padding=10,
            expand=True,
            bgcolor=ft.Colors.CYAN_50
        )

    def historial_view():
        user_id = page.session.get("user_id")
        if not user_id:
            page.go("/")
            return
        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("SELECT id, negocio, fecha, total FROM tickets WHERE user_id=? AND total>0 ORDER BY fecha DESC", (user_id,))
        rows = c.fetchall()
        conn.close()
        def ver_detalle(e, ticket_id):
            page.go(f"/detalle/{ticket_id}")
        historial = []
        for tid, neg, fecha, total in rows:
            historial.append(
                ft.Row([
                    ft.Text(neg, expand=True),
                    ft.Text(fecha.split("T")[0]),
                    ft.Text(f"${total:.2f}"),
                    ft.ElevatedButton("Ver detalle", on_click=lambda e, tid=tid: ver_detalle(e, tid))
                ], alignment="center")
            )
        def volver(e):
            page.go("/compras")
        return ft.Container(
            ft.Column([
                ft.Row([
                    ft.Text("Historial de compras", size=24, weight="bold", expand=True),
                ], alignment="center"),
                *historial,
                ft.ElevatedButton("Volver", on_click=volver)
            ], scroll="auto", spacing=10),
            padding=20,
            border_radius=16,
            bgcolor=ft.Colors.CYAN_50
        )

    def detalle_view(ticket_id):
        user_id = page.session.get("user_id")
        if not user_id:
            page.go("/")
            return
        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("SELECT negocio, fecha, total FROM tickets WHERE id=?", (ticket_id,))
        ticket = c.fetchone()
        c.execute("SELECT producto, cantidad, precio, subtotal FROM compras WHERE ticket_id=?", (ticket_id,))
        compras = c.fetchall()
        conn.close()
        def volver(e):
            page.go("/historial")
        return ft.Container(
            ft.Column([
                ft.Text("Detalle de la compra", size=24, weight="bold"),
                ft.Text(f"Negocio: {ticket[0]}"),
                ft.Text(f"Fecha: {ticket[1].split('T')[0]}"),
                ft.Text(f"Total: ${ticket[2]:.2f}"),
                ft.Divider(),
                ft.Text("Productos:", size=18),
                *[ft.Row([
                    ft.Text(prod, expand=True), ft.Text(str(cant)), ft.Text(f"${precio:.2f}"), ft.Text(f"${sub:.2f}")
                ]) for prod, cant, precio, sub in compras],
                ft.ElevatedButton("Volver", on_click=volver)
            ], scroll="auto", spacing=8),
            padding=20,
            border_radius=16,
            bgcolor=ft.Colors.CYAN_50
        )

    def route_change(route):
        page.views.clear()
        current_route = route.route
        if current_route == "/":
            page.views.append(ft.View("/", [login_view()]))
        elif current_route == "/register":
            page.views.append(ft.View("/register", [register_view()]))
        elif current_route == "/compras":
            page.views.append(ft.View("/compras", [compras_view()]))
        elif current_route == "/historial":
            page.views.append(ft.View("/historial", [historial_view()]))
        elif current_route.startswith("/detalle/"):
            ticket_id = int(current_route.split("/")[-1])
            page.views.append(ft.View(current_route, [detalle_view(ticket_id)]))
        page.update()

    page.on_route_change = route_change
    page.go(page.route)

if __name__ == "__main__":
    init_db()
    ft.app(target=main)
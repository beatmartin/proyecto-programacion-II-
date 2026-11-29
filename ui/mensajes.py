from tkinter import messagebox


def mostrar_error(titulo, exc):
    """Muestra el error sin cerrar la aplicación.

    Los ValueError vienen de validaciones (dominio, servicios o formularios) y
    ya traen un mensaje para el usuario. Cualquier otro error es inesperado.
    """
    if isinstance(exc, ValueError):
        messagebox.showerror(titulo, str(exc))
    else:
        messagebox.showerror(titulo, f"Ocurrió un error inesperado y la operación no se guardó.\n\nDetalle: {exc}")


def mostrar_info(titulo, mensaje):
    messagebox.showinfo(titulo, mensaje)

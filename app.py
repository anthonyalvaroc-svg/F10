import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox
import cv2
import pandas as pd
import pdfplumber


def seleccionar_archivos():
    """Abre ventanas gráficas para elegir la foto y el documento de inventario."""
    root = tk.Tk()
    root.withdraw()

    ruta_imagen = filedialog.askopenfilename(
        title="1. Selecciona la foto panorámica de la torre",
        filetypes=[("Imágenes", "*.jpg *.jpeg *.png *.bmp")],
    )
    if not ruta_imagen:
        return None, None

    ruta_datos = filedialog.askopenfilename(
        title="2. Selecciona el archivo de equipos (PDF F08, Excel o CSV)",
        filetypes=[("Documentos soportados", "*.pdf *.xlsx *.xls *.csv")],
    )
    if not ruta_datos:
        return None, None

    return ruta_imagen, ruta_datos


def leer_desde_pdf(ruta_pdf):
    """Extrae equipos EXISTENTE y NUEVA desde el formato F08 de ATP."""
    equipos = []
    with pdfplumber.open(ruta_pdf) as pdf:
        for pagina in pdf.pages:
            texto = pagina.extract_text()
            if not texto:
                continue
            for linea in texto.split("\n"):
                match = re.match(
                    r"^(\d+)\s+(EXISTENTE|NUEVA)\s+\S+\s+(RF|RRU|MW|TMA|GPS)\s+([\d.]+)\s+([\d.]+)",
                    linea.strip(),
                )
                if match:
                    item = match.group(1)
                    tipo = match.group(3)
                    altura = float(match.group(4))
                    azimuth = float(match.group(5))
                    lado = "IZQ" if azimuth >= 180 else "DER"
                    equipos.append({
                        "etiqueta": f"{tipo} {item}",
                        "altura": altura,
                        "lado": lado,
                    })
    return equipos


def leer_desde_tabla(ruta_tabla):
    """Extrae equipos desde Excel (.xlsx/.xls) o CSV con columnas estándar ATP."""
    ext = os.path.splitext(ruta_tabla)[1].lower()
    df = (
        pd.read_csv(ruta_tabla)
        if ext == ".csv"
        else pd.read_excel(ruta_tabla)
    )

    # Normalizar nombres de columnas (mayúsculas y sin espacios extra)
    df.columns = [str(c).strip().upper() for c in df.columns]

    equipos = []
    for _, fila in df.iterrows():
        status = str(fila.get("STATUS", "EXISTENTE")).strip().upper()
        if status not in ["EXISTENTE", "NUEVA"]:
            continue

        item = str(fila.get("ITEM", "")).strip()
        tipo = str(fila.get("TIPO EQUIPO", fila.get("TIPO", ""))).strip()
        etiqueta_directa = str(fila.get("ETIQUETA", "")).strip()

        etiqueta = (
            etiqueta_directa if etiqueta_directa else f"{tipo} {item}".strip()
        )
        if not etiqueta:
            continue

        altura = float(fila.get("ALTURA", 0) or 0)
        azimuth = float(
            fila.get("AZIMUTH (°)", fila.get("AZIMUTH", 0)) or 0
        )

        lado_col = str(fila.get("LADO", "")).strip().upper()
        lado = (
            lado_col
            if lado_col in ["IZQ", "DER"]
            else ("IZQ" if azimuth >= 180 else "DER")
        )

        equipos.append({
            "etiqueta": etiqueta,
            "altura": altura,
            "lado": lado,
        })
    return equipos


def cargar_equipos(ruta_datos):
    ext = os.path.splitext(ruta_datos)[1].lower()
    lista = (
        leer_desde_pdf(ruta_datos)
        if ext == ".pdf"
        else leer_desde_tabla(ruta_datos)
    )
    lista.sort(key=lambda x: x["altura"], reverse=True)
    return [[e["etiqueta"], e["lado"]] for e in lista]


def main():
    ruta_imagen, ruta_datos = seleccionar_archivos()
    if not ruta_imagen or not ruta_datos:
        print("Operación cancelada por el usuario.")
        return

    try:
        equipos = cargar_equipos(ruta_datos)
    except Exception as e:
        messagebox.showerror("Error al leer archivo", f"No se pudo procesar el documento:\n{e}")
        return

    if not equipos:
        messagebox.showwarning(
            "Sin datos",
            "No se encontraron equipos con estado EXISTENTE o NUEVA en el archivo.",
        )
        return

    img_original = cv2.imread(ruta_imagen)
    if img_original is None:
        messagebox.showerror("Error", "No se pudo abrir la imagen seleccionada.")
        return

    historial = []  # Guarda (x, y, etiqueta, lado) para permitir deshacer (Z)
    lado_manual = [None]  # Permite invertir lado con clic derecho

    def redibujar():
        lienzo = img_original.copy()
        for idx, (px, py, nombre, lado) in enumerate(historial):
            color_rojo = (0, 0, 255)
            largo_x = 130 + (idx % 3) * 35
            dx = -largo_x if lado == "IZQ" else largo_x
            dy = -25 + (idx % 4) * 12

            inicio = (px + dx, py + dy)
            punta = (px, py)

            cv2.arrowedLine(
                lienzo, inicio, punta, color_rojo, thickness=2, tipLength=0.12
            )
            tx = (
                inicio[0] - (len(nombre) * 11)
                if lado == "IZQ"
                else inicio[0] + 5
            )
            ty = inicio[1] + 5
            cv2.putText(
                lienzo,
                nombre,
                (tx, ty),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color_rojo,
                2,
            )

        # Barra superior informativa en pantalla
        idx_actual = len(historial)
        if idx_actual < len(equipos):
            lado_sig = lado_manual[0] if lado_manual[0] else equipos[idx_actual][1]
            texto_guia = f"[{idx_actual + 1}/{len(equipos)}] Clic en: {equipos[idx_actual][0]} (Lado: {lado_sig} - Clic Der. invierte)"
        else:
            texto_guia = "¡COMPLETADO! Presiona 'S' para guardar | 'Z' deshacer | 'R' reiniciar"

        cv2.rectangle(lienzo, (0, 0), (lienzo.shape[1], 36), (30, 30, 30), -1)
        cv2.putText(
            lienzo,
            texto_guia,
            (12, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
        )
        return lienzo

    def evento_mouse(evento, x, y, flags, param):
        idx_actual = len(historial)
        if evento == cv2.EVENT_LBUTTONDOWN and idx_actual < len(equipos):
            nombre, lado_default = equipos[idx_actual]
            lado_usar = lado_manual[0] if lado_manual[0] else lado_default
            historial.append((x, y, nombre, lado_usar))
            lado_manual[0] = None
            cv2.imshow("Etiquetador de Torre ATP", redibujar())

        elif evento == cv2.EVENT_RBUTTONDOWN and idx_actual < len(equipos):
            actual = lado_manual[0] if lado_manual[0] else equipos[idx_actual][1]
            lado_manual[0] = "IZQ" if actual == "DER" else "DER"
            cv2.imshow("Etiquetador de Torre ATP", redibujar())

    cv2.namedWindow("Etiquetador de Torre ATP", cv2.WINDOW_NORMAL)
    cv2.setMouseCallback("Etiquetador de Torre ATP", evento_mouse)
    cv2.imshow("Etiquetador de Torre ATP", redibujar())

    while True:
        tecla = cv2.waitKey(1) & 0xFF
        if tecla in [ord("s"), ord("S")]:
            # Guardar imagen sin la barra superior negra
            img_final = img_original.copy()
            for idx, (px, py, nombre, lado) in enumerate(historial):
                color_rojo = (0, 0, 255)
                largo_x = 130 + (idx % 3) * 35
                dx = -largo_x if lado == "IZQ" else largo_x
                dy = -25 + (idx % 4) * 12
                inicio = (px + dx, py + dy)
                cv2.arrowedLine(
                    img_final, inicio, (px, py), color_rojo, 2, tipLength=0.12
                )
                tx = (
                    inicio[0] - (len(nombre) * 11)
                    if lado == "IZQ"
                    else inicio[0] + 5
                )
                cv2.putText(
                    img_final,
                    nombre,
                    (tx, inicio[1] + 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color_rojo,
                    2,
                )

            root = tk.Tk()
            root.withdraw()
            ruta_guardado = filedialog.asksaveasfilename(
                title="Guardar imagen etiquetada",
                defaultextension=".jpg",
                initialfile="torre_etiquetada.jpg",
                filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png")],
            )
            if ruta_guardado:
                cv2.imwrite(ruta_guardado, img_final)
                messagebox.showinfo("Éxito", f"Imagen guardada en:\n{ruta_guardado}")
                break

        elif tecla in [ord("z"), ord("Z")]:
            if historial:
                historial.pop()
                lado_manual[0] = None
                cv2.imshow("Etiquetador de Torre ATP", redibujar())

        elif tecla in [ord("r"), ord("R")]:
            historial.clear()
            lado_manual[0] = None
            cv2.imshow("Etiquetador de Torre ATP", redibujar())

        elif tecla == 27:  # ESC
            break

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

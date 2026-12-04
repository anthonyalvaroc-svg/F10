# Etiquetador Automático de Equipos en Torre (ATP)

Herramienta en Python para agilizar el marcado de antenas (`RF`, `RRU`, `MW`, `TMA`, `GPS`) sobre fotografías panorámicas de torres de telecomunicaciones a partir de informes F08 en PDF o tablas en Excel/CSV.

## Características
- **Lectura automática:** Extrae ítems vigentes (`EXISTENTE` y `NUEVA`) directamente desde PDFs F08 o archivos `.xlsx`/`.csv`, ignorando equipos retirados.
- **Orden inteligente:** Ordena los equipos de mayor a menor altura para etiquetar la torre de arriba hacia abajo.
- **Controles interactivos:**
  - **Clic Izquierdo:** Coloca la flecha y el nombre del equipo en la posición seleccionada.
  - **Clic Derecho:** Invierte el lado de la flecha (`IZQ` / `DER`) antes de colocarla.
  - **Tecla `Z`:** Deshace la última etiqueta colocada.
  - **Tecla `R`:** Reinicia todo el lienzo.
  - **Tecla `S`:** Guarda la imagen limpia en formato `.jpg` o `.png`.

## Instalación
1. Clona este repositorio:
   ```bash
   git clone https://github.com
   cd etiquetador-torres-atp
   ```
2. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

## Uso
Ejecuta el programa:
```bash
python app.py
```
1. Selecciona la fotografía de la torre.
2. Selecciona el archivo de inventario (`.pdf`, `.xlsx` o `.csv`).
3. Haz clic sobre cada antena siguiendo la guía superior en pantalla y presiona `S` al finalizar.

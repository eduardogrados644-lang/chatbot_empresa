import os
import json
import csv

def _leer_texto_plano(ruta):
    with open(ruta, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read(), {}

def _leer_pdf(ruta):
    import pypdf
    texto = []
    with open(ruta, 'rb') as f:
        lector = pypdf.PdfReader(f)
        if lector.is_encrypted:
            raise ValueError("El PDF está protegido con contraseña.")
        for i, pagina in enumerate(lector.pages):
            t = pagina.extract_text()
            if t:
                texto.append(f"--- Pág {i+1} ---\n{t}")
        metadatos = {"total_paginas": len(lector.pages)}
    return "\n".join(texto), metadatos

def _leer_docx(ruta):
    import docx
    doc = docx.Document(ruta)
    parrafos = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n".join(parrafos), {"total_parrafos": len(doc.paragraphs)}

def _leer_xlsx(ruta):
    import openpyxl
    wb = openpyxl.load_workbook(ruta, data_only=True)
    contenido = []
    for hoja in wb.sheetnames:
        ws = wb[hoja]
        contenido.append(f"[Hoja: {hoja}]")
        for fila in ws.iter_rows(values_only=True):
            limpia = [str(c) for c in fila if c is not None]
            if limpia:
                contenido.append(" | ".join(limpia))
    return "\n".join(contenido), {"total_hojas": len(wb.sheetnames)}

def _leer_csv(ruta):
    lineas = []
    with open(ruta, 'r', encoding='utf-8', errors='ignore') as f:
        for fila in csv.reader(f):
            lineas.append(" | ".join(fila))
    return "\n".join(lineas), {}

def _leer_json(ruta):
    with open(ruta, 'r', encoding='utf-8', errors='ignore') as f:
        datos = json.load(f)
    return json.dumps(datos, ensure_ascii=False, indent=2), {}

# Diccionario que enlaza cada extensión con su función respectiva
EXTRACTORES = {
    '.txt': _leer_texto_plano,
    '.md': _leer_texto_plano,
    '.pdf': _leer_pdf,
    '.docx': _leer_docx,
    '.xlsx': _leer_xlsx,
    '.csv': _leer_csv,
    '.json': _leer_json
}

def procesar_documento_seguro(ruta_archivo: str) -> dict:
    """
    Procesa documentos admitidos y devuelve errores controlados
    cuando la ruta recibida no es válida.
    """
    try:
        ruta_archivo = os.fspath(ruta_archivo)
    except TypeError:
        return {
            "exito": False,
            "error": "La ruta del archivo debe ser una cadena o una ruta válida."
        }

    if not isinstance(ruta_archivo, str) or not ruta_archivo.strip():
        return {
            "exito": False,
            "error": "La ruta del archivo debe ser una cadena no vacía."
        }

    if not os.path.exists(ruta_archivo):
        return {"exito": False, "error": "El archivo no existe."}

    ext = os.path.splitext(ruta_archivo)[1].lower()
    if ext not in EXTRACTORES:
        return {"exito": False, "error": f"Formato no soportado: {ext}"}

    try:
        funcion_extractor = EXTRACTORES[ext]
        texto, metadatos = funcion_extractor(ruta_archivo)
        return {
            "exito": True,
            "archivo": os.path.basename(ruta_archivo),
            "extension": ext,
            "contenido": texto,
            "metadatos": metadatos
        }
    except Exception as e:
        return {
            "exito": False,
            "archivo": os.path.basename(ruta_archivo),
            "error": str(e)
        }

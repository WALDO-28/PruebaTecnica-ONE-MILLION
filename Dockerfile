# ── Etapa de build ────────────────────────────────────────────────────────────
# Usamos una imagen slim para reducir el tamaño final de la imagen
FROM python:3.12-slim

# Directorio de trabajo dentro del contenedor
WORKDIR /app

# Copiar solo requirements primero (aprovecha caché de capas de Docker)
# Si requirements.txt no cambia, Docker no reinstala las dependencias
COPY requirements.txt .

# Instalar dependencias sin caché de pip (reduce tamaño de imagen)
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el resto del código fuente
COPY . .

# Exponer el puerto donde corre uvicorn
EXPOSE 8000

# Comando de inicio: uvicorn con reload desactivado en producción
# --host 0.0.0.0 permite conexiones externas al contenedor
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

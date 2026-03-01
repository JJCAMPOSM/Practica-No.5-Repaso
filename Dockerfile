# Usamos una imagen oficial de Python 3.10 extra delgada (slim) para ahorrar espacio
FROM python:3.10-slim

# Definimos '/app' como el directorio principal dentro de nuestro contenedor
WORKDIR /app

# Copiamos primero el archivo requirements.txt para aprovechar la caché de Docker
COPY requirements.txt .

# Instalamos las librerías necesarias sin guardar caché local para que la imagen sea más pequeña
RUN pip install --no-cache-dir -r requirements.txt

# Copiamos el resto de nuestros archivos a /app en el contenedor
COPY main.py .

# Exponemos el puerto 8000 para que podamos comunicarnos con el contenedor cuando corra
EXPOSE 8000

# Indicamos qué comando se va a ejecutar cuando inicie el contenedor (Arrancar la API)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

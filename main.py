from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, EmailStr
from typing import List, Dict
from datetime import datetime

# Instanciamos la aplicación FastAPI
app = FastAPI(
    title="API Biblioteca Digital",
    description="API para gestionar una biblioteca virtual, ideal para estudiantes.",
    version="1.0.0"
)

# --- BASE DE DATOS EN MEMORIA ---
# Estructuras de datos simples para almacenar la información mientras el servidor esté en ejecución.
db_libros: Dict[int, dict] = {}
db_prestamos: Dict[int, dict] = {}
contador_libros = 1

# --- MODELOS PYDANTIC ---
# Pydantic nos ayuda a validar la información que recibe y envía la API.

class Usuario(BaseModel):
    # Nombre es obligatorio
    nombre: str = Field(..., min_length=1, description="Nombre del usuario que pide el libro")
    # Pydantic valida automáticamente el formato del correo
    correo: EmailStr = Field(..., description="Correo electrónico válido")

class LibroBase(BaseModel):
    # Longitud mínima de 2, máxima de 100
    nombre: str = Field(..., min_length=2, max_length=100, description="Título del libro")
    # Año mayor a 1450 y menor o igual al actual
    ano: int = Field(..., gt=1450, le=datetime.now().year, description="Año de publicación")
    # Páginas: número entero positivo mayor a 1
    paginas: int = Field(..., gt=1, description="Cantidad de páginas")

class LibroRegistro(LibroBase):
    # Para registrar, no pedimos el id ni el estado, ya que se generan automáticamente
    pass

class Libro(LibroBase):
    id: int
    # Estado solo acepta la palabra "disponible" o "prestado"
    estado: str = Field(pattern="^(disponible|prestado)$", description="Estado del libro")

class Prestamo(BaseModel):
    # Para registrar a quién se prestó
    usuario: Usuario

# --- ENDPOINTS (FUNCIONALIDADES DE LA API) ---

@app.post("/libros", status_code=status.HTTP_201_CREATED, response_model=Libro)
def registrar_libro(libro_ingresado: LibroRegistro):
    """
    Registrar un libro.
    Si faltan datos o no son válidos (ej. año muy bajo), lanzará automáticamente un 400 Bad Request.
    """
    global contador_libros
    
    # Creamos un nuevo diccionario que representa el libro con todos sus datos y estado "disponible"
    nuevo_libro = {
        "id": contador_libros,
        "nombre": libro_ingresado.nombre,
        "ano": libro_ingresado.ano,
        "paginas": libro_ingresado.paginas,
        "estado": "disponible" # Al registrarse, el libro siempre empieza como disponible
    }
    
    # Lo agregamos a nuestra memoria temporal
    db_libros[contador_libros] = nuevo_libro
    contador_libros += 1
    
    return nuevo_libro

@app.get("/libros", response_model=List[Libro])
def listar_libros():
    """
    Listar todos los libros disponibles y prestados.
    """
    # Devolvemos todos los valores del diccionario como una lista
    return list(db_libros.values())

@app.get("/libros/buscar", response_model=List[Libro])
def buscar_libro(nombre: str):
    """
    Buscar un libro por su nombre (búsqueda parcial).
    """
    # Filtramos la "base de datos"
    resultados = []
    for libro in db_libros.values():
        if nombre.lower() in libro["nombre"].lower():
            resultados.append(libro)
    return resultados

@app.post("/libros/{id_libro}/prestar", status_code=status.HTTP_201_CREATED)
def prestar_libro(id_libro: int, prestamo: Prestamo):
    """
    Registrar el préstamo de un libro a un usuario.
    """
    libro = db_libros.get(id_libro)
    
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado.")
        
    # Validamos si ya está prestado para devolver 409 Conflict
    if libro["estado"] == "prestado":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El libro ya se encuentra prestado.")
        
    # Actualizamos el estado a prestado
    libro["estado"] = "prestado"
    # Guardamos la relación del préstamo
    db_prestamos[id_libro] = prestamo.usuario.dict()
    
    return {"mensaje": f"Libro '{libro['nombre']}' prestado a {prestamo.usuario.nombre} exitosamente."}

@app.post("/libros/{id_libro}/devolver", status_code=status.HTTP_200_OK)
def devolver_libro(id_libro: int):
    """
    Marcar un libro como devuelto. Devuelve 200 OK en caso de éxito.
    """
    libro = db_libros.get(id_libro)
    
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado.")
        
    if libro["estado"] == "disponible":
        raise HTTPException(status_code=400, detail="El libro ya está disponible en la biblioteca.")
        
    # Cambiamos estado de vuelta a disponible
    libro["estado"] = "disponible"
    
    # También podemos borrar la referencia del préstamo
    if id_libro in db_prestamos:
        del db_prestamos[id_libro]
        
    return {"mensaje": f"Libro '{libro['nombre']}' ha sido devuelto correctamente."}

@app.delete("/prestamos/{id_libro}", status_code=status.HTTP_200_OK)
def eliminar_prestamo(id_libro: int):
    """
    Eliminar el registro de un préstamo de la base de datos.
    """
    if id_libro not in db_prestamos:
        # Devuelve 409 Conflict si se intenta eliminar un préstamo que no existe
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No existe un préstamo activo para este libro.")
        
    # Sacamos al usuario de la lista de préstamos
    usuario_borrado = db_prestamos.pop(id_libro)
    
    # Liberamos el libro, ya que eliminamos el registro
    if id_libro in db_libros:
        db_libros[id_libro]["estado"] = "disponible"
        
    return {"mensaje": f"Registro de préstamo de {usuario_borrado['nombre']} eliminado exitosamente."}

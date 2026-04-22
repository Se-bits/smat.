from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List

from . import models, schemas, crud
from .database import engine, get_db

models.Base.metadata.create_all(bind=engine)

# --- CONFIGURACIÓN DE METADATOS (Lab 4.2) ---
app = FastAPI(
    title="SMAT - Sistema de Monitoreo de Alerta Temprana",
    description="""
    API profesional para la gestión y monitoreo de desastres naturales.
    
    Desarrollado por: Sebastián Hurtado
    Institución: UNMSM - FISI - Ciencias de la Computación
    
    --Funcionalidades--
     Configuración: Registro de estaciones de monitoreo.
     Operaciones: Registro de lecturas de sensores.
     Reportes: Análisis histórico y cálculo de promedios.
     Auditoría: Filtra y retorna si supera lo determinado
     Resumen Ejecutivo: Visión de alto nivel del sistema SMAT
    """,
    version="1.0.1",
    contact={
        "name": "Soporte SMAT",
        "email": "sebastian.hurtadoc@unmsm.edu.pe",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    }
)

# --- CONFIGURACIÓN DE SEGURIDAD CORS (Lab 4.3) ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- ENDPOINTS CON TAGS ---

@app.post("/estaciones/", status_code=201, tags=["Configuración"])
# Agregué schemas. antes de EstacionCreate
def crear_estacion(estacion: schemas.EstacionCreate, db: Session = Depends(get_db)):
    """Registra una nueva estación en la base de datos."""
    #crud.py 
    return crud.crear_estacion(db=db, estacion=estacion)

@app.post("/lecturas/", status_code=201, tags=["Operaciones"])
# Agregué schemas. antes de LecturaCreate
def registrar_lectura(lectura: schemas.LecturaCreate, db: Session = Depends(get_db)):
    """Registra una lectura de sensor asociada a una estación."""
    estacion = db.query(models.EstacionDB).filter(models.EstacionDB.id == lectura.estacion_id).first()
    if not estacion:
        raise HTTPException(status_code=404, detail="Estación no existe")
    
    return crud.registrar_lectura(db=db, lectura=lectura)

@app.get("/estaciones/{id}/historial", tags=["Reportes Históricos"])
def obtener_historial(id: int, db: Session = Depends(get_db)):
    """Calcula el conteo y el promedio de lecturas de una estación."""
    estacion = db.query(models.EstacionDB).filter(models.EstacionDB.id == id).first()
    if not estacion:
        raise HTTPException(status_code=404, detail="Estación no encontrada")
    
    lecturas_db = db.query(models.LecturaDB).filter(models.LecturaDB.estacion_id == id).all()
    valores = [l.valor for l in lecturas_db]
    
    conteo = len(valores)
    promedio = sum(valores) / conteo if conteo > 0 else 0.0
    
    return {
        "estacion_id": id,
        "lecturas": valores,
        "conteo": conteo,
        "promedio": round(promedio, 2)
    }

# --- NUEVOS ENDPOINTS PARA EL RETO (PEGAR AL FINAL) ---

@app.get("/reportes/criticos", tags=["Auditoría"])
def obtener_criticos(umbral: float = 20.0, db: Session = Depends(get_db)):
    """
    **Descripción Técnica:**
    Filtra y retorna las lecturas que superan un valor crítico determinado.
    
    * **Funcionamiento del parámetro umbral:** Es un valor numérico opcional. 
    Si no se envía, el sistema asume **20.0** como límite de alerta. 
    Cualquier lectura mayor a este valor será considerada 'Crítica'.
    """
    criticos = db.query(models.LecturaDB).filter(models.LecturaDB.valor > umbral).all()
    return {
        "estado": "Auditoría de Riesgos",
        "umbral_aplicado": umbral,
        "total_criticos": len(criticos),
        "datos": criticos
    }

@app.get("/estaciones/stats", tags=["Resumen Ejecutivo"])
def obtener_stats(db: Session = Depends(get_db)):
    """
    **Descripción Técnica:**
    Proporciona una visión de alto nivel del sistema SMAT.
    
    **Resumen:**
    * Contabiliza el total de estaciones físicas desplegadas.
    * Indica el estado de salud del servicio de persistencia.
    """
    total_estaciones = db.query(models.EstacionDB).count()
    total_lecturas = db.query(models.LecturaDB).count()
    return {
        "entidad": "SMAT Global",
        "total_estaciones": total_estaciones,
        "total_lecturas_procesadas": total_lecturas,
        "estado_sistema": "Operativo / Saludable"
    }
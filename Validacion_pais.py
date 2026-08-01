import pandas as pd
from google.cloud import bigquery
from google.oauth2 import service_account
import csv
import datetime
import os
import pymysql as pp
import boto3
import mysql.connector
import json
import sys
import time

conexion = pp.connect(host='premise-prod.cmebrzxfmsvx.us-east-2.rds.amazonaws.com',
                     user='juan.melo',
                     password="u4agjZL8Fe8tSdFFzoL8u14A",
                     database='calidad',
                     port=3306,
                     ssl={'ssl_disabled': True})
cur1 = conexion.cursor()


def style_csv(ruta_archivo):
    try:
        # Leer el archivo original y reemplazar las comas por punto y coma
        with open(ruta_archivo, "r", encoding="utf-8") as file:
            contenido = file.read().replace(",", ";")

        # Guardar el contenido modificado en el mismo archivo original
        with open(ruta_archivo, "w", encoding="utf-8") as file:
            file.write(contenido)

        # Leer el archivo con el punto y coma como separador
        df = pd.read_csv(ruta_archivo, sep=";", engine="python")

        # Filtramos las columnas que realmente están en el archivo
        columnas_actuales = df.columns.tolist()

        # Ordenar por la columna 'Similitud_Coseno' si existe
        if "Similitud_Coseno" in columnas_actuales:
            df = df.sort_values(by="Similitud_Coseno", ascending=False)

        # Agregar la columna 'match' vacía si no existe
        if "match" not in columnas_actuales:
            df["match"] = ""

        # Sobrescribir el archivo original con el DataFrame procesado
        df.to_csv(ruta_archivo, index=False, sep=";", header=True)

        print(f"Archivo original sobrescrito y ordenado correctamente: {ruta_archivo}")

    except Exception as e:
        print(f"Ocurrió un error: {e}")


def guardar_csv(df, ruta):
    try:
        # Obtener el directorio base donde estarán Base Inicial, Base Objetivo y Result
        base_dir = os.path.dirname(os.path.dirname(ruta))
        result_dir = os.path.join(base_dir, "Result")
        
        # Crear las carpetas necesarias si no existen
        os.makedirs(os.path.dirname(ruta), exist_ok=True)  # Crea Base Inicial/Base Objetivo
        os.makedirs(result_dir, exist_ok=True)  # Crea Result

        # Guardar el archivo CSV
        df.to_csv(ruta, index=False)
        print(f"Archivo guardado exitosamente en: {ruta}")
    except Exception as e:
        print(f"Error al guardar el archivo csv: {e}")

def crear_insumo():
    nombre_archivo_csv1 = r'C:\Users\Alexander.Triana\Documents\Postobon\Validacion_pais\validacion_pais.csv'  

    consulta_sql1="""
    SELECT
        a.id_tabla,
        a.llave,
        COALESCE(a.Municipio,a.ciudad_geo) AS CiudadPostobon,
        b.Ciudad AS CiudadPremise,
        a.Negocio,
        b.NombreEstablecimiento,
        a.Dirección,
        b.Direcci_n,
        a.fecha_asignacion_idEst,
        CAST((acos(sin(radians(SUBSTRING_INDEX(GPS,";",1))) * sin(radians(IF(LENGTH(latitud_geo)>0,latitud_geo,REPLACE(latitud_geo,",",".")))) + 
        cos(radians(SUBSTRING_INDEX(GPS,";",1))) * cos(radians(IF(LENGTH(latitud_geo)>0,latitud_geo,REPLACE(latitud_geo,",",".")))) * 
        cos(radians(SUBSTRING_INDEX(GPS,";",-1)) - radians(IF(LENGTH(longitud_geo)>0,longitud_geo,REPLACE(longitud_geo,",",""))))) * 6378)*1000 AS UNSIGNED) as 
        DistanceMetros
    FROM
        storeMaster.master_postobon a
    JOIN storeMaster.master_meiko b ON a.idEstablecimiento = b.idEstablecimiento
    WHERE
        a.idEstablecimiento>0
        AND COALESCE(a.ciudad_geo, a.Municipio)<> b.Ciudad
        AND a.llave NOT IN (SELECT DISTINCT CodigoPostobon FROM depuraciones.tmp_pdv_match_check);

    """

    df1 = pd.read_sql_query(consulta_sql1, conexion)
    guardar_csv(df1, nombre_archivo_csv1)

    print("Bases Importadas Correctamente")
    style_csv(nombre_archivo_csv1)

crear_insumo()

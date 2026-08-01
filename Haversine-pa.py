import pandas as pd
from google.cloud import bigquery
from google.oauth2 import service_account
import csv
import datetime
import os
from google.auth.exceptions import GoogleAuthError
import subprocess
import sys
sys.path.append(r"C:\Users\Alexander.Triana\Documents\Modulos")

from style_csv import style_csv  # Ahora puedes importar la función desde style_csv.py

# Usar la función
ruta = r"C:\Users\Alexander.Triana\Documents\Modulos\style_csv.py"

while True:
    try:
        # Especifica el ID de tu proyecto de Google Cloud
        project_id = 'premise-prod'

        # Crea un cliente de BigQuery utilizando las credenciales de gcloud y el proyecto especificado
        client = bigquery.Client(project=project_id)

        folder = '03.Cartago'
        # Valor que deseas pasar como parámetro
            
        am_objetivo_valor = 'Cartago'
        am_inicial_valor = 'CARTAGO'
        mes = '11.Noviembre'

        # Modifica la consulta con un marcador de posición
        query = f"""

        SELECT 
        REPLACE(a.submission_id,",","-") AS id_objetivo,
        ROW_NUMBER() OVER() AS codigo_objetivo,
        a.place_name AS nombre_objetivo,
        a.metropolitan_area AS direccion_objetivo,
        a.microzone AS microzona_objetivo,
        a.metropolitan_area AS comodin_objetivo,
        a.lat,
        a.lon
        from `premise-prod.mps_pa.pa_place_demographics` a
        LEFT JOIN `premise-prod.mps_pa.femsa_pa_dimensions` e ON a.place_id = e.place_id AND a.cycle = e.cycle
        WHERE a.submission_id NOT IN (SELECT submission_ids FROM premise-prod.pos_match_mps.pa_femsa_match)
        AND a.lat BETWEEN -90 AND 90
        AND a.lon BETWEEN -180 AND 180
        -- AND a.cycle = "2025-02-01"
        """

        # Configura el parámetro con el valor
        query_params = [
            bigquery.ScalarQueryParameter("am_objetivo", "STRING", am_objetivo_valor)
        ]

        # Configura el job con los parámetros
        job_config = bigquery.QueryJobConfig(
            query_parameters=query_params
        )

        # Ejecuta la consulta con la configuración del job
        query_job = client.query(query, job_config=job_config)

        # Itera sobre los resultados
        for row in query_job:
            print(row)


        # Obtiene los resultados de la consulta en formato JSON
        results_json = [dict(row) for row in query_job]

        # Convierte los resultados en un DataFrame de pandas
        df = pd.DataFrame(results_json)

        # Ahora puedes trabajar con df como un DataFrame de pandas
        print(df)

        nombre_archivo_csv1 = fr'C:\Users\Alexander.Triana\Documents\Femsa\Haversine\objetivo.csv'

        df.to_csv(nombre_archivo_csv1, index=False)

        ######################### Genera Base Inicial ##########################
        # Modifica la consulta con un marcador de posición
        query = F"""
        
        SELECT
        codigo_pdv AS client_code,
        COALESCE(nombre_de_cliente,"SIN NOMBRE") AS client_name,
        direccion_2 AS meiko_address,
        COALESCE(coordenada_y) AS lat,
        COALESCE(coordenada_x) AS lon,
        -- latitud_geo as lat,
        -- longitud_geo as lon,
        provincia_zona
        FROM
        `premise-prod.store_master.master_kof_pa` a
        WHERE
        cast (codigo_pdv as string) NOT IN (SELECT femsa_code_match FROM premise-prod.pos_match_mps.pa_femsa_match)
        AND COALESCE(coordenada_y, 0) BETWEEN -90 AND 90  -- Verificado que sea el mismo nombre
        AND COALESCE(coordenada_x, 0) BETWEEN -180 AND 180  -- Verificado que sea el mismo nombre           
        """

        

        print(50*"*")
        print(query)
        # Configura el parámetro con el valor
        query_params = [
            bigquery.ScalarQueryParameter("am_inicial", "STRING", am_inicial_valor)
        ]       

        # Configura el job con los parámetros
        job_config = bigquery.QueryJobConfig(
            query_parameters=query_params
        )

        # Ejecuta la consulta con la configuración del job
        query_job = client.query(query, job_config=job_config)

        # Itera sobre los resultados
        for row in query_job:
            print(row)


        # Obtiene los resultados de la consulta en formato JSON
        results_json = [dict(row) for row in query_job]

        # Convierte los resultados en un DataFrame de pandas
        df = pd.DataFrame(results_json)

        # Ahora puedes trabajar con df como un DataFrame de pandas
        print(df)

        nombre_archivo_csv2 = fr'C:\Users\Alexander.Triana\Documents\Femsa\Haversine\inicial.csv'

        df.to_csv(nombre_archivo_csv2, index=False)
        break
    except GoogleAuthError as e:
        print("Error de autenticación: Reauthentication is needed.")
        # Comando que deseas ejecutar
        comando = "gcloud auth application-default login"

        # Ejecutar el comando
        resultado = subprocess.run(comando, shell=True, text=True, capture_output=True)

        # Imprimir la salida del comando
        print("Salida:", resultado.stdout)

        # Imprimir posibles errores
        if resultado.stderr:
            print("Error:", resultado.stderr)


def Haversine():
    import pandas as pd
    from haversine import haversine
    import Levenshtein
    from fuzzywuzzy import fuzz
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    from sklearn.metrics.pairwise import linear_kernel
    import textdistance


    # Rutas de los archivos CSV
    ruta_base_inicial = fr'C:\Users\Alexander.Triana\Documents\Femsa\Haversine\inicial.csv'
    ruta_base_objetivo = fr'C:\Users\Alexander.Triana\Documents\Femsa\Haversine\objetivo.csv'

    print("Ejecutando Haversine.....")

    # Leer los archivos CSV y cargar en DataFrames
    df_base_inicial = pd.read_csv(ruta_base_inicial, delimiter=",",encoding='latin1')
    df_base_objetivo = pd.read_csv(ruta_base_objetivo,delimiter=",", encoding='latin1')


    # Convertir las columnas 'lat' y 'lon' a tipos numéricos en ambos DataFrames
    df_base_inicial['lat'] = pd.to_numeric(df_base_inicial['lat'], errors='coerce')
    df_base_inicial['lon'] = pd.to_numeric(df_base_inicial['lon'], errors='coerce')

    df_base_objetivo['lat'] = pd.to_numeric(df_base_objetivo['lat'], errors='coerce')
    df_base_objetivo['lon'] = pd.to_numeric(df_base_objetivo['lon'], errors='coerce')

    df_base_objetivo['id_objetivo'] = df_base_objetivo['id_objetivo'].astype(str)



    def encontrar_codigo_cercano(row, df_base_inicial):
        coordenadas_objetivo = (row['lat'], row['lon'])
        
        # Calcular la distancia haversine a todos los puntos en la base inicial y obtener el más cercano
        df_base_inicial['distancia'] = df_base_inicial.apply(
            lambda x: haversine(coordenadas_objetivo, (x['lat'], x['lon'])),
            axis=1
        )
        
        # Eliminar filas con NaN en la columna de distancia
        df_base_inicial = df_base_inicial.dropna(subset=['distancia'])

        # Si hay filas restantes, obtenemos la fila con la distancia mínima
        if not df_base_inicial.empty:
            fila_min_distancia = df_base_inicial.loc[df_base_inicial['distancia'].idxmin()]
            client_code = fila_min_distancia['client_code'] if fila_min_distancia['client_code'] is not None else 0
            return client_code, fila_min_distancia['distancia']*100, fila_min_distancia['client_name'], fila_min_distancia['meiko_address']
        else:
            # Si todas las distancias eran NaN, devolver valores predeterminados o manejar el caso
            return 0, 0, 'Desconocido', 'Desconocida'

        fila_min_distancia = df_base_inicial.loc[df_base_inicial['distancia'].idxmin()]
        
        return fila_min_distancia['client_code'], fila_min_distancia['distancia']*100, fila_min_distancia['client_name'], fila_min_distancia['meiko_address']

    # Aplicar la función para encontrar el client_code más cercano y la distancia
    df_base_objetivo[['client_code_cercano', 'distancia_metros', 'client_name', 'meiko_address']] = df_base_objetivo.apply(
        lambda x: encontrar_codigo_cercano(x, df_base_inicial),
        axis=1,
        result_type='expand'
    )

    # Eliminar duplicados basados en 'id_objetivo'
    df_base_objetivo = df_base_objetivo.drop_duplicates(subset=['id_objetivo'])


    # Reorganizar el orden de las columnas
    column_order = ['id_objetivo', 'codigo_objetivo', 'nombre_objetivo', 'client_name', 'lat', 'lon','client_code_cercano','distancia_metros']
    df_base_objetivo = df_base_objetivo[column_order]
    df_base_objetivo['nombre_objetivo'] = df_base_objetivo['nombre_objetivo'].astype(str)
    df_base_objetivo['client_name'] = df_base_objetivo['client_name'].astype(str)
    # Función para calcular la similitud entre dos cadenas de texto
    def calcular_similitud(texto1, texto2):
        return fuzz.ratio(texto1, texto2)
        

    # Aplicar la función para calcular la similitud y agregar la columna 'similitud'
    df_base_objetivo['similitud_fuzy'] = df_base_objetivo.apply(
        lambda x: calcular_similitud(x['nombre_objetivo'], x['client_name']),
        axis=1
    )

    # Función para calcular la similitud utilizando la distancia de Levenshtein
    def calcular_similitud_levenshtein(texto1, texto2):
        texto1=str(texto1)
        texto2=str(texto2)
        max_len = max(len(texto1), len(texto2))
            

        if max_len == 0:
            return 100  # Si ambas cadenas son vacías, consideramos que son 100% similares
        else:
            return (1 - Levenshtein.distance(texto1, texto2) / max_len) * 100

    # Aplicar la función para calcular la similitud y agregar la columna 'similitud'
    df_base_objetivo['similitud_lev'] = df_base_objetivo.apply(
        lambda x: calcular_similitud_levenshtein(x['nombre_objetivo'], x['client_name']),
        axis=1
    )

    def calcular_similitud(texto1, texto2):
        vectorizer = TfidfVectorizer()
        tfidf_matrix = vectorizer.fit_transform([texto1, texto2])
        similarity_matrix = cosine_similarity(tfidf_matrix, tfidf_matrix)
        vectorizer = TfidfVectorizer(stop_words=None)  # Esto incluye todas las palabras
        return similarity_matrix[0, 1]

    # Crear una nueva columna con la similitud coseno
    df_base_objetivo['Similitud_Coseno'] = df_base_objetivo.apply(lambda row: calcular_similitud(row['nombre_objetivo'], row['client_name']), axis=1)

    # Convertir la similitud a porcentaje (0-100)
    df_base_objetivo['Similitud_Coseno'] = (df_base_objetivo['Similitud_Coseno'] * 100).round(2)

    df_base_objetivo['similitud_fuzy'] = df_base_objetivo['similitud_fuzy'].astype(int)
    df_base_objetivo['similitud_lev'] = df_base_objetivo['similitud_lev'].astype(int)
    df_base_objetivo['codigo_objetivo'] = df_base_objetivo['codigo_objetivo'].fillna(0).astype(int)
    df_base_objetivo['client_code_cercano'] = df_base_objetivo['client_code_cercano'].astype(int)
    df_base_objetivo['distancia_metros'] = df_base_objetivo['distancia_metros'].astype(int)
    df_base_objetivo['Similitud_Coseno'] = df_base_objetivo['Similitud_Coseno'].astype(int)



    ####################### Registros Posibles Match ########################

    # Definir el rango
    rango_inicio = 40
    rango_fin = 100


    # Filtrar el DataFrame según la condición del rango
    condicion_rango = df_base_objetivo['Similitud_Coseno'].between(rango_inicio, rango_fin, inclusive='both')
    df_filtrado = df_base_objetivo[condicion_rango]



    ####################### Registros Posibles Match CodigoCliente ########################

    # Contar las filas donde 'codigo_objetivo' y 'client_code_cercano' son iguales
    conteo_igualdad = (df_base_objetivo['codigo_objetivo'] == df_base_objetivo['client_code_cercano']).sum()


    # Imprimir el conteo de filas que cumplen con las condiciones
    conteo = df_filtrado.shape[0]

    print("")
    print(f"------------------- Resultado Ejecución Match -----------------")
    print("")
    print(f"Registros Match por Distancia + Similitud Texto: {conteo} PDV")
    print(f"Registros Match por Distancia + CodigoCliente: {conteo_igualdad} PDV")

    # Guardar el DataFrame resultante en un archivo CSV
    df_base_objetivo.to_csv(fr'C:\Users\Alexander.Triana\Documents\Femsa\Haversine\result_pa.csv', index=False)

Haversine()
style_csv(r'C:\Users\Alexander.Triana\Documents\Femsa\Haversine\result_pa.csv')

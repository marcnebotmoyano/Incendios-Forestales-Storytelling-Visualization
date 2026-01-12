import pandas as pd
import numpy as np
from pyproj import Transformer

def clean_incendios_data(input_file, output_file):
    print(f"Cargando datos desde {input_file}...")
    
    if input_file.endswith('.csv'):
        df = pd.read_csv(input_file, sep=',', quotechar='"', dtype={'Huso': str, 'Datum': str})
    else:
        df = pd.read_excel(input_file, dtype={'Huso': str, 'Datum': str})

    print(f"Datos originales: {df.shape[0]} filas, {df.shape[1]} columnas.")

    numeric_cols = [
        'SuperficieArbolada', 'SuperficieNoArbolada', 
        'SuperficieTotalForestal', 'SuperficieAgricola', 
        'OtrasSuperficiesNoforestales', 'CoordenadaX', 'CoordenadaY'
    ]
    
    for col in numeric_cols:
        if col in df.columns and df[col].dtype == 'object':
            df[col] = df[col].str.replace('.', '', regex=False).str.replace(',', '.', regex=False)
        df[col] = pd.to_numeric(df[col], errors='coerce')

    if 'Detectado' in df.columns and 'Extinguido' in df.columns:
        df['Detectado'] = pd.to_datetime(df['Detectado'], dayfirst=True, errors='coerce')
        df['Extinguido'] = pd.to_datetime(df['Extinguido'], dayfirst=True, errors='coerce')
        
        df['Duracion_minutos'] = (df['Extinguido'] - df['Detectado']).dt.total_seconds() / 60
        print("Variables temporales creadas: Duracion_minutos")

    print("Iniciando conversión de coordenadas UTM a Lat/Lon...")
    
    def convert_utm(row):
        try:
            x = row['CoordenadaX']
            y = row['CoordenadaY']
            huso = int(row['Huso']) if pd.notnull(row['Huso']) else 30
            datum = str(row['Datum']).upper() if pd.notnull(row['Datum']) else 'ETRS89'
            
            if huso == 28: 
                epsg = 4083
            elif 'WGS84' in datum:
                epsg = 32600 + huso
            else:
                epsg = 25800 + huso

            # Crear transformador
            trans = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
            lon, lat = trans.transform(x, y)
            return pd.Series([lat, lon])
        except Exception:
            return pd.Series([None, None])

    if 'CoordenadaX' in df.columns:
        df[['Latitud', 'Longitud']] = df.apply(convert_utm, axis=1)
        validos = df['Latitud'].notnull().sum()
        print(f"Coordenadas convertidas exitosamente: {validos} de {len(df)}")

    df.to_csv(output_file, index=False)
    print(f"Archivo limpio guardado en: {output_file}")

input_filename = '../dataset/incendios_2021.xlsx' 

clean_incendios_data(input_filename, 'incendios_2021_clean.csv')
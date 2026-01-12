"""
Script de Enriquecimiento de Excel de Prospección Comercial
Transforma el listado de empresas en una herramienta de prospección profesional.
"""
import os
import sys
import re
import pandas as pd
from datetime import datetime

# Añadir utils al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'utils'))

from cif_validator import validate_cif
from cp_comarca import get_comarca
from lead_scorer import calculate_score, get_priority


def load_excel(filepath: str) -> pd.DataFrame:
    """Carga el Excel de empresas."""
    print(f'Cargando {filepath}...')

    if filepath.endswith('.xlsx'):
        df = pd.read_excel(filepath)
    else:
        df = pd.read_csv(filepath, sep=';', encoding='utf-8-sig')

    print(f'  {len(df)} empresas cargadas')
    return df


def validate_cifs(df: pd.DataFrame) -> pd.DataFrame:
    """Valida todos los CIFs."""
    print('Validando CIFs...')

    def check_cif(cif):
        if pd.isna(cif) or not cif:
            return None
        return validate_cif(str(cif))

    df['cif_valido'] = df['cif'].apply(check_cif)

    valid = df['cif_valido'].sum()
    invalid = (df['cif_valido'] == False).sum()
    missing = df['cif_valido'].isna().sum()

    print(f'  Válidos: {valid} | Inválidos: {invalid} | Sin CIF: {missing}')
    return df


def add_comarcas(df: pd.DataFrame) -> pd.DataFrame:
    """Añade la comarca basada en código postal."""
    print('Añadiendo comarcas...')

    df['comarca'] = df['codigo_postal'].apply(get_comarca)

    comarcas = df['comarca'].value_counts()
    print(f'  Comarcas encontradas: {len(comarcas)}')
    for comarca, count in comarcas.head(5).items():
        print(f'    {comarca}: {count}')

    return df


def normalize_phone(phone) -> str:
    """Normaliza un teléfono español."""
    if pd.isna(phone) or not phone:
        return None

    phone = re.sub(r'[^\d]', '', str(phone))

    if len(phone) == 9 and phone[0] in '679':
        return f'{phone[:3]} {phone[3:6]} {phone[6:]}'

    return phone if phone else None


def normalize_data(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza datos del DataFrame."""
    print('Normalizando datos...')

    # Normalizar teléfonos
    if 'telefono' in df.columns:
        df['telefono'] = df['telefono'].apply(normalize_phone)

    # Normalizar localidades
    if 'localidad' in df.columns:
        df['localidad'] = df['localidad'].apply(
            lambda x: str(x).upper().strip() if pd.notna(x) else None
        )

    # Normalizar webs
    if 'web' in df.columns:
        def clean_web(w):
            if pd.isna(w) or not w:
                return None
            w = str(w).strip().lower()
            w = re.sub(r'^https?://', '', w)
            w = re.sub(r'^www\.', '', w)
            w = w.rstrip('/')
            return w if w else None

        df['web'] = df['web'].apply(clean_web)

    print('  Datos normalizados')
    return df


def scrape_emails(df: pd.DataFrame, max_workers: int = 10) -> pd.DataFrame:
    """Scrape emails de las webs de empresas."""
    print('Scrapeando emails de webs...')

    from email_scraper import scrape_emails_batch

    # Filtrar empresas con web
    webs = df[df['web'].notna()]['web'].tolist()
    print(f'  {len(webs)} empresas con web')

    if not webs:
        df['email'] = None
        return df

    def progress(done, total, url, email):
        if done % 50 == 0 or done == total:
            pct = done * 100 // total
            found = sum(1 for e in results.values() if e)
            print(f'    [{done}/{total}] {pct}% - {found} emails encontrados')

    results = {}

    def progress(done, total, url, email):
        nonlocal results
        results[url] = email
        if done % 100 == 0 or done == total:
            pct = done * 100 // total
            found = sum(1 for e in results.values() if e)
            print(f'    [{done}/{total}] {pct}% - {found} emails encontrados')

    results = scrape_emails_batch(webs, max_workers=max_workers, progress_callback=progress)

    # Añadir emails al DataFrame
    df['email'] = df['web'].apply(lambda w: results.get(w) if pd.notna(w) else None)

    found = df['email'].notna().sum()
    print(f'  Emails encontrados: {found}/{len(webs)} ({found*100//len(webs)}%)')

    return df


def calculate_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula scores y prioridades."""
    print('Calculando scores...')

    # CNAEs target para Catalonia Ceramic (materiales construcción)
    target_cnaes = ['4333', '4322', '4334', '4331']  # Revestimientos, fontanería, pintura, revocamiento

    df['score'] = df.apply(
        lambda row: calculate_score(row.to_dict(), target_cnaes),
        axis=1
    )
    df['prioridad'] = df['score'].apply(get_priority)

    # Estadísticas
    priorities = df['prioridad'].value_counts()
    print('  Distribución de prioridades:')
    for prio in ['HOT', 'WARM', 'COLD', 'SKIP']:
        count = priorities.get(prio, 0)
        pct = count * 100 // len(df)
        print(f'    {prio}: {count} ({pct}%)')

    return df


def add_commercial_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Añade columnas para seguimiento comercial."""
    print('Añadiendo columnas comerciales...')

    df['estado_contacto'] = 'Pendiente'
    df['fecha_contacto'] = None
    df['proximo_contacto'] = None
    df['notas'] = None
    df['comercial_asignado'] = None

    return df


def reorder_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Reordena columnas para mejor usabilidad."""

    # Orden deseado
    column_order = [
        'prioridad', 'score', 'nombre', 'cif', 'cif_valido',
        'telefono', 'email', 'web',
        'direccion', 'codigo_postal', 'localidad', 'comarca',
        'cnae', 'empleados', 'capital_social', 'antiguedad_anos', 'estado',
        'estado_contacto', 'fecha_contacto', 'proximo_contacto', 'notas', 'comercial_asignado',
    ]

    # Añadir columnas que existen
    final_order = [c for c in column_order if c in df.columns]

    # Añadir columnas restantes
    remaining = [c for c in df.columns if c not in final_order]
    final_order.extend(remaining)

    return df[final_order]


def save_excel_with_format(df: pd.DataFrame, filepath: str):
    """Guarda Excel con formato profesional."""
    print(f'Guardando Excel con formato...')

    from openpyxl import load_workbook
    from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.utils import get_column_letter

    # Ordenar por score descendente
    df = df.sort_values('score', ascending=False)

    # Guardar Excel básico
    df.to_excel(filepath, sheet_name='Empresas', index=False, engine='openpyxl')

    # Abrir y formatear
    wb = load_workbook(filepath)
    ws = wb.active

    # Crear tabla Excel
    table_ref = f'A1:{get_column_letter(len(df.columns))}{len(df) + 1}'
    tab = Table(displayName='Empresas', ref=table_ref)
    style = TableStyleInfo(
        name='TableStyleMedium9',
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False
    )
    tab.tableStyleInfo = style
    ws.add_table(tab)

    # Colores para prioridades
    fill_hot = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')  # Verde claro
    fill_warm = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')  # Amarillo
    fill_cold = PatternFill(start_color='FFDCA8', end_color='FFDCA8', fill_type='solid')  # Naranja claro
    fill_skip = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')  # Rojo claro

    # Encontrar columna de prioridad
    prio_col = None
    for col_idx, col in enumerate(df.columns, 1):
        if col == 'prioridad':
            prio_col = col_idx
            break

    # Aplicar colores a filas según prioridad
    if prio_col:
        for row_idx in range(2, len(df) + 2):
            cell = ws.cell(row=row_idx, column=prio_col)
            prio = cell.value

            if prio == 'HOT':
                fill = fill_hot
            elif prio == 'WARM':
                fill = fill_warm
            elif prio == 'COLD':
                fill = fill_cold
            else:
                fill = fill_skip

            # Colorear toda la fila (primeras columnas importantes)
            for col in range(1, min(8, len(df.columns) + 1)):
                ws.cell(row=row_idx, column=col).fill = fill

    # Ajustar anchos de columna
    column_widths = {
        'prioridad': 10,
        'score': 8,
        'nombre': 35,
        'cif': 12,
        'cif_valido': 10,
        'telefono': 14,
        'email': 30,
        'web': 25,
        'direccion': 30,
        'codigo_postal': 10,
        'localidad': 20,
        'comarca': 18,
        'cnae': 8,
        'empleados': 10,
        'capital_social': 15,
        'antiguedad_anos': 12,
        'estado': 12,
        'estado_contacto': 14,
        'fecha_contacto': 14,
        'proximo_contacto': 14,
        'notas': 40,
        'comercial_asignado': 18,
    }

    for col_idx, col_name in enumerate(df.columns, 1):
        width = column_widths.get(col_name, 15)
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    # Congelar primera fila
    ws.freeze_panes = 'A2'

    wb.save(filepath)
    print(f'  Guardado: {filepath}')
    print(f'  {len(df)} empresas')


def main():
    """Ejecuta el proceso de enriquecimiento completo."""
    print('=' * 60)
    print('  ENRIQUECIMIENTO DE EXCEL DE PROSPECCIÓN')
    print('=' * 60)

    # Rutas
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_file = os.path.join(base_dir, 'output', 'CONSTRUCCION_BCN_FINAL.xlsx')
    output_file = os.path.join(base_dir, 'output', 'CONSTRUCCION_BCN_PROSPECTING.xlsx')

    # Cargar datos
    df = load_excel(input_file)

    # Paso 1: Validar CIFs
    df = validate_cifs(df)

    # Paso 2: Normalizar datos
    df = normalize_data(df)

    # Paso 3: Añadir comarcas
    df = add_comarcas(df)

    # Paso 4: Scrape emails (puede tardar)
    df = scrape_emails(df, max_workers=15)

    # Paso 5: Calcular scores
    df = calculate_scores(df)

    # Paso 6: Añadir columnas comerciales
    df = add_commercial_columns(df)

    # Paso 7: Reordenar columnas
    df = reorder_columns(df)

    # Paso 8: Guardar con formato
    save_excel_with_format(df, output_file)

    print()
    print('=' * 60)
    print('  COMPLETADO')
    print('=' * 60)
    print(f'  Archivo: {output_file}')
    print(f'  Total empresas: {len(df)}')
    print(f'  HOT leads: {(df["prioridad"] == "HOT").sum()}')
    print(f'  Con email: {df["email"].notna().sum()}')
    print(f'  Con teléfono: {df["telefono"].notna().sum()}')
    print('=' * 60)

    return output_file


if __name__ == '__main__':
    main()

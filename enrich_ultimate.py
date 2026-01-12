"""
Script ULTIMATE de Enriquecimiento - TODAS las mejoras
"""
import os
import sys
import re
import pandas as pd
import numpy as np
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'utils'))


def load_data(filepath: str) -> pd.DataFrame:
    """Carga el Excel enriquecido."""
    print(f'Cargando {filepath}...')
    df = pd.read_excel(filepath)
    print(f'  {len(df)} empresas')
    return df


def add_whatsapp_links(df: pd.DataFrame) -> pd.DataFrame:
    """Añade links de WhatsApp para contacto directo."""
    print('Añadiendo links WhatsApp...')

    def make_whatsapp_link(row):
        telefono = row.get('telefono')
        if pd.isna(telefono) or not telefono:
            return None

        # Limpiar teléfono
        phone = re.sub(r'[^\d]', '', str(telefono))

        # Solo móviles españoles (6xx, 7xx)
        if len(phone) == 9 and phone[0] in '67':
            # Mensaje predefinido
            nombre = str(row.get('nombre', ''))[:30]
            msg = f"Hola, me pongo en contacto desde Catalonia Ceramic respecto a materiales de construcción."
            msg_encoded = msg.replace(' ', '%20')
            return f"https://wa.me/34{phone}?text={msg_encoded}"

        return None

    df['whatsapp_link'] = df.apply(make_whatsapp_link, axis=1)

    count = df['whatsapp_link'].notna().sum()
    print(f'  {count} links WhatsApp generados (móviles)')
    return df


def add_google_maps_links(df: pd.DataFrame) -> pd.DataFrame:
    """Añade links de Google Maps para ver ubicación."""
    print('Añadiendo links Google Maps...')

    def make_maps_link(row):
        parts = []

        nombre = row.get('nombre')
        if pd.notna(nombre):
            parts.append(str(nombre)[:50])

        direccion = row.get('direccion')
        if pd.notna(direccion):
            parts.append(str(direccion))

        localidad = row.get('localidad')
        if pd.notna(localidad):
            parts.append(str(localidad))

        cp = row.get('codigo_postal')
        if pd.notna(cp):
            parts.append(str(int(cp)) if isinstance(cp, float) else str(cp))

        if parts:
            query = ', '.join(parts)
            query_encoded = query.replace(' ', '+').replace(',', '%2C')
            return f"https://www.google.com/maps/search/{query_encoded}"

        return None

    df['google_maps_link'] = df.apply(make_maps_link, axis=1)

    count = df['google_maps_link'].notna().sum()
    print(f'  {count} links Google Maps generados')
    return df


def add_email_link(df: pd.DataFrame) -> pd.DataFrame:
    """Añade link mailto para enviar email."""
    print('Añadiendo links email...')

    def make_email_link(row):
        email = row.get('email')
        if pd.isna(email) or not email:
            return None

        nombre = str(row.get('nombre', ''))[:30]
        subject = f"Catalonia Ceramic - Materiales de construcción"
        body = f"Estimados señores de {nombre},%0A%0AMe pongo en contacto con ustedes..."

        return f"mailto:{email}?subject={subject}&body={body}"

    df['email_link'] = df.apply(make_email_link, axis=1)

    count = df['email_link'].notna().sum()
    print(f'  {count} links email generados')
    return df


def detect_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Detecta posibles duplicados por nombre similar."""
    print('Detectando duplicados...')

    from difflib import SequenceMatcher

    def normalize_name(name):
        if pd.isna(name):
            return ''
        name = str(name).upper()
        # Quitar sufijos comunes
        for suffix in [' SL', ' SA', ' SLL', ' SLU', ' SLNE', ' COOP', ',SL', ',SA']:
            name = name.replace(suffix, '')
        # Quitar puntuación
        name = re.sub(r'[^\w\s]', '', name)
        return name.strip()

    df['nombre_normalizado'] = df['nombre'].apply(normalize_name)

    # Agrupar por CIF para detectar duplicados exactos
    cif_counts = df['cif'].value_counts()
    duplicados_cif = set(cif_counts[cif_counts > 1].index)

    df['posible_duplicado'] = df['cif'].apply(lambda x: 'CIF duplicado' if x in duplicados_cif else '')

    # Contar
    dups = (df['posible_duplicado'] != '').sum()
    print(f'  {dups} posibles duplicados detectados')

    # Limpiar columna temporal
    df = df.drop(columns=['nombre_normalizado'])

    return df


def calculate_route_priority(df: pd.DataFrame) -> pd.DataFrame:
    """Añade prioridad de ruta por comarca para visitas eficientes."""
    print('Calculando rutas por comarca...')

    # Contar empresas HOT/WARM por comarca
    comarca_stats = df.groupby('comarca').agg({
        'prioridad': lambda x: (x == 'HOT').sum() + (x == 'WARM').sum() * 0.5,
        'nombre': 'count'
    }).rename(columns={'prioridad': 'hot_warm_score', 'nombre': 'total_empresas'})

    comarca_stats['densidad_leads'] = comarca_stats['hot_warm_score'] / comarca_stats['total_empresas']
    comarca_stats = comarca_stats.sort_values('hot_warm_score', ascending=False)

    # Asignar orden de ruta
    comarca_stats['orden_ruta'] = range(1, len(comarca_stats) + 1)

    # Merge con df
    df = df.merge(
        comarca_stats[['orden_ruta']],
        left_on='comarca',
        right_index=True,
        how='left'
    )

    print('  Orden de rutas por comarca (mejor primero):')
    for i, (comarca, row) in enumerate(comarca_stats.head(5).iterrows(), 1):
        print(f'    {i}. {comarca}: {int(row["hot_warm_score"])} leads potenciales')

    return df


def add_size_category(df: pd.DataFrame) -> pd.DataFrame:
    """Categoriza empresas por tamaño."""
    print('Categorizando por tamaño...')

    def get_size(row):
        empleados = row.get('empleados')

        if pd.notna(empleados):
            try:
                emp = int(empleados)
                if emp >= 50:
                    return 'Grande'
                elif emp >= 10:
                    return 'Mediana'
                elif emp >= 3:
                    return 'Pequeña'
                else:
                    return 'Micro'
            except:
                pass

        return 'Desconocido'

    df['tamano_empresa'] = df.apply(get_size, axis=1)

    sizes = df['tamano_empresa'].value_counts()
    print(f'  Distribución: {dict(sizes)}')
    return df


def add_cnae_description(df: pd.DataFrame) -> pd.DataFrame:
    """Añade descripción del CNAE."""
    print('Añadiendo descripciones CNAE...')

    cnae_desc = {
        '4121': 'Construcción edificios residenciales',
        '4122': 'Construcción edificios no residenciales',
        '4321': 'Instalaciones eléctricas',
        '4322': 'Fontanería, calefacción, A/C',
        '4329': 'Otras instalaciones',
        '4331': 'Revocamiento',
        '4332': 'Instalación carpintería',
        '4333': 'Revestimiento suelos/paredes',
        '4334': 'Pintura y acristalamiento',
    }

    df['cnae_descripcion'] = df['cnae'].apply(
        lambda x: cnae_desc.get(str(x), 'Otro') if pd.notna(x) else 'Desconocido'
    )

    return df


def create_crm_export(df: pd.DataFrame, output_dir: str):
    """Crea archivo de export para CRM (HubSpot, Pipedrive, etc.)."""
    print('Creando export CRM...')

    crm_columns = {
        'nombre': 'Company Name',
        'cif': 'VAT Number',
        'telefono': 'Phone',
        'email': 'Email',
        'web': 'Website',
        'direccion': 'Street Address',
        'codigo_postal': 'Postal Code',
        'localidad': 'City',
        'comarca': 'Region',
        'cnae_descripcion': 'Industry',
        'empleados': 'Number of Employees',
        'prioridad': 'Lead Status',
        'score': 'Lead Score',
    }

    crm_df = df[[c for c in crm_columns.keys() if c in df.columns]].copy()
    crm_df = crm_df.rename(columns=crm_columns)

    # Mapear prioridad a estados CRM estándar
    status_map = {'HOT': 'Hot', 'WARM': 'Warm', 'COLD': 'Cold', 'SKIP': 'Unqualified'}
    crm_df['Lead Status'] = crm_df['Lead Status'].map(status_map)

    # Guardar CSV para import
    crm_file = os.path.join(output_dir, 'CRM_IMPORT_HUBSPOT.csv')
    crm_df.to_csv(crm_file, index=False, encoding='utf-8-sig')
    print(f'  Guardado: {crm_file}')

    return crm_file


def save_ultimate_excel(df: pd.DataFrame, filepath: str):
    """Guarda Excel ULTIMATE con dashboard y múltiples hojas."""
    print('Guardando Excel ULTIMATE...')

    from openpyxl import Workbook
    from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
    from openpyxl.chart import PieChart, BarChart, Reference
    from openpyxl.chart.label import DataLabelList
    from openpyxl.utils.dataframe import dataframe_to_rows
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.worksheet.hyperlink import Hyperlink

    wb = Workbook()

    # ========== HOJA 1: DASHBOARD ==========
    ws_dash = wb.active
    ws_dash.title = 'Dashboard'

    # Título
    ws_dash['A1'] = 'DASHBOARD DE PROSPECCIÓN COMERCIAL'
    ws_dash['A1'].font = Font(size=20, bold=True)
    ws_dash.merge_cells('A1:F1')

    ws_dash['A2'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws_dash['A2'].font = Font(size=10, italic=True)

    # KPIs
    ws_dash['A4'] = 'RESUMEN'
    ws_dash['A4'].font = Font(size=14, bold=True)

    kpis = [
        ('Total Empresas', len(df)),
        ('HOT Leads', (df['prioridad'] == 'HOT').sum()),
        ('WARM Leads', (df['prioridad'] == 'WARM').sum()),
        ('Con Teléfono', df['telefono'].notna().sum()),
        ('Con Email', df['email'].notna().sum()),
        ('Con WhatsApp', df['whatsapp_link'].notna().sum()),
    ]

    for i, (label, value) in enumerate(kpis):
        ws_dash[f'A{5+i}'] = label
        ws_dash[f'B{5+i}'] = value
        ws_dash[f'B{5+i}'].font = Font(bold=True)

    # Datos para gráfico de prioridades
    ws_dash['D4'] = 'Por Prioridad'
    ws_dash['D4'].font = Font(size=12, bold=True)

    prio_counts = df['prioridad'].value_counts()
    for i, (prio, count) in enumerate(prio_counts.items()):
        ws_dash[f'D{5+i}'] = prio
        ws_dash[f'E{5+i}'] = count

    # Gráfico de pastel - Prioridades
    pie = PieChart()
    pie.title = "Distribución por Prioridad"
    labels = Reference(ws_dash, min_col=4, min_row=5, max_row=5+len(prio_counts)-1)
    data = Reference(ws_dash, min_col=5, min_row=5, max_row=5+len(prio_counts)-1)
    pie.add_data(data)
    pie.set_categories(labels)
    pie.width = 12
    pie.height = 8
    ws_dash.add_chart(pie, 'A12')

    # Datos para gráfico por CNAE
    ws_dash['G4'] = 'Por Sector'
    ws_dash['G4'].font = Font(size=12, bold=True)

    cnae_counts = df['cnae_descripcion'].value_counts().head(6)
    for i, (cnae, count) in enumerate(cnae_counts.items()):
        ws_dash[f'G{5+i}'] = cnae[:25]
        ws_dash[f'H{5+i}'] = count

    # Gráfico de barras - CNAE
    bar = BarChart()
    bar.title = "Empresas por Sector"
    bar.type = "col"
    data = Reference(ws_dash, min_col=8, min_row=5, max_row=5+len(cnae_counts)-1)
    cats = Reference(ws_dash, min_col=7, min_row=5, max_row=5+len(cnae_counts)-1)
    bar.add_data(data)
    bar.set_categories(cats)
    bar.width = 14
    bar.height = 8
    ws_dash.add_chart(bar, 'G12')

    # Top comarcas
    ws_dash['A28'] = 'TOP COMARCAS (por leads potenciales)'
    ws_dash['A28'].font = Font(size=12, bold=True)

    comarca_hot = df[df['prioridad'].isin(['HOT', 'WARM'])].groupby('comarca').size().sort_values(ascending=False)
    for i, (comarca, count) in enumerate(comarca_hot.head(5).items()):
        ws_dash[f'A{29+i}'] = f'{i+1}. {comarca}'
        ws_dash[f'B{29+i}'] = count

    # ========== HOJA 2: LEADS HOT ==========
    ws_hot = wb.create_sheet('HOT Leads')
    hot_df = df[df['prioridad'] == 'HOT'].sort_values('score', ascending=False)

    for r_idx, row in enumerate(dataframe_to_rows(hot_df, index=False, header=True), 1):
        for c_idx, value in enumerate(row, 1):
            ws_hot.cell(row=r_idx, column=c_idx, value=value)

    # Colorear verde
    fill_green = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
    for row in ws_hot.iter_rows(min_row=2, max_row=len(hot_df)+1):
        for cell in row[:8]:
            cell.fill = fill_green

    # ========== HOJA 3: LEADS WARM ==========
    ws_warm = wb.create_sheet('WARM Leads')
    warm_df = df[df['prioridad'] == 'WARM'].sort_values('score', ascending=False)

    for r_idx, row in enumerate(dataframe_to_rows(warm_df, index=False, header=True), 1):
        for c_idx, value in enumerate(row, 1):
            ws_warm.cell(row=r_idx, column=c_idx, value=value)

    fill_yellow = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')
    for row in ws_warm.iter_rows(min_row=2, max_row=len(warm_df)+1):
        for cell in row[:8]:
            cell.fill = fill_yellow

    # ========== HOJA 4: TODAS (ordenadas) ==========
    ws_all = wb.create_sheet('Todas las Empresas')

    # Ordenar columnas para mejor visualización
    column_order = [
        'prioridad', 'score', 'orden_ruta', 'nombre', 'cif',
        'telefono', 'whatsapp_link', 'email', 'email_link', 'web', 'google_maps_link',
        'direccion', 'codigo_postal', 'localidad', 'comarca',
        'cnae', 'cnae_descripcion', 'tamano_empresa', 'empleados',
        'estado', 'cif_valido', 'posible_duplicado',
        'estado_contacto', 'fecha_contacto', 'proximo_contacto', 'notas', 'comercial_asignado',
    ]

    final_cols = [c for c in column_order if c in df.columns]
    remaining = [c for c in df.columns if c not in final_cols]
    final_cols.extend(remaining)

    df_ordered = df[final_cols].sort_values('score', ascending=False)

    for r_idx, row in enumerate(dataframe_to_rows(df_ordered, index=False, header=True), 1):
        for c_idx, value in enumerate(row, 1):
            cell = ws_all.cell(row=r_idx, column=c_idx, value=value)

            # Hacer links clicables
            if r_idx > 1 and pd.notna(value) and isinstance(value, str):
                if value.startswith('https://wa.me/'):
                    cell.hyperlink = value
                    cell.value = 'WhatsApp'
                    cell.font = Font(color='0563C1', underline='single')
                elif value.startswith('https://www.google.com/maps'):
                    cell.hyperlink = value
                    cell.value = 'Ver Mapa'
                    cell.font = Font(color='0563C1', underline='single')
                elif value.startswith('mailto:'):
                    cell.hyperlink = value
                    cell.value = 'Enviar Email'
                    cell.font = Font(color='0563C1', underline='single')

    # Aplicar colores por prioridad
    prio_col = final_cols.index('prioridad') + 1 if 'prioridad' in final_cols else None

    fills = {
        'HOT': PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid'),
        'WARM': PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid'),
        'COLD': PatternFill(start_color='FFDCA8', end_color='FFDCA8', fill_type='solid'),
        'SKIP': PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid'),
    }

    if prio_col:
        for row_idx in range(2, len(df_ordered) + 2):
            prio = ws_all.cell(row=row_idx, column=prio_col).value
            if prio in fills:
                for col in range(1, min(6, len(final_cols) + 1)):
                    ws_all.cell(row=row_idx, column=col).fill = fills[prio]

    # Tabla Excel con filtros
    table_ref = f'A1:{get_column_letter(len(final_cols))}{len(df_ordered) + 1}'
    tab = Table(displayName='TodasEmpresas', ref=table_ref)
    style = TableStyleInfo(name='TableStyleMedium2', showRowStripes=True)
    tab.tableStyleInfo = style
    ws_all.add_table(tab)

    # Ajustar anchos
    for col_idx, col_name in enumerate(final_cols, 1):
        width = 15
        if col_name in ['nombre', 'direccion', 'notas']:
            width = 35
        elif col_name in ['whatsapp_link', 'google_maps_link', 'email_link']:
            width = 12
        elif col_name in ['score', 'cnae', 'orden_ruta']:
            width = 8
        ws_all.column_dimensions[get_column_letter(col_idx)].width = width

    # Congelar primera fila
    ws_all.freeze_panes = 'A2'

    # ========== HOJA 5: POR COMARCA (Rutas) ==========
    ws_rutas = wb.create_sheet('Rutas por Comarca')

    ws_rutas['A1'] = 'RUTAS COMERCIALES POR COMARCA'
    ws_rutas['A1'].font = Font(size=16, bold=True)
    ws_rutas.merge_cells('A1:D1')

    ws_rutas['A3'] = 'Comarca'
    ws_rutas['B3'] = 'HOT'
    ws_rutas['C3'] = 'WARM'
    ws_rutas['D3'] = 'Total'
    ws_rutas['E3'] = 'Orden Ruta'

    for cell in ws_rutas[3]:
        cell.font = Font(bold=True)

    comarca_stats = df.groupby('comarca').agg({
        'prioridad': [
            lambda x: (x == 'HOT').sum(),
            lambda x: (x == 'WARM').sum(),
        ],
        'nombre': 'count'
    })
    comarca_stats.columns = ['hot', 'warm', 'total']
    comarca_stats['score'] = comarca_stats['hot'] * 2 + comarca_stats['warm']
    comarca_stats = comarca_stats.sort_values('score', ascending=False)

    for i, (comarca, row) in enumerate(comarca_stats.iterrows(), 4):
        ws_rutas[f'A{i}'] = comarca
        ws_rutas[f'B{i}'] = int(row['hot'])
        ws_rutas[f'C{i}'] = int(row['warm'])
        ws_rutas[f'D{i}'] = int(row['total'])
        ws_rutas[f'E{i}'] = i - 3  # Orden de ruta

    # Guardar
    wb.save(filepath)
    print(f'  Guardado: {filepath}')


def main():
    """Ejecuta el enriquecimiento ULTIMATE."""
    print('=' * 70)
    print('  ENRIQUECIMIENTO ULTIMATE - TODAS LAS MEJORAS')
    print('=' * 70)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_file = os.path.join(base_dir, 'output', 'CONSTRUCCION_BCN_PROSPECTING.xlsx')
    output_file = os.path.join(base_dir, 'output', 'CONSTRUCCION_BCN_ULTIMATE.xlsx')
    output_dir = os.path.join(base_dir, 'output')

    # Cargar datos enriquecidos
    df = load_data(input_file)

    # Mejoras adicionales
    df = add_whatsapp_links(df)
    df = add_google_maps_links(df)
    df = add_email_link(df)
    df = detect_duplicates(df)
    df = add_size_category(df)
    df = add_cnae_description(df)
    df = calculate_route_priority(df)

    # Crear export CRM
    create_crm_export(df, output_dir)

    # Guardar Excel ULTIMATE
    save_ultimate_excel(df, output_file)

    print()
    print('=' * 70)
    print('  COMPLETADO - EXCEL ULTIMATE')
    print('=' * 70)
    print(f'  Archivo principal: {output_file}')
    print(f'  Export CRM: CRM_IMPORT_HUBSPOT.csv')
    print()
    print('  HOJAS INCLUIDAS:')
    print('    1. Dashboard - KPIs y gráficos')
    print('    2. HOT Leads - Los mejores leads')
    print('    3. WARM Leads - Segunda prioridad')
    print('    4. Todas las Empresas - Listado completo con filtros')
    print('    5. Rutas por Comarca - Para planificar visitas')
    print()
    print('  NUEVAS COLUMNAS:')
    print(f'    - WhatsApp links: {df["whatsapp_link"].notna().sum()}')
    print(f'    - Google Maps links: {df["google_maps_link"].notna().sum()}')
    print(f'    - Email links: {df["email_link"].notna().sum()}')
    print('=' * 70)

    return output_file


if __name__ == '__main__':
    main()

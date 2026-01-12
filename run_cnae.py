#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Scraper de empresas por CNAE y provincia

Uso:
    python run_cnae.py 2561 barcelona
    python run_cnae.py 2561 catalunya
    python run_cnae.py 2562 lleida
"""
import sys
import os
import io

if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'scrapers'))

import pandas as pd
from datetime import datetime
from empresia_scraper import EmpresiaScraper

# Regiones
REGIONES = {
    "catalunya": ["barcelona", "girona", "lleida", "tarragona"],
    "pais_vasco": ["alava", "guipuzcoa", "vizcaya"],
    "madrid": ["madrid"],
}


def print_header(text):
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}")


def print_empresa(e, idx):
    """Imprime empresa en formato legible"""
    nombre = e.get('nombre', '?')
    cif = e.get('cif', '-')
    tel = e.get('telefono', '')
    tel_str = str(int(tel)) if tel and str(tel) != 'nan' else '-'
    fact = e.get('facturacion', '')
    fact_str = f"{fact}M" if fact and str(fact) != 'nan' else '-'
    emp = e.get('empleados', '')
    emp_str = str(int(emp)) if emp and str(emp) != 'nan' else '-'

    print(f"\n  {idx}. {nombre}")
    print(f"     CIF: {cif} | Tel: {tel_str} | Fact: {fact_str} | Emp: {emp_str}")


def run_scrape(cnae: str, ubicacion: str):
    """Ejecuta scraping"""
    scraper = EmpresiaScraper()
    all_empresas = []

    # Determinar provincias
    if ubicacion.lower() in REGIONES:
        provincias = REGIONES[ubicacion.lower()]
        print_header(f"CNAE {cnae} - {ubicacion.upper()}")
    else:
        provincias = [ubicacion.lower()]
        print_header(f"CNAE {cnae} - {ubicacion.upper()}")

    # Scrape por provincia
    for provincia in provincias:
        print(f"\n  >> {provincia.upper()}")
        empresas = scraper.get_empresas_by_cnae_provincia(cnae, provincia)

        if empresas:
            empresas = scraper.enrich_from_empresia(empresas, verbose=False)
            all_empresas.extend(empresas)

    if not all_empresas:
        print("\n  No se encontraron empresas.")
        return

    # Eliminar duplicados por CIF
    seen_cif = set()
    unique = []
    for e in all_empresas:
        cif = e.get('cif')
        if cif and cif not in seen_cif:
            seen_cif.add(cif)
            unique.append(e)
        elif not cif:
            unique.append(e)

    all_empresas = unique

    # Guardar CSV
    output_dir = os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    filename = f"cnae_{cnae}_{ubicacion}_{timestamp}.csv"
    output_file = os.path.join(output_dir, filename)

    # Seleccionar columnas importantes y ordenar
    cols_priority = [
        'nombre', 'cif', 'telefono', 'telefono2',
        'direccion', 'codigo_postal', 'localidad',
        'facturacion_millones', 'empleados', 'antiguedad_anos',
        'web', 'estado', 'forma_juridica',
        'fecha_constitucion', 'capital_social',
        'administrador', 'objeto_social',
        'ultimas_cuentas', 'registro_mercantil'
    ]
    df = pd.DataFrame(all_empresas)

    # Reordenar columnas (solo las que existen)
    cols_exist = [c for c in cols_priority if c in df.columns]
    other_cols = [c for c in df.columns if c not in cols_priority]
    df = df[cols_exist + other_cols]

    # Guardar con separador ; para Excel español
    df.to_csv(output_file, index=False, encoding='utf-8-sig', sep=';')

    # Mostrar resultados
    print_header("RESULTADOS")

    con_cif = sum(1 for e in all_empresas if e.get('cif'))
    con_tel = sum(1 for e in all_empresas if e.get('telefono') and str(e.get('telefono')) != 'nan')
    con_fact = sum(1 for e in all_empresas if e.get('facturacion') and str(e.get('facturacion')) != 'nan')

    print(f"""
  Empresas encontradas: {len(all_empresas)}
  Con CIF:              {con_cif}
  Con telefono:         {con_tel}
  Con facturacion:      {con_fact}

  Archivo guardado:
  {output_file}
""")

    # Mostrar primeras 10 empresas
    print_header("LISTADO (primeras 10)")

    for i, e in enumerate(all_empresas[:10], 1):
        print_empresa(e, i)

    if len(all_empresas) > 10:
        print(f"\n  ... y {len(all_empresas) - 10} empresas mas en el CSV")

    print()


def main():
    if len(sys.argv) < 3:
        print("""
Uso: python run_cnae.py <CNAE> <UBICACION>

Ejemplos:
    python run_cnae.py 2561 barcelona
    python run_cnae.py 2561 catalunya
    python run_cnae.py 2562 lleida
    python run_cnae.py 2511 madrid

CNAEs disponibles:
    2511 - Estructuras metalicas
    2512 - Carpinteria metalica
    2561 - Tratamiento de metales
    2562 - Ingenieria mecanica

Ubicaciones:
    Provincias: barcelona, girona, lleida, tarragona, madrid...
    Regiones:   catalunya, pais_vasco, madrid
""")
        return

    cnae = sys.argv[1]
    ubicacion = sys.argv[2]

    run_scrape(cnae, ubicacion)


if __name__ == "__main__":
    main()

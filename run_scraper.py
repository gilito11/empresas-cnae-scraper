#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Scraper/Enriquecedor de empresas - LibreBOR

Uso:
    python run_scraper.py --sample barcelona 3                    # Playwright
    python run_scraper.py --sample barcelona 3 --scrapingbee      # ScrapingBee
    python run_scraper.py --enrich empresas.csv --scrapingbee
"""
import argparse
import sys
import os
import io

if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# Empresas de ejemplo
SAMPLE_EMPRESAS = {
    "lleida": [
        "INDULLEIDA SA",
        "FRIGORIFICS COSTA BRAVA SA",
        "FRUITS DE PONENT SCCL",
        "NUFRI SAT",
        "ACTEL SCCL",
    ],
    "barcelona": [
        "TELEFONICA SA",
        "SEAT SA",
        "GRIFOLS SA",
        "MANGO MNG HOLDING SL",
        "NATURGY ENERGY GROUP SA",
    ],
    "madrid": [
        "IBERDROLA SA",
        "REPSOL SA",
        "BANCO SANTANDER SA",
        "BBVA SA",
        "ENDESA SA",
    ],
}


def run_datoscif_sample(provincia: str, count: int):
    """Ejecuta scraping con DatosCIF (HTTP simple)"""
    from scrapers.datoscif_scraper import DatosCIFScraper

    print(f"\n{'='*60}")
    print(f"  SCRAPER DATOSCIF - HTTP")
    print(f"{'='*60}")
    print(f"  Provincia: {provincia.upper()}")
    print(f"  Empresas: {count}")
    print(f"  Coste: GRATIS")
    print(f"{'='*60}\n")

    empresas = SAMPLE_EMPRESAS.get(provincia.lower(), SAMPLE_EMPRESAS["barcelona"])[:count]

    scraper = DatosCIFScraper()
    results = scraper.search_empresas_batch(empresas)

    # Guardar resultados
    output_dir = os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    output_file = os.path.join(output_dir, f"datoscif_{provincia}_{timestamp}.csv")

    df = pd.DataFrame(results)
    df.to_csv(output_file, index=False, encoding='utf-8-sig')

    encontradas = sum(1 for r in results if "cif" in r)

    print(f"\n{'='*60}")
    print(f"  [OK] COMPLETADO")
    print(f"{'='*60}")
    print(f"  Procesadas: {len(results)}")
    print(f"  Encontradas: {encontradas}")
    print(f"  Archivo: {output_file}")
    print(f"{'='*60}\n")

    print("Resultados:")
    for r in results:
        nombre = r.get("nombre_buscado", r.get("nombre", "?"))
        cif = r.get("cif", "-")
        estado = "OK" if "cif" in r else "No encontrada"
        print(f"  {nombre[:40]}: {cif} [{estado}]")

    return results


def run_scrapingbee_sample(provincia: str, count: int):
    """Ejecuta scraping con ScrapingBee"""
    from scrapers.scrapingbee_librebor import ScrapingBeeLibreBORScraper

    print(f"\n{'='*60}")
    print(f"  SCRAPER SCRAPINGBEE - LibreBOR")
    print(f"{'='*60}")
    print(f"  Provincia: {provincia.upper()}")
    print(f"  Empresas: {count}")
    print(f"  Coste: ~10 credits/request")
    print(f"{'='*60}\n")

    empresas = SAMPLE_EMPRESAS.get(provincia.lower(), SAMPLE_EMPRESAS["barcelona"])[:count]

    scraper = ScrapingBeeLibreBORScraper()
    results = scraper.search_empresas_batch(empresas)

    # Guardar resultados
    output_dir = os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    output_file = os.path.join(output_dir, f"scrapingbee_{provincia}_{timestamp}.csv")

    df = pd.DataFrame(results)
    df.to_csv(output_file, index=False, encoding='utf-8-sig')

    encontradas = sum(1 for r in results if "cif" in r)

    print(f"\n{'='*60}")
    print(f"  [OK] COMPLETADO")
    print(f"{'='*60}")
    print(f"  Procesadas: {len(results)}")
    print(f"  Encontradas: {encontradas}")
    print(f"  Archivo: {output_file}")
    print(f"{'='*60}\n")

    print("Resultados:")
    for r in results:
        nombre = r.get("nombre_buscado", r.get("nombre", "?"))
        cif = r.get("cif", "-")
        estado = "OK" if "cif" in r else "No encontrada"
        print(f"  {nombre[:40]}: {cif} [{estado}]")

    return results


def run_playwright_sample(provincia: str, count: int, headless: bool = True):
    """Ejecuta scraping con Playwright"""
    from scrapers.playwright_librebor import PlaywrightLibreBORScraper

    print(f"\n{'='*60}")
    print(f"  SCRAPER PLAYWRIGHT - LibreBOR")
    print(f"{'='*60}")
    print(f"  Provincia: {provincia.upper()}")
    print(f"  Empresas: {count}")
    print(f"  Headless: {headless}")
    print(f"{'='*60}\n")

    empresas = SAMPLE_EMPRESAS.get(provincia.lower(), SAMPLE_EMPRESAS["barcelona"])[:count]

    with PlaywrightLibreBORScraper(headless=headless) as scraper:
        results = scraper.search_empresas_batch(empresas)

    # Guardar resultados
    output_dir = os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    output_file = os.path.join(output_dir, f"playwright_{provincia}_{timestamp}.csv")

    df = pd.DataFrame(results)
    df.to_csv(output_file, index=False, encoding='utf-8-sig')

    # Resumen
    encontradas = sum(1 for r in results if "cif" in r)

    print(f"\n{'='*60}")
    print(f"  [OK] COMPLETADO")
    print(f"{'='*60}")
    print(f"  Procesadas: {len(results)}")
    print(f"  Encontradas: {encontradas}")
    print(f"  Archivo: {output_file}")
    print(f"{'='*60}\n")

    # Mostrar resultados
    print("Resultados:")
    for r in results:
        nombre = r.get("nombre_buscado", r.get("nombre", "?"))
        cif = r.get("cif", "-")
        estado = "OK" if "cif" in r else "No encontrada"
        print(f"  {nombre[:40]}: {cif} [{estado}]")

    return results


def enrich_csv_playwright(input_file: str, output_file: str, name_column: str = "nombre", headless: bool = True):
    """Enriquece CSV con Playwright"""
    from scrapers.playwright_librebor import PlaywrightLibreBORScraper

    print(f"\n{'='*60}")
    print(f"  ENRIQUECEDOR PLAYWRIGHT")
    print(f"{'='*60}")
    print(f"  Input: {input_file}")
    print(f"  Columna: {name_column}")
    print(f"{'='*60}\n")

    try:
        df = pd.read_csv(input_file, encoding='utf-8')
    except:
        df = pd.read_csv(input_file, encoding='latin-1')

    if name_column not in df.columns:
        print(f"[ERROR] Columna '{name_column}' no encontrada")
        print(f"   Disponibles: {list(df.columns)}")
        sys.exit(1)

    nombres = df[name_column].tolist()
    print(f"Empresas a procesar: {len(nombres)}\n")

    with PlaywrightLibreBORScraper(headless=headless) as scraper:
        results = scraper.search_empresas_batch(nombres)

    # Merge con datos originales
    for i, result in enumerate(results):
        for col in df.columns:
            if col not in result:
                result[col] = df.iloc[i][col]

    result_df = pd.DataFrame(results)
    result_df.to_csv(output_file, index=False, encoding='utf-8-sig')

    encontradas = sum(1 for r in results if "cif" in r)

    print(f"\n{'='*60}")
    print(f"  [OK] COMPLETADO")
    print(f"{'='*60}")
    print(f"  Procesadas: {len(results)}")
    print(f"  Encontradas con CIF: {encontradas}")
    print(f"  Archivo: {output_file}")
    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Scraper de empresas espanolas",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
    python run_scraper.py --sample barcelona 3              # DatosCIF (default, gratis)
    python run_scraper.py --sample barcelona 3 --playwright # Playwright (LibreBOR)
    python run_scraper.py --sample lleida 5 --visible
        """
    )

    parser.add_argument("--sample", "-s", nargs=2, metavar=("PROVINCIA", "COUNT"),
                        help="Ejecutar con empresas de ejemplo")
    parser.add_argument("--enrich", "-e", help="CSV a enriquecer")
    parser.add_argument("--output", "-o", help="Archivo de salida")
    parser.add_argument("--column", "-c", default="nombre", help="Columna con nombre (default: nombre)")
    parser.add_argument("--visible", "-v", action="store_true", help="Mostrar navegador (no headless)")
    parser.add_argument("--playwright", "-p", action="store_true", help="Usar Playwright (LibreBOR)")
    parser.add_argument("--scrapingbee", "-b", action="store_true", help="Usar ScrapingBee (LibreBOR)")

    args = parser.parse_args()

    headless = not args.visible

    if args.sample:
        provincia, count = args.sample
        if args.playwright:
            run_playwright_sample(provincia, int(count), headless=headless)
        elif args.scrapingbee:
            run_scrapingbee_sample(provincia, int(count))
        else:
            run_datoscif_sample(provincia, int(count))  # Default: DatosCIF
        return

    if args.enrich:
        output = args.output or args.enrich.replace(".csv", "_enriched.csv")
        enrich_csv_playwright(args.enrich, output, args.column, headless=headless)
        return

    parser.print_help()
    print("\n[INFO] Usa --sample para probar con empresas conocidas")


if __name__ == "__main__":
    main()

"""
Scraper de Empresia.es - Listado de empresas por CNAE y provincia
Fuente: https://www.empresia.es
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import re
import time
from typing import Optional, Dict, List
import requests
from bs4 import BeautifulSoup


# Mapeo de CNAE a URL de Empresia
CNAE_URLS = {
    # Metalurgia
    "2561": "/cnae/industria-manufacturera/fabricacion-de-productos-metalicos-excepto-maquinaria-y-equipo/tratamiento-y-revestimiento-de-metales-ingenieria-mecanica-por-cuenta-de-terceros/tratamiento-y-revestimiento-de-metales/",
    "2562": "/cnae/industria-manufacturera/fabricacion-de-productos-metalicos-excepto-maquinaria-y-equipo/tratamiento-y-revestimiento-de-metales-ingenieria-mecanica-por-cuenta-de-terceros/ingenieria-mecanica-por-cuenta-de-terceros/",
    "2511": "/cnae/industria-manufacturera/fabricacion-de-productos-metalicos-excepto-maquinaria-y-equipo/fabricacion-de-elementos-metalicos-para-la-construccion/fabricacion-de-estructuras-metalicas-y-sus-componentes/",
    "2512": "/cnae/industria-manufacturera/fabricacion-de-productos-metalicos-excepto-maquinaria-y-equipo/fabricacion-de-elementos-metalicos-para-la-construccion/fabricacion-de-carpinteria-metalica/",
    # Construcción de edificios
    "4121": "/cnae/construccion/construccion-de-edificios/construccion-de-edificios/construccion-de-edificios-residenciales/",
    "4122": "/cnae/construccion/construccion-de-edificios/construccion-de-edificios/construccion-de-edificios-no-residenciales/",
    # Instalaciones
    "4321": "/cnae/construccion/actividades-de-construccion-especializada/instalaciones-electricas-de-fontaneria-y-otras-instalaciones-en-obras-de-construccion/instalaciones-electricas/",
    "4322": "/cnae/construccion/actividades-de-construccion-especializada/instalaciones-electricas-de-fontaneria-y-otras-instalaciones-en-obras-de-construccion/fontaneria-instalaciones-de-sistemas-de-calefaccion-y-aire-acondicionado/",
    "4329": "/cnae/construccion/actividades-de-construccion-especializada/instalaciones-electricas-de-fontaneria-y-otras-instalaciones-en-obras-de-construccion/otras-instalaciones-en-obras-de-construccion/",
    # Acabados
    "4331": "/cnae/construccion/actividades-de-construccion-especializada/acabado-de-edificios/revocamiento/",
    "4332": "/cnae/construccion/actividades-de-construccion-especializada/acabado-de-edificios/instalacion-de-carpinteria/",
    "4333": "/cnae/construccion/actividades-de-construccion-especializada/acabado-de-edificios/revestimiento-de-suelos-y-paredes/",
    "4334": "/cnae/construccion/actividades-de-construccion-especializada/acabado-de-edificios/pintura-y-acristalamiento/",
}

# Mapeo de provincias
PROVINCIAS = {
    "lleida": "lleida",
    "barcelona": "barcelona",
    "tarragona": "tarragona",
    "girona": "girona",
    "madrid": "madrid",
    "valencia": "valencia",
}


class EmpresiaScraper:
    BASE_URL = "https://www.empresia.es/empresas"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/121.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9",
        })

    def get_empresas_by_cnae_provincia(self, cnae: str, provincia: str, max_pages: int = 50) -> List[Dict]:
        """Obtiene lista de empresas por CNAE y provincia (con paginación)"""
        cnae_path = CNAE_URLS.get(cnae)
        if not cnae_path:
            print(f"[ERROR] CNAE {cnae} no configurado")
            return []

        prov = PROVINCIAS.get(provincia.lower(), provincia.lower())
        base_url = f"{self.BASE_URL}{cnae_path}?provincia={prov}"

        print(f"Obteniendo empresas CNAE {cnae} en {provincia.upper()}...")

        all_empresas = []
        page = 1

        while page <= max_pages:
            url = base_url if page == 1 else f"{base_url}&pagina={page}"

            try:
                response = self.session.get(url, timeout=30)
                if response.status_code != 200:
                    print(f"[ERROR] HTTP {response.status_code}")
                    break

                empresas = self._parse_empresas_list(response.text, cnae, provincia)

                if not empresas:
                    break

                all_empresas.extend(empresas)

                # Detectar si hay más páginas
                if 'pagina=' + str(page + 1) not in response.text and 'Siguiente' not in response.text:
                    break

                print(f"    Página {page}: {len(empresas)} empresas (total: {len(all_empresas)})")
                page += 1
                time.sleep(0.3)  # Rate limit

            except Exception as e:
                print(f"[ERROR] {e}")
                break

        print(f"Encontradas: {len(all_empresas)} empresas en {page} páginas")
        return all_empresas

    def _parse_empresas_list(self, html: str, cnae: str, provincia: str) -> List[Dict]:
        """Parsea lista de empresas"""
        soup = BeautifulSoup(html, "lxml")
        empresas = []

        # Buscar enlaces a empresas
        for link in soup.select("a[href*='/empresa/']"):
            nombre = link.get_text(strip=True)
            href = link.get("href", "")

            if not nombre or len(nombre) < 3:
                continue
            # Filtrar basura
            if "ver empresa" in nombre.lower() or nombre.lower() == "ver":
                continue

            # Extraer slug de URL
            slug = href.split("/empresa/")[-1].rstrip("/") if "/empresa/" in href else ""

            empresa = {
                "nombre": nombre,
                "slug": slug,
                "cnae": cnae,
                "provincia_busqueda": provincia,
                "url_empresia": f"https://www.empresia.es{href}" if href.startswith("/") else href,
            }
            empresas.append(empresa)

        # Eliminar duplicados por nombre
        seen = set()
        unique = []
        for e in empresas:
            if e["nombre"] not in seen:
                seen.add(e["nombre"])
                unique.append(e)

        print(f"Encontradas: {len(unique)} empresas")
        return unique

    def _clean_text(self, text: str) -> str:
        """Limpia texto de espacios extra y caracteres basura"""
        if not text:
            return ""
        # Eliminar saltos de línea y espacios múltiples
        text = re.sub(r'\s+', ' ', text)
        # Eliminar texto de UI de Empresia
        noise = [
            'Informe avanzado en Axesor', 'Seguir', 'Dejar de seguir',
            'Balances y cuentas de resultados', 'Información sobre balances',
            'Anuncios en boletines oficiales', 'Resumen cronológico',
            'Informe de la empresa', 'Cargando...', 'Datos de ',
            'Ver en Google Maps', 'Ver mapa',
        ]
        for n in noise:
            text = text.replace(n, '')
        return text.strip()

    def _extract_between(self, text: str, start: str, end_patterns: list) -> str:
        """Extrae texto entre un patrón inicial y varios posibles finales"""
        start_match = re.search(re.escape(start), text, re.I)
        if not start_match:
            return ""

        remaining = text[start_match.end():]

        # Buscar el final más cercano
        end_pos = len(remaining)
        for pattern in end_patterns:
            match = re.search(pattern, remaining, re.I)
            if match and match.start() < end_pos:
                end_pos = match.start()

        result = remaining[:end_pos].strip()
        # Limpiar caracteres iniciales como ":" o espacios
        result = re.sub(r'^[:\s]+', '', result)
        return self._clean_text(result)

    def get_empresa_details(self, url: str) -> Dict:
        """Obtiene detalles de empresa desde Empresia con parsing mejorado"""
        data = {}
        try:
            response = self.session.get(url, timeout=30)
            if response.status_code != 200:
                return data

            soup = BeautifulSoup(response.text, "lxml")

            # Limpiar scripts y estilos
            for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
                tag.decompose()

            text = soup.get_text(separator=' ')
            text = self._clean_text(text)
            html = response.text

            # === CIF (muy fiable) ===
            cif_match = re.search(r'CIF[:\s]*([A-Z]\d{7}[A-Z0-9])', text)
            if cif_match:
                data["cif"] = cif_match.group(1)
            else:
                # Fallback: buscar CIF suelto
                cif_match = re.search(r'\b([A-Z]\d{7}[A-Z0-9])\b', html)
                if cif_match:
                    data["cif"] = cif_match.group(1)

            # === Teléfonos (buscar en contexto) ===
            tel_match = re.search(r'(\d{9})\s*(?:\d{9})?', text)
            if tel_match:
                telefonos = re.findall(r'\b(9\d{8}|6\d{8}|7\d{8})\b', text)
                # Filtrar números que no son teléfonos (como CIFs parciales)
                telefonos = [t for t in telefonos if not re.match(r'[A-Z]', text[max(0, text.find(t)-1):text.find(t)])]
                if telefonos:
                    data["telefono"] = telefonos[0]
                    if len(telefonos) > 1 and telefonos[1] != telefonos[0]:
                        data["telefono2"] = telefonos[1]

            # === Dirección (buscar patrón CP + ciudad entre paréntesis) ===
            # Empresia usa formato: "CALLE X, 123 17001 (CIUDAD)" o "17001 CIUDAD"
            addr_match = re.search(
                r'(\d{5})\s*\(?([A-ZÁÉÍÓÚÑ][A-Za-záéíóúñ\s]+?)\)?(?:\s*\)|\.|\s+(?:Ver|CIF|CNAE|Ventas|Fecha|Objeto|Capital))',
                text
            )
            if addr_match:
                cp = addr_match.group(1)
                ciudad = addr_match.group(2).strip()
                # Limpiar ciudad de basura
                ciudad = re.sub(r'\s*(Ver|CIF|CNAE|Ventas|Fecha|Objeto|Capital).*$', '', ciudad, flags=re.I).strip()

                # Solo guardar si la ciudad tiene más de 2 caracteres
                if len(ciudad) > 2:
                    data["codigo_postal"] = cp
                    data["localidad"] = ciudad.upper()

                    # Buscar la dirección antes del CP
                    pre_cp = text[:text.find(cp)]
                    # Buscar la última dirección antes del CP
                    dir_match = re.search(
                        r'([A-ZÁÉÍÓÚÑ][A-Za-záéíóúñ\s,/.()-]+?,?\s*\d{1,4}[A-Za-z]?)\s*$',
                        pre_cp[-100:] if len(pre_cp) > 100 else pre_cp
                    )
                    if dir_match:
                        direccion = dir_match.group(1).strip()
                        # Limpiar nombre de empresa repetido
                        direccion = re.sub(r'^[A-Z\s]+SL\s*', '', direccion)
                        direccion = re.sub(r'^[A-Z\s]+SA\s*', '', direccion)
                        if len(direccion) > 5:
                            data["direccion"] = direccion

            # === Web ===
            web_match = re.search(r'(www\.[a-zA-Z0-9.-]+\.[a-z]{2,})', text, re.I)
            if web_match:
                data["web"] = web_match.group(1).lower()

            # === Ventas/Facturación ===
            fact_match = re.search(r'Ventas[:\s]*(\d+[.,]?\d*)\s*M?\s*€', text, re.I)
            if fact_match:
                data["facturacion_millones"] = fact_match.group(1).replace(',', '.')

            # === Empleados ===
            emp_match = re.search(r'(?:N[úu]mero\s*)?[Ee]mpleados[:\s]*(\d+)', text)
            if emp_match:
                data["empleados"] = int(emp_match.group(1))

            # === Capital Social ===
            cap_match = re.search(r'Capital\s*social[:\s]*([0-9.,]+)\s*€?', text, re.I)
            if cap_match:
                capital = cap_match.group(1)
                # Validar que es un número razonable (no un año)
                if len(capital.replace('.', '').replace(',', '')) > 4:
                    data["capital_social"] = capital

            # === Fecha Constitución ===
            const_match = re.search(r'Fecha\s*constituci[oó]n[:\s]*(\d{1,2}/\d{1,2}/\d{4})', text, re.I)
            if const_match:
                data["fecha_constitucion"] = const_match.group(1)

            # === Antigüedad ===
            ant_match = re.search(r'Antig[üu]edad[:\s]*(\d+)\s*a[ñn]os', text, re.I)
            if ant_match:
                data["antiguedad_anos"] = int(ant_match.group(1))

            # === Estado ===
            if re.search(r'\bACTIVA\b', text):
                data["estado"] = "ACTIVA"
            elif re.search(r'\bEXTINGUIDA\b', text):
                data["estado"] = "EXTINGUIDA"
            elif re.search(r'\bINACTIVA\b', text):
                data["estado"] = "INACTIVA"

            # === Forma jurídica (del nombre o CIF) ===
            cif = data.get("cif", "")
            if cif.startswith('B'):
                data["forma_juridica"] = "SL"
            elif cif.startswith('A'):
                data["forma_juridica"] = "SA"
            elif cif.startswith('F'):
                data["forma_juridica"] = "COOP"

            # === Objeto Social (mejorado) ===
            # Buscar explícitamente "Objeto social:" seguido del texto
            obj_match = re.search(
                r'Objeto\s*social[:\s]+([A-ZÁÉÍÓÚÑL][a-záéíóúñ][^.]{15,300}\.)',
                text, re.I
            )
            if obj_match:
                objeto = obj_match.group(1).strip()
                # Limpiar basura final
                objeto = re.sub(r'\s*(Registro|Últimas|Órgano|Informe|Capital|Ventas).*$', '', objeto, flags=re.I)
                # NO guardar si empieza con CNAE (es basura)
                if not objeto.upper().startswith('CNAE'):
                    data["objeto_social"] = objeto

            # === Últimas cuentas ===
            cuentas_match = re.search(r'[Úú]ltimas\s*cuentas[:\s]*(?:depositadas\s*)?(\d{4})', text, re.I)
            if cuentas_match:
                data["ultimas_cuentas"] = cuentas_match.group(1)

            # === Registro Mercantil ===
            rm_match = re.search(r'Registro[:\s]*([A-Za-záéíóúñ]{4,20})(?:\s|$|Ú)', text)
            if rm_match:
                data["registro_mercantil"] = rm_match.group(1).capitalize()

        except Exception as e:
            pass

        return data

    def enrich_from_empresia(self, empresas: List[Dict], verbose: bool = False) -> List[Dict]:
        """Enriquece empresas con datos directos de Empresia"""
        total = len(empresas)
        encontradas = 0

        for i, empresa in enumerate(empresas):
            nombre = empresa.get("nombre", "")
            url = empresa.get("url_empresia", "")

            if verbose:
                print(f"  [{i+1}/{total}] {nombre[:40]}...", end=" ", flush=True)

            if url:
                details = self.get_empresa_details(url)
                if details.get("cif"):
                    encontradas += 1
                    if verbose:
                        print(f"OK")
                    empresa.update(details)
                else:
                    if verbose:
                        print("Sin CIF")
            else:
                if verbose:
                    print("Sin URL")

            time.sleep(0.5)

        print(f"  Enriquecidas: {encontradas}/{total}")
        return empresas

    def enrich_with_datoscif(self, empresas: List[Dict]) -> List[Dict]:
        """Enriquece empresas con datos de DatosCIF (alternativa)"""
        from datoscif_scraper import DatosCIFScraper

        datoscif = DatosCIFScraper()
        total = len(empresas)

        for i, empresa in enumerate(empresas):
            nombre = empresa.get("nombre", "")
            print(f"  [{i+1}/{total}] {nombre[:40]}...", end=" ", flush=True)

            result = datoscif.search_empresa(nombre)

            if result and "cif" in result:
                print(f"OK - {result['cif']}")
                empresa.update({
                    "cif": result.get("cif"),
                    "telefono": result.get("telefono"),
                    "web": result.get("web"),
                    "capital_social": result.get("capital_social"),
                    "localidad": result.get("localidad"),
                    "provincia": result.get("provincia"),
                    "url_datoscif": result.get("url_datoscif"),
                    "fecha_constitucion": result.get("fecha_constitucion"),
                    "objeto_social": result.get("objeto_social"),
                    "estado": result.get("estado"),
                })
            else:
                print("No encontrada en DatosCIF")

            time.sleep(1)

        return empresas


if __name__ == "__main__":
    import pandas as pd
    from datetime import datetime

    scraper = EmpresiaScraper()

    # Obtener empresas CNAE 2561 en Lleida (Tratamiento y revestimiento de metales)
    empresas = scraper.get_empresas_by_cnae_provincia("2561", "lleida")

    if empresas:
        print(f"\nEnriqueciendo {len(empresas)} empresas desde Empresia...")
        empresas = scraper.enrich_from_empresia(empresas)

        # Guardar
        output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")
        os.makedirs(output_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        output_file = os.path.join(output_dir, f"cnae_2562_lleida_{timestamp}.csv")

        df = pd.DataFrame(empresas)
        df.to_csv(output_file, index=False, encoding='utf-8-sig')

        # Resumen
        con_cif = sum(1 for e in empresas if e.get("cif"))
        print(f"\n{'='*60}")
        print(f"  COMPLETADO")
        print(f"{'='*60}")
        print(f"  Total empresas: {len(empresas)}")
        print(f"  Con CIF: {con_cif}")
        print(f"  Archivo: {output_file}")
        print(f"{'='*60}")

"""
Scraper para Guía Empresas (guiaempresas.universia.es)
Obtiene: nombre, CIF, dirección, CNAE, empleados (estimado), ventas (estimado)
"""
import requests
from bs4 import BeautifulSoup
import time
import random
from fake_useragent import UserAgent
from typing import List, Dict, Optional
import re


class GuiaEmpresasScraper:
    BASE_URL = "https://guiaempresas.universia.es"

    # Mapeo provincias a URL
    PROVINCIAS = {
        "lleida": "lleida-lerida",
        "lerida": "lleida-lerida",
        "barcelona": "barcelona",
        "tarragona": "tarragona",
        "girona": "girona-gerona",
        "madrid": "madrid",
        "valencia": "valencia",
        "alicante": "alicante",
        "sevilla": "sevilla",
        "malaga": "malaga",
        "zaragoza": "zaragoza",
        "murcia": "murcia",
        "palma": "palma-de-mallorca",
        "bilbao": "vizcaya",
        "asturias": "asturias",
    }

    def __init__(self):
        self.ua = UserAgent()
        self.session = requests.Session()

    def _get_headers(self) -> dict:
        return {
            "User-Agent": self.ua.random,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }

    def _delay(self):
        """Delay aleatorio para evitar bloqueos"""
        time.sleep(random.uniform(2, 4))

    def search_by_cnae_provincia(self, cnae: str, provincia: str, max_pages: int = 5) -> List[Dict]:
        """
        Busca empresas por CNAE y provincia
        """
        provincia_url = self.PROVINCIAS.get(provincia.lower(), provincia.lower())
        empresas = []

        for page in range(1, max_pages + 1):
            print(f"  Página {page}/{max_pages}...")

            # URL de búsqueda por CNAE y provincia
            url = f"{self.BASE_URL}/actividad/{cnae}/localidad/{provincia_url}/"
            if page > 1:
                url = f"{self.BASE_URL}/actividad/{cnae}/localidad/{provincia_url}/pagina/{page}/"

            try:
                response = self.session.get(url, headers=self._get_headers(), timeout=30)

                if response.status_code == 404:
                    print(f"  No hay más páginas")
                    break

                if response.status_code != 200:
                    print(f"  Error HTTP {response.status_code}")
                    break

                soup = BeautifulSoup(response.text, "lxml")

                # Buscar listado de empresas
                items = soup.select("div.company-item, div.empresa-item, article.empresa, div.listado-empresa")

                if not items:
                    # Intentar estructura alternativa
                    items = soup.select("div.results-list div, ul.empresas li")

                if not items:
                    # Buscar enlaces a empresas directamente
                    links = soup.select("a[href*='/empresa/']")
                    for link in links:
                        href = link.get("href", "")
                        if "/empresa/" in href:
                            empresa_data = self._extract_from_link(link, provincia)
                            if empresa_data:
                                empresas.append(empresa_data)
                else:
                    for item in items:
                        empresa_data = self._extract_empresa(item, provincia)
                        if empresa_data:
                            empresas.append(empresa_data)

                # Verificar si hay siguiente página
                next_page = soup.select_one("a.next, a.siguiente, a[rel='next']")
                if not next_page and page > 1:
                    break

            except Exception as e:
                print(f"  Error en página {page}: {e}")
                break

            self._delay()

        return empresas

    def _extract_from_link(self, link, provincia: str) -> Optional[Dict]:
        """Extrae datos básicos de un enlace"""
        try:
            nombre = link.get_text(strip=True)
            url = link.get("href", "")

            if not nombre or len(nombre) < 3:
                return None

            # Obtener detalles de la página de empresa
            return self._get_empresa_details(url, nombre, provincia)

        except Exception:
            return None

    def _extract_empresa(self, item, provincia: str) -> Optional[Dict]:
        """Extrae datos de un item de empresa"""
        try:
            # Buscar nombre
            nombre_elem = item.select_one("h2 a, h3 a, a.nombre, .company-name a")
            if not nombre_elem:
                nombre_elem = item.select_one("a")

            if not nombre_elem:
                return None

            nombre = nombre_elem.get_text(strip=True)
            url = nombre_elem.get("href", "")

            if not nombre or len(nombre) < 3:
                return None

            # Obtener detalles completos
            return self._get_empresa_details(url, nombre, provincia)

        except Exception:
            return None

    def _get_empresa_details(self, url: str, nombre: str, provincia: str) -> Optional[Dict]:
        """Obtiene detalles de una empresa desde su página"""
        try:
            if not url.startswith("http"):
                url = self.BASE_URL + url

            self._delay()
            response = self.session.get(url, headers=self._get_headers(), timeout=30)

            if response.status_code != 200:
                return {"nombre": nombre, "provincia": provincia, "url": url}

            soup = BeautifulSoup(response.text, "lxml")

            data = {
                "nombre": nombre,
                "url": url,
                "provincia": provincia,
            }

            # Extraer CIF
            cif_elem = soup.find(string=re.compile(r"CIF|NIF|C\.I\.F", re.I))
            if cif_elem:
                parent = cif_elem.find_parent()
                if parent:
                    cif_match = re.search(r"[A-Z]\d{7}[A-Z0-9]", parent.get_text())
                    if cif_match:
                        data["cif"] = cif_match.group()

            # Buscar en tabla de datos
            for row in soup.select("tr, div.dato, p.info"):
                text = row.get_text(" ", strip=True).lower()
                full_text = row.get_text(" ", strip=True)

                if "cif" in text or "nif" in text:
                    cif_match = re.search(r"[A-Z]\d{7}[A-Z0-9]", full_text.upper())
                    if cif_match:
                        data["cif"] = cif_match.group()

                elif "direcci" in text or "domicilio" in text:
                    # Extraer dirección
                    addr = re.sub(r"(direcci[oó]n|domicilio)[:\s]*", "", full_text, flags=re.I)
                    if len(addr) > 5:
                        data["direccion"] = addr[:200]

                elif "empleado" in text or "trabajador" in text:
                    # Extraer número empleados
                    emp_match = re.search(r"(\d+)\s*(empleado|trabajador)", text)
                    if emp_match:
                        data["empleados"] = emp_match.group(1)
                    else:
                        # Buscar rango
                        range_match = re.search(r"(\d+)\s*[-a]\s*(\d+)", text)
                        if range_match:
                            data["empleados_rango"] = f"{range_match.group(1)}-{range_match.group(2)}"

                elif "cnae" in text:
                    cnae_match = re.search(r"(\d{4})", full_text)
                    if cnae_match:
                        data["cnae"] = cnae_match.group(1)

                elif "capital" in text:
                    cap_match = re.search(r"([\d.,]+)\s*(€|eur)", text, re.I)
                    if cap_match:
                        data["capital"] = cap_match.group(1).replace(".", "").replace(",", ".")

                elif "constituci" in text or "fundaci" in text:
                    year_match = re.search(r"(19|20)\d{2}", full_text)
                    if year_match:
                        data["año_constitucion"] = year_match.group()

                elif "actividad" in text or "objeto" in text:
                    # Actividad/objeto social
                    act = re.sub(r"(actividad|objeto)[:\s]*", "", full_text, flags=re.I)
                    if len(act) > 10:
                        data["actividad"] = act[:300]

            # Buscar teléfono
            tel_match = re.search(r"(\+34\s?)?[69]\d{2}[\s.-]?\d{3}[\s.-]?\d{3}", response.text)
            if tel_match:
                data["telefono"] = tel_match.group().replace(" ", "").replace(".", "").replace("-", "")

            # Buscar email
            email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", response.text)
            if email_match:
                email = email_match.group()
                if not any(x in email.lower() for x in ["example", "test", "universia", "einforma"]):
                    data["email"] = email

            return data

        except Exception as e:
            return {"nombre": nombre, "provincia": provincia, "url": url, "error": str(e)}


if __name__ == "__main__":
    scraper = GuiaEmpresasScraper()
    empresas = scraper.search_by_cnae_provincia("2562", "lleida", max_pages=3)
    print(f"\nEncontradas {len(empresas)} empresas")
    for emp in empresas[:5]:
        print(emp)

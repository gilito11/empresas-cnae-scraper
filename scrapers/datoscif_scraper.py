"""
Scraper de DatosCIF.es - Información de empresas españolas
Fuente: https://www.datoscif.es
"""
import re
import time
from typing import Optional, Dict, List
import requests
from bs4 import BeautifulSoup


class DatosCIFScraper:
    BASE_URL = "https://www.datoscif.es"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/121.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9",
        })

    def _slugify(self, nombre: str) -> str:
        """Convierte nombre de empresa a slug URL"""
        slug = nombre.lower()
        slug = re.sub(r'[áàä]', 'a', slug)
        slug = re.sub(r'[éèë]', 'e', slug)
        slug = re.sub(r'[íìï]', 'i', slug)
        slug = re.sub(r'[óòö]', 'o', slug)
        slug = re.sub(r'[úùü]', 'u', slug)
        slug = re.sub(r'ñ', 'n', slug)
        slug = re.sub(r'[^a-z0-9\s-]', '', slug)
        slug = re.sub(r'\s+', '-', slug.strip())
        slug = re.sub(r'-+', '-', slug)
        return slug

    def search_empresa(self, nombre: str) -> Optional[Dict]:
        """Busca una empresa por nombre"""
        slug = self._slugify(nombre)
        url = f"{self.BASE_URL}/empresa/{slug}"

        try:
            response = self.session.get(url, timeout=30)

            if response.status_code == 404:
                # Intentar búsqueda
                return self._search_by_query(nombre)

            if response.status_code != 200:
                return {"nombre_buscado": nombre, "error": f"HTTP {response.status_code}"}

            return self._parse_empresa_page(response.text, nombre, url)

        except Exception as e:
            return {"nombre_buscado": nombre, "error": str(e)[:50]}

    def _search_by_query(self, nombre: str) -> Optional[Dict]:
        """Busca empresa usando el buscador"""
        search_url = f"{self.BASE_URL}/buscar"

        try:
            response = self.session.get(search_url, params={"q": nombre}, timeout=30)

            if response.status_code != 200:
                return {"nombre_buscado": nombre, "status": "no_encontrada"}

            soup = BeautifulSoup(response.text, "lxml")

            # Buscar primer resultado
            link = soup.select_one("a[href*='/empresa/']")
            if not link:
                return {"nombre_buscado": nombre, "status": "no_encontrada"}

            href = link.get("href", "")
            if not href.startswith("http"):
                href = self.BASE_URL + href

            # Obtener detalles
            detail_response = self.session.get(href, timeout=30)
            if detail_response.status_code == 200:
                return self._parse_empresa_page(detail_response.text, nombre, href)

            return {"nombre_buscado": nombre, "status": "no_encontrada"}

        except Exception as e:
            return {"nombre_buscado": nombre, "error": str(e)[:50]}

    def _parse_empresa_page(self, html: str, nombre_buscado: str, url: str) -> Dict:
        """Parsea página de detalle de empresa"""
        data = {
            "nombre_buscado": nombre_buscado,
            "url_datoscif": url,
        }

        soup = BeautifulSoup(html, "lxml")
        text = soup.get_text()

        # Nombre
        h1 = soup.select_one("h1")
        if h1:
            data["nombre"] = h1.get_text(strip=True)

        # CIF
        cif_match = re.search(r'\b([A-Z]\d{7}[A-Z0-9])\b', html)
        if cif_match:
            data["cif"] = cif_match.group(1)

        # Teléfono (formato español: 9X XXX XX XX o similar)
        tel_match = re.search(r'(?:Tel[eé]fono|Phone)?[:\s]*(\d{2,3}[\s.-]?\d{2,3}[\s.-]?\d{2,3}[\s.-]?\d{2,3})', text, re.I)
        if tel_match:
            phone = re.sub(r'[\s.-]', '', tel_match.group(1))
            if len(phone) >= 9:
                data["telefono"] = tel_match.group(1).strip()

        # Website
        web_match = re.search(r'(?:Web|Website|Sitio)[:\s]*(www\.[a-zA-Z0-9.-]+\.[a-z]{2,})', text, re.I)
        if web_match:
            data["web"] = web_match.group(1)
        else:
            # Buscar en enlaces
            for a in soup.select("a[href*='http']"):
                href = a.get("href", "")
                if "datoscif" not in href and "facebook" not in href and "twitter" not in href:
                    if re.match(r'https?://(www\.)?[a-zA-Z0-9.-]+\.[a-z]{2,}', href):
                        data["web"] = href.replace("http://", "").replace("https://", "")
                        break

        # Capital
        cap_match = re.search(r'Capital\s*(?:Social)?[:\s]*([0-9.,]+)\s*(?:Euros?|EUR)?', text, re.I)
        if cap_match:
            data["capital_social"] = cap_match.group(1).strip()

        # Localidad/Provincia
        loc_match = re.search(r'(?:Localidad|Ubicaci[oó]n|Domicilio)[:\s]*([^,\n]+),?\s*([A-Za-záéíóúÁÉÍÓÚñÑ\s]+)?', text, re.I)
        if loc_match:
            data["localidad"] = loc_match.group(1).strip()[:50]
            if loc_match.group(2):
                prov = loc_match.group(2).strip()
                if len(prov) > 2 and len(prov) < 30:
                    data["provincia"] = prov

        # CNAE
        cnae_match = re.search(r'CNAE[:\s]*(\d{4})', text, re.I)
        if cnae_match:
            data["cnae"] = cnae_match.group(1)

        # Objeto social
        obj_match = re.search(r'Objeto\s*(?:Social)?[:\s]*([^\n]+)', text, re.I)
        if obj_match:
            data["objeto_social"] = obj_match.group(1).strip()[:300]

        # Constitucion
        const_match = re.search(r'(?:Constituci[oó]n|Fundada?)[:\s]*(\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{4})', text, re.I)
        if const_match:
            data["fecha_constitucion"] = const_match.group(1)

        # Estado
        if "Activa" in text or "activa" in text:
            data["estado"] = "Activa"
        elif "Inactiva" in text or "inactiva" in text or "Extinta" in text:
            data["estado"] = "Inactiva"

        return data

    def search_empresas_batch(self, nombres: List[str]) -> List[Dict]:
        """Busca múltiples empresas"""
        results = []
        total = len(nombres)

        for i, nombre in enumerate(nombres):
            print(f"  [{i+1}/{total}] {nombre[:40]}...", end=" ", flush=True)

            result = self.search_empresa(nombre)

            if result and "cif" in result:
                print(f"OK - {result.get('cif', '-')}")
            elif result and "error" in result:
                print(f"Error: {result.get('error', '')[:30]}")
            else:
                print("No encontrada")

            results.append(result)
            time.sleep(1)  # Rate limit

        return results


if __name__ == "__main__":
    scraper = DatosCIFScraper()
    results = scraper.search_empresas_batch(["TELEFONICA SA", "SEAT SA"])
    for r in results:
        print(r)

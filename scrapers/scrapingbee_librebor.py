"""
Scraper de LibreBOR usando ScrapingBee (bypass incluido)
Coste: ~10 credits/request con JS rendering
"""
import os
import re
import time
from typing import Optional, Dict, List
import requests
from bs4 import BeautifulSoup


class ScrapingBeeLibreBORScraper:
    BASE_URL = "https://librebor.me"
    SCRAPINGBEE_URL = "https://app.scrapingbee.com/api/v1/"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("SCRAPINGBEE_API_KEY")
        if not self.api_key:
            raise ValueError("SCRAPINGBEE_API_KEY no configurado")

    def _fetch(self, url: str) -> Optional[str]:
        """Fetch URL usando ScrapingBee"""
        params = {
            "api_key": self.api_key,
            "url": url,
            "render_js": "true",  # Necesario para Cloudflare
            "premium_proxy": "true",  # Mejor bypass
            "country_code": "es",
        }

        try:
            response = requests.get(self.SCRAPINGBEE_URL, params=params, timeout=60)
            if response.status_code == 200:
                return response.text
            else:
                print(f"    ScrapingBee error: {response.status_code}")
                return None
        except Exception as e:
            print(f"    Error: {e}")
            return None

    def search_empresa(self, nombre: str) -> Optional[Dict]:
        """Busca una empresa por nombre"""
        search_url = f"{self.BASE_URL}/buscar/?q={nombre.replace(' ', '+')}"
        html = self._fetch(search_url)

        if not html:
            return {"nombre_buscado": nombre, "error": "fetch_failed"}

        if "No se han encontrado" in html or "0 resultados" in html:
            return {"nombre_buscado": nombre, "status": "no_encontrada"}

        soup = BeautifulSoup(html, "lxml")

        # Buscar enlace a empresa
        empresa_link = soup.select_one("a[href*='/empresa/']")

        if not empresa_link:
            return {"nombre_buscado": nombre, "status": "no_encontrada"}

        href = empresa_link.get("href", "")
        if not href.startswith("http"):
            href = self.BASE_URL + href

        return self.get_empresa_details(href, nombre)

    def get_empresa_details(self, url: str, nombre_buscado: str = "") -> Dict:
        """Obtiene detalles de una empresa"""
        html = self._fetch(url)

        if not html:
            return {"nombre_buscado": nombre_buscado, "url_librebor": url, "error": "fetch_failed"}

        data = {
            "nombre_buscado": nombre_buscado,
            "url_librebor": url,
        }

        soup = BeautifulSoup(html, "lxml")

        # Nombre
        h1 = soup.select_one("h1")
        if h1:
            data["nombre"] = h1.get_text(strip=True)

        # CIF
        cif_match = re.search(r"\b([A-Z]\d{7}[A-Z0-9])\b", html)
        if cif_match:
            data["cif"] = cif_match.group(1)

        text = soup.get_text()

        # Domicilio
        dom_match = re.search(r"Domicilio[:\s]+([^\n]+)", text, re.I)
        if dom_match:
            data["domicilio"] = dom_match.group(1).strip()[:200]

        # Provincia
        prov_match = re.search(r"Provincia[:\s]+([^\n]+)", text, re.I)
        if prov_match:
            data["provincia"] = prov_match.group(1).strip()

        # CNAE
        cnae_match = re.search(r"CNAE[:\s]+(\d{4})", text, re.I)
        if cnae_match:
            data["cnae"] = cnae_match.group(1)

        # Capital
        cap_match = re.search(r"Capital[:\s]+([\d.,]+)", text, re.I)
        if cap_match:
            data["capital_social"] = cap_match.group(1)

        # Constitucion
        fecha_match = re.search(r"Constituci[oó]n[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{4})", text, re.I)
        if fecha_match:
            data["fecha_constitucion"] = fecha_match.group(1)

        # Estado
        estado_match = re.search(r"Estado[:\s]+([^\n]+)", text, re.I)
        if estado_match:
            data["estado"] = estado_match.group(1).strip()[:50]

        # Objeto
        obj_match = re.search(r"Objeto[:\s]+([^\n]+)", text, re.I)
        if obj_match:
            data["objeto_social"] = obj_match.group(1).strip()[:300]

        return data

    def search_empresas_batch(self, nombres: List[str]) -> List[Dict]:
        """Busca multiples empresas"""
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
            time.sleep(0.5)  # Rate limit suave

        return results


if __name__ == "__main__":
    # Prueba
    scraper = ScrapingBeeLibreBORScraper()
    results = scraper.search_empresas_batch(["TELEFONICA SA", "SEAT SA"])
    for r in results:
        print(r)

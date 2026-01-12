"""
Scraper de LibreBOR usando Playwright (bypass Cloudflare)
"""
import re
import time
from typing import Optional, Dict, List
from playwright.sync_api import sync_playwright, Page, Browser


class PlaywrightLibreBORScraper:
    BASE_URL = "https://librebor.me"

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def start(self):
        """Inicia el navegador"""
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ]
        )
        context = self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            locale="es-ES",
        )
        self.page = context.new_page()

        # Bypass Cloudflare
        print("  Iniciando navegador, esperando Cloudflare...")
        try:
            self.page.goto(self.BASE_URL, timeout=120000)
            # Esperar a que pase el challenge (max 60 segundos)
            for i in range(30):
                content = self.page.content()
                if "Just a moment" not in content and "Enable JavaScript" not in content:
                    print("  Cloudflare bypasseado!")
                    return
                time.sleep(2)
            print("  Warning: Cloudflare challenge no resuelto")
        except Exception as e:
            print(f"  Error inicial: {e}")

    def close(self):
        """Cierra el navegador"""
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()

    def search_empresa(self, nombre: str) -> Optional[Dict]:
        """Busca una empresa por nombre"""
        try:
            search_url = f"{self.BASE_URL}/buscar/?q={nombre.replace(' ', '+')}"
            self.page.goto(search_url, timeout=60000)

            # Esperar contenido
            for _ in range(15):
                content = self.page.content()
                if "Just a moment" not in content:
                    break
                time.sleep(2)

            time.sleep(2)
            content = self.page.content()

            if "No se han encontrado" in content or "0 resultados" in content:
                return {"nombre_buscado": nombre, "status": "no_encontrada"}

            # Buscar enlace a empresa
            empresa_link = self.page.query_selector("a[href*='/empresa/']")

            if not empresa_link:
                empresa_link = self.page.query_selector(".resultado a, .empresa a")

            if not empresa_link:
                return {"nombre_buscado": nombre, "status": "no_encontrada"}

            href = empresa_link.get_attribute("href")
            if not href.startswith("http"):
                href = self.BASE_URL + href

            return self.get_empresa_details(href, nombre)

        except Exception as e:
            return {"nombre_buscado": nombre, "error": str(e)[:50]}

    def get_empresa_details(self, url: str, nombre_buscado: str = "") -> Dict:
        """Obtiene detalles de una empresa"""
        try:
            self.page.goto(url, timeout=60000)

            # Esperar bypass
            for _ in range(10):
                content = self.page.content()
                if "Just a moment" not in content:
                    break
                time.sleep(2)

            time.sleep(2)

            data = {
                "nombre_buscado": nombre_buscado,
                "url_librebor": url,
            }

            content = self.page.content()

            # Nombre
            h1 = self.page.query_selector("h1")
            if h1:
                data["nombre"] = h1.inner_text().strip()

            # CIF
            cif_match = re.search(r"\b([A-Z]\d{7}[A-Z0-9])\b", content)
            if cif_match:
                data["cif"] = cif_match.group(1)

            text = self.page.inner_text("body")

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

        except Exception as e:
            return {"nombre_buscado": nombre_buscado, "url_librebor": url, "error": str(e)[:50]}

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
                print(f"Error: {result['error'][:30]}")
            else:
                print("No encontrada")

            results.append(result)
            time.sleep(1)

        return results


if __name__ == "__main__":
    with PlaywrightLibreBORScraper(headless=False) as scraper:
        results = scraper.search_empresas_batch(["TELEFONICA SA", "INDITEX SA"])
        for r in results:
            print(r)

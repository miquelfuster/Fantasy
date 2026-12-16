"""Recorrido visual de auditoría con el proveedor público real. Solo rama de revisión."""
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "editorial-review"
URL = "http://127.0.0.1:8513"


def assert_viewport(page):
    assert page.get_by_test_id("stException").count() == 0
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
    assert page.evaluate("""() => [...document.querySelectorAll('.tactical-field')].every(field => {
        const rect = field.getBoundingClientRect();
        return [...field.querySelectorAll('.tactical-player')].every(player => {
          const p = player.getBoundingClientRect();
          return p.left >= rect.left - 2 && p.right <= rect.right + 2 &&
                 p.top >= rect.top - 2 && p.bottom <= rect.bottom + 2;
        });
    })""")


def capture(page, selector, name):
    locator = page.locator(selector).first
    locator.wait_for(timeout=30000)
    locator.screenshot(path=str(OUT / name), timeout=30000)


def main():
    OUT.mkdir(exist_ok=True)
    with (OUT / "streamlit.log").open("w") as log:
        proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py",
                                 "--server.headless=true", "--server.address=127.0.0.1",
                                 "--server.port=8513", "--browser.gatherUsageStats=false"],
                                cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(90):
                try:
                    with urlopen(URL + "/_stcore/health", timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(.5)
            else:
                raise RuntimeError("Streamlit no responde")
            with sync_playwright() as p:
                browser = p.chromium.launch()
                for width in (390, 1440):
                    page = browser.new_page(viewport={"width": width, "height": 900}, device_scale_factor=1)
                    page.goto(URL, wait_until="domcontentloaded")
                    page.get_by_text("LaLiga Fantasy · lectura pública", exact=False).wait_for(timeout=60000)
                    page.get_by_role("button", name="Calcular mejor once").wait_for(timeout=30000)
                    page.screenshot(path=str(OUT / f"optimizador-{width}.png"))
                    page.get_by_role("button", name="Calcular mejor once").click(timeout=30000)
                    page.get_by_role("heading", name="Tu mejor once").wait_for(timeout=30000)
                    assert page.locator(".tactical-player").count() == 11
                    assert_viewport(page)
                    capture(page, ".pitch-panel", f"campo-{width}.png")
                    capture(page, ".route-guide", f"guia-{width}.png")
                    capture(page, ".scenario-ticket", f"configuracion-{width}.png")
                    page.get_by_role("button", name="Mi equipo", exact=True).click(timeout=30000)
                    page.get_by_role("button", name="Generar equipo aleatorio").click(timeout=30000)
                    page.get_by_text("Simulación activa", exact=False).wait_for(timeout=30000)
                    page.get_by_role("button", name="Optimizar mi equipo").click(timeout=30000)
                    page.get_by_role("heading", name="Plan de fichajes").wait_for(timeout=30000)
                    page.locator(".balance-equation").wait_for(timeout=30000)
                    assert page.locator(".movement-report").count() == 2
                    assert page.locator(".tactical-board").count() == 2
                    assert_viewport(page)
                    capture(page, ".comparison-strip", f"comparativa-{width}.png")
                    capture(page, ".transfer-overview", f"resumen-{width}.png")
                    page.locator(".tactical-board").nth(0).screenshot(path=str(OUT / f"antes-{width}.png"))
                    page.locator(".tactical-board").nth(1).screenshot(path=str(OUT / f"despues-{width}.png"))
                    page.locator(".movement-report").nth(0).screenshot(path=str(OUT / f"ventas-{width}.png"))
                    page.locator(".movement-report").nth(1).screenshot(path=str(OUT / f"compras-{width}.png"))
                    capture(page, ".balance-equation", f"saldo-{width}.png")
                    page.get_by_role("button", name="Mercado", exact=True).click(timeout=30000)
                    page.get_by_text("jugadores encontrados", exact=False).wait_for(timeout=30000)
                    assert_viewport(page)
                    page.screenshot(path=str(OUT / f"mercado-{width}.png"))
                    page.get_by_test_id("stDataFrame").first.screenshot(path=str(OUT / f"tabla-{width}.png"))
                    search=page.get_by_role("textbox",name="Buscar por jugador o club")
                    search.fill("sin coincidencia 999xyz")
                    search.press("Enter")
                    page.get_by_text("No hay jugadores que coincidan",exact=False).wait_for(timeout=30000)
                    page.get_by_role("button",name="Limpiar filtros").click(timeout=30000)
                    page.get_by_test_id("stDataFrame").first.wait_for(timeout=30000)
                    page.get_by_role("button", name="Análisis algorítmico", exact=True).click(timeout=30000)
                    page.get_by_role("button", name="Comparar cinco algoritmos").click(timeout=30000)
                    page.get_by_role("heading", name="Marcador de resultados").wait_for(timeout=30000)
                    assert page.locator(".race-row").count() == 5
                    assert_viewport(page)
                    capture(page, ".lab-verdict", f"veredicto-{width}.png")
                    capture(page, ".lab-takeaway", f"conclusion-{width}.png")
                    page.locator(".race-row").first.scroll_into_view_if_needed()
                    page.screenshot(path=str(OUT / f"laboratorio-{width}.png"))
                    page.get_by_text("Puntuaciones obtenidas", exact=True).scroll_into_view_if_needed()
                    page.screenshot(path=str(OUT / f"grafica-{width}.png"))
                    page.close()
                    print(f"EDITORIAL_LIVE_REVIEW {width}px cuatro pantallas y once verificado")
                browser.close()
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()

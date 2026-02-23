from playwright.sync_api import sync_playwright

class BrowserController:
    def __init__(self):
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=False)
        self.page = self.browser.new_page()

    def open_instagram(self):
        print("[Browser] Ouverture d'Instagram...")
        self.page.goto("https://www.instagram.com/")

    def apply_modulation(self, action_type):
        """Exécute le code JS correspondant à l'action demandée par la politique."""
        
        if action_type == "overlay_pause_2s":
            print("[Browser] -> Modulation : Pause visuelle de 2s")
            js_code = """
            let overlay = document.createElement('div');
            overlay.style.position = 'fixed';
            overlay.style.top = 0; overlay.style.left = 0;
            overlay.style.width = '100vw'; overlay.style.height = '100vh';
            overlay.style.backgroundColor = 'rgba(0,0,0,0.85)';
            overlay.style.zIndex = 9999;
            overlay.style.display = 'flex';
            overlay.style.alignItems = 'center';
            overlay.style.justifyContent = 'center';
            overlay.style.color = 'white';
            overlay.style.fontSize = '24px';
            overlay.style.fontFamily = 'Arial';
            overlay.innerText = 'Pause Cognitive...';
            document.body.appendChild(overlay);
            setTimeout(() => document.body.removeChild(overlay), 2000);
            """
            self.page.evaluate(js_code)
            
        elif action_type == "double_scroll_required":
            print("[Browser] -> Modulation : Double scroll (Simulation)")
            # Ici tu injecteras plus tard le JS complexe pour intercepter le 'wheel' event
            # et annuler (preventDefault) un événement sur deux.
            pass

    def close(self):
        self.browser.close()
        self.playwright.stop()
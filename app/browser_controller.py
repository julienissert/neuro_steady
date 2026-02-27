#browser_controller.py
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import WebDriverException

class BrowserController:
    def __init__(self):
        print("[Browser] Lancement de Chrome...")
        chrome_options = Options()
        chrome_options.add_argument("--disable-notifications")
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            self.last_url = "" 
        except Exception as e:
            print(f"[Erreur Browser] Impossible de lancer Chrome : {e}")

    def open_instagram(self):
        print("[Browser] Ouverture d'Instagram Reels...")
        self.driver.get("https://www.instagram.com/accounts/login/")
        
        print("\n" + "*"*60)
        print("* ACTION REQUISE : Connectez-vous à Instagram si besoin. *")
        print("* Lancez la première vidéo Reel, puis retournez au      *")
        print("* terminal pour laisser l'expérience commencer.         *")
        print("*"*60 + "\n")
        time.sleep(5)

    def has_user_scrolled(self):
        """
        Détecte un 'scroll' (commutation de contexte) en vérifiant si l'URL de la vidéo a changé.
        C'est 100% fiable car indépendant du moteur JavaScript d'Instagram.
        """
        try:
            current_url = self.driver.current_url
            
            # On vérifie qu'on est bien en train de regarder des Reels
            if "/reels/" in current_url:
                # Initialisation lors du chargement de la toute première vidéo
                if self.last_url == "":
                    self.last_url = current_url
                    return False
                
                # Si l'URL a changé, c'est que l'utilisateur a scrollé vers une nouvelle vidéo !
                if current_url != self.last_url:
                    self.last_url = current_url
                    return True
                    
        except WebDriverException:
            pass # Ignore les erreurs si le navigateur se rafraîchit
            
        return False

    def apply_modulation(self, action):
        if not action:
            return

        print(f"[Browser] Action : {action}")

        if action == "show_calibration_ui":
            js_calib = """
            if(!document.getElementById('neuro-calib')) {
                let banner = document.createElement('div');
                banner.id = 'neuro-calib';
                banner.style.position = 'fixed';
                banner.style.bottom = '10px';
                banner.style.right = '10px';
                banner.style.backgroundColor = '#3498db';
                banner.style.color = 'white';
                banner.style.padding = '10px';
                banner.style.borderRadius = '5px';
                banner.style.zIndex = '999999';
                banner.innerText = '⏱️ Calibration physiologique en cours (2 min)...';
                document.body.appendChild(banner);
            }
            """
            self._safe_execute(js_calib)

        elif action == "hide_calibration_ui":
            self._safe_execute("let el = document.getElementById('neuro-calib'); if(el) el.remove();")

        elif action == "hard_block_start" or action == "hard_block_update":
            js_block = """
            if(!document.getElementById('neuro-hard-block')) {
                // 1. On cache le contenu original pour forcer la coupure visuelle
                document.body.style.overflow = 'hidden'; 
                
                let overlay = document.createElement('div');
                overlay.id = 'neuro-hard-block';
                overlay.style.position = 'fixed';
                overlay.style.top = '0'; 
                overlay.style.left = '0'; 
                overlay.style.width = '100vw'; 
                overlay.style.height = '100vh';
                overlay.style.backgroundColor = 'rgba(255, 255, 255, 0.98)'; // Presque opaque
                overlay.style.color = '#2c3e50';
                overlay.style.display = 'flex';
                overlay.style.flexDirection = 'column';
                overlay.style.justifyContent = 'center';
                overlay.style.alignItems = 'center';
                overlay.style.fontFamily = 'Helvetica, Arial, sans-serif';
                overlay.style.zIndex = '2147483647'; // Maximum possible pour passer devant tout
                
                overlay.innerHTML = `
                    <div style="text-align: center; padding: 20px;">
                        <h1 style="font-size: 42px; color: #e74c3c;">⏸️ PAUSE OBLIGATOIRE</h1>
                        <p style="font-size: 22px; max-width: 600px; line-height: 1.6;">
                            <b>Surcharge Cognitive Détectée.</b><br><br>
                            Votre rythme cardiaque ou respiratoire est trop élevé.<br>
                            Instagram est bloqué jusqu'à ce que vous retrouviez votre calme.
                        </p>
                        <div style="margin-top: 30px; font-style: italic; color: #7f8c8d;">
                            Expirez profondément...
                        </div>
                    </div>
                `;
                document.body.appendChild(overlay);
            }
            """
            self._safe_execute(js_block)

        elif action == "hard_block_end":
            # On réactive le scroll et on enlève l'overlay
            self._safe_execute("""
                document.body.style.overflow = 'auto';
                let el = document.getElementById('neuro-hard-block'); 
                if(el) el.remove();
            """)

    def _safe_execute(self, script):
        """Fonction utilitaire pour éviter les crashs si la page charge."""
        try:
            self.driver.execute_script(script)
        except Exception as e:
            pass

    def close(self):
        print("[Browser] Fermeture du navigateur...")
        if hasattr(self, 'driver'):
            self.driver.quit()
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
                let overlay = document.createElement('div');
                overlay.id = 'neuro-hard-block';
                overlay.style.position = 'fixed';
                overlay.style.top = '0'; left: '0'; width = '100vw'; height = '100vh';
                overlay.style.backgroundColor = 'rgba(236, 240, 241, 0.95)'; // Fond clair apaisant
                overlay.style.color = '#2c3e50';
                overlay.style.display = 'flex';
                overlay.style.flexDirection = 'column';
                overlay.style.justifyContent = 'center';
                overlay.style.alignItems = 'center';
                overlay.style.fontFamily = 'sans-serif';
                overlay.style.zIndex = '999999';
                
                overlay.innerHTML = `
                    <h1 style="font-size: 40px; margin-bottom:10px;">Surcharge Cognitive Détectée</h1>
                    <p style="font-size: 20px; max-width: 600px; text-align: center;">
                        Votre corps montre des signes de stress numérique (Système Nerveux Sympathique activé).<br><br>
                        <b>Respirez lentement (6 à 12 cycles/min).</b><br>
                        L'interface se débloquera quand vos constantes cardiaques et cutanées seront stabilisées.
                    </p>
                `;
                document.body.appendChild(overlay);
            }
            """
            self._safe_execute(js_block)

        elif action == "hard_block_end":
            self._safe_execute("let el = document.getElementById('neuro-hard-block'); if(el) el.remove();")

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
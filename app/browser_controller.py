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
            # NOUVEAU : On va stocker l'URL de la vidéo en cours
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
        """
        Applique une friction comportementale ou visuelle directement sur l'écran du sujet.
        """
        if not action:
            return

        print(f"[Browser] Application de la modulation : {action}")

        if action == "overlay_pause_2s":
            # ---> PAUSE PHYSIOLOGIQUE
            # Création d'un "rideau noir" qui bloque la vidéo pendant 2 secondes
            js_pause = """
            let overlay = document.createElement('div');
            overlay.id = 'neuro-overlay';
            overlay.style.position = 'fixed';
            overlay.style.top = '0';
            overlay.style.left = '0';
            overlay.style.width = '100vw';
            overlay.style.height = '100vh';
            overlay.style.backgroundColor = 'rgba(0, 0, 0, 0.9)'; // Noir à 90% d'opacité
            overlay.style.color = 'white';
            overlay.style.display = 'flex';
            overlay.style.flexDirection = 'column';
            overlay.style.justifyContent = 'center';
            overlay.style.alignItems = 'center';
            overlay.style.fontFamily = 'sans-serif';
            overlay.style.fontSize = '30px';
            overlay.style.zIndex = '999999';
            
            overlay.innerHTML = '<b>Pause Physiologique</b><br><br><span style="font-size:20px;">Régulation cardiaque en cours...</span>';
            document.body.appendChild(overlay);
            
            // On retire le rideau après 2000 millisecondes (2 secondes)
            setTimeout(() => { 
                let el = document.getElementById('neuro-overlay');
                if(el) el.remove(); 
            }, 2000);
            """
            try:
                self.driver.execute_script(js_pause)
            except Exception as e:
                print(f"[Erreur Browser] Impossible d'appliquer la pause : {e}")

        elif action == "double_scroll_required":
            # ---> FRICTION DE SCROLL (MINDLESS SCROLLING)
            # Affiche un bandeau très visible indiquant qu'un effort supplémentaire est requis
            js_friction = """
            let banner = document.createElement('div');
            banner.id = 'neuro-banner';
            banner.style.position = 'fixed';
            banner.style.top = '50px';
            banner.style.left = '50%';
            banner.style.transform = 'translateX(-50%)';
            banner.style.backgroundColor = '#e74c3c'; // Rouge d'alerte
            banner.style.color = 'white';
            banner.style.padding = '15px 30px';
            banner.style.borderRadius = '8px';
            banner.style.fontFamily = 'sans-serif';
            banner.style.fontWeight = 'bold';
            banner.style.fontSize = '20px';
            banner.style.zIndex = '999999';
            banner.style.boxShadow = '0 4px 6px rgba(0,0,0,0.3)';
            banner.innerText = '⚠️ Défilement trop rapide : Action requise !';
            
            document.body.appendChild(banner);
            
            setTimeout(() => { 
                let el = document.getElementById('neuro-banner');
                if(el) el.remove(); 
            }, 1500);
            """
            try:
                self.driver.execute_script(js_friction)
            except Exception as e:
                print(f"[Erreur Browser] Impossible d'appliquer la friction : {e}")

    def close(self):
        """
        Ferme proprement le navigateur à la fin de l'expérience.
        """
        print("[Browser] Fermeture du navigateur...")
        if hasattr(self, 'driver'):
            self.driver.quit()
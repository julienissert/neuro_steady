import bitalino
import time

macAddress = '/dev/tty.BITalino-46-BB'

print(f"1. Tentative d'ouverture de {macAddress}...")
try:
    device = bitalino.BITalino(macAddress)
    print("   -> SUCCÈS : Connexion établie !")
    
    print("2. Lecture de la version...")
    print(f"   -> Version: {device.version()}")
    
    print("3. Test Démarrage...")
    device.start(1000, [0, 1, 2, 3])
    print("   -> Acquisition ON")
    time.sleep(1)
    
    print("4. Arrêt propre...")
    device.stop()
    device.close()
    print("   -> Tout est OK. Tu peux relancer ton script graphique.")
    
except Exception as e:
    print(f"\nERREUR FATALE : {e}")
    print("Vérifie que le BITalino est allumé et que l'adresse est EXACTE (au caractère près).")
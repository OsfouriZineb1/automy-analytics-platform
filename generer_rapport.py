import os
import json
import time
from sqlalchemy import create_engine, text
from openai import OpenAI

# L'import de tes propres modules
from pdf_generator import creer_pdf_client
from email_sender import envoyer_email_marque_blanche

# ==========================================
# 1. CONFIGURATION
# ==========================================
GROQ_API_KEY = ""

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=GROQ_API_KEY
)
engine = create_engine("mysql+pymysql://root:root@localhost:3306/pfe_reporting")

DOSSIER_IMAGES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")

# ==========================================
# 2. FONCTIONS OUTILS & IA
# ==========================================
def hex_to_rgb(hex_code):
    if not hex_code or type(hex_code) != str:
        return (0, 32, 96) 
    hex_code = hex_code.lstrip('#') 
    if len(hex_code) != 6: return (0, 32, 96)
    try: return tuple(int(hex_code[i:i+2], 16) for i in (0, 2, 4))
    except ValueError: return (0, 32, 96) 

def generer_rapport_global_ia(data_client):
    print(f"🧠 Llama 3.1 analyse : '{data_client['nom_client']}'...")
    
    prompt = f"""
    Tu es une Agence de Marketing Digital. Rédige un rapport de performance Meta Ads pour ton client.
    Le ton doit être professionnel, factuel, rassurant, et s'adresser directement au client (ex: "vos campagnes", "votre audience").

    Client (Destinataire) : {data_client['nom_client']}
    Données : Portée: {data_client['portee']:,} | Impressions: {data_client['impressions']:,} | Fréquence: {data_client['frequence']:.2f} | Conversations: {data_client['resultats']} | Taux: {data_client['taux_initiation_portee']:.2f}%
    
    CONTRAINTES STRICTES POUR LE TABLEAU :
    Pour les champs 'lecture' et 'interpretation' du tableau, tu DOIS être extrêmement concis. Pas de phrases longues. Utilise un style télégraphique (MAXIMUM 12 mots par champ). Va droit au but.

    Réponds STRICTEMENT au format JSON :
    {{
        "partie_1_contexte": "Rédige 2 phrases maximum expliquant que ce rapport consolide les performances des campagnes de gestion des réseaux sociaux et des publicités Meta.",
        "tableau_analyses": {{
            "portee": {{"lecture": "[Fait court, max 12 mots]", "interpretation": "[Bénéfice client court, max 12 mots]"}},
            "impressions": {{"lecture": "[Fait court, max 12 mots]", "interpretation": "[Bénéfice client court, max 12 mots]"}},
            "frequence": {{"lecture": "[Fait court, max 12 mots]", "interpretation": "[Bénéfice client court, max 12 mots]"}},
            "conversations": {{"lecture": "[Fait court, max 12 mots]", "interpretation": "[Bénéfice client court, max 12 mots]"}},
            "taux_portee": {{"lecture": "[Fait court, max 12 mots]", "interpretation": "[Bénéfice client court, max 12 mots]"}},
            "taux_impressions": {{"lecture": "[Fait court, max 12 mots]", "interpretation": "[Bénéfice client court, max 12 mots]"}}
        }},
        "partie_4_conclusion": "Rédige une conclusion finale de 3 phrases. Résume le succès de la période et confirme que l'agence reste mobilisée pour optimiser les prochains résultats."
    }}
    """
    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": "Tu es une agence marketing qui rédige un rapport concis pour son client au format JSON strict en français."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3  # Température baissée à 0.3 pour forcer des réponses plus factuelles et directes
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        print(f"❌ Erreur IA : {e}")
        return None

# ==========================================
# 3. EXTRACTION EXACTE BDD & PIPELINE
# ==========================================
def executer_pipeline_par_client():
    print("🚀 Extraction MySQL avec l'Agence...")
    
    if not os.path.exists(DOSSIER_IMAGES):
        os.makedirs(DOSSIER_IMAGES)
    
    with engine.connect() as conn:
        # Requête SQL finale avec Jointure Agence
        query = text("""
            SELECT 
                c.nom_client, 
                GROUP_CONCAT(DISTINCT cam.nom_campagne SEPARATOR ' | ') as campagnes_list,
                SUM(p.portee), SUM(p.impressions), SUM(p.resultats), SUM(p.depenses), SUM(p.clics),
                c.logo_client, c.couleur_hex, c.email_destinataire,
                a.nom_agence, a.email_expediteur, a.mot_de_passe_email
            FROM fact_performance p
            JOIN dim_campagne cam ON p.id_campagne = cam.id_campagne
            JOIN dim_client c ON cam.id_client = c.id_client
            JOIN dim_agence a ON c.id_agence = a.id_agence
            GROUP BY c.id_client, c.nom_client, c.logo_client, c.couleur_hex, c.email_destinataire, a.nom_agence, a.email_expediteur, a.mot_de_passe_email;
        """)
        
        resultats = conn.execute(query).fetchall()
        
        for row in resultats:
            nom_client_final = row[0]
            campagnes = row[1]
            portee = int(row[2]) if row[2] else 0
            impressions = int(row[3]) if row[3] else 0
            resultats_msg = int(row[4]) if row[4] else 0
            depenses = float(row[5]) if row[5] else 0.0
            clics = int(row[6]) if row[6] else 0
            
            # Gestion Logo
            url_brute = row[7] if row[7] else "default.png"
            nom_fichier_logo = os.path.basename(url_brute.replace('\\', '/')) 
            logo_path_complet = os.path.join(DOSSIER_IMAGES, nom_fichier_logo)
            
            # Gestion Couleur
            couleur_hex = row[8]
            r, g, b = hex_to_rgb(couleur_hex)
            
            # --- DONNÉES EMAILS ---
            email_client_final = row[9] # À qui on envoie
            
            nom_agence = row[10] # Le nom de l'agence (pour la signature)
            email_agence = row[11] # Qui envoie
            mdp_agence = row[12] # Le mot de passe de l'agence
            
            # Calculs marketing
            cpc = depenses / clics if clics > 0 else 0
            ctr = (clics / impressions) * 100 if impressions > 0 else 0
            frequence = impressions / portee if portee > 0 else 0
            
            data_client = {
                "nom_client": nom_client_final, "campagnes": campagnes, "portee": portee,
                "impressions": impressions, "resultats": resultats_msg, "depenses": depenses,
                "clics": clics, "cpc": cpc, "ctr": ctr, "frequence": frequence,
                "taux_initiation_portee": (resultats_msg / portee) * 100 if portee > 0 else 0,
                "taux_initiation_impressions": (resultats_msg / impressions) * 100 if impressions > 0 else 0,
                "logo_path": logo_path_complet,
                "couleur_r": r, "couleur_g": g, "couleur_b": b 
            }
            
            rapport_ia = generer_rapport_global_ia(data_client)
            if rapport_ia:
                print("\n" + "="*70)
                print(f"📈 GÉNÉRATION DU PDF POUR LE CLIENT : {nom_client_final}")
                print("="*70)
                
                # 1. Génération du PDF
                nom_fichier_pdf = f"Rapport_{nom_client_final.replace(' ', '_')}.pdf"
                creer_pdf_client(data_client, rapport_ia)
                
                # 2. Envoi de l'email
                if email_agence and email_client_final and mdp_agence:
                    envoyer_email_marque_blanche(email_agence, mdp_agence, email_client_final, nom_client_final, nom_fichier_pdf, nom_agence)
                else:
                    print(f"⚠️ Envoi d'email ignoré pour {nom_client_final} : Emails ou mot de passe absents dans la BDD.")

                time.sleep(5)

if __name__ == "__main__":
    executer_pipeline_par_client()
import pandas as pd
from sqlalchemy import create_engine, text
import requests
import datetime

# ==========================================
# 1. CONFIGURATION
# ==========================================
META_ACCESS_TOKEN = "EABLOvj8JxF4BRVORE9j6tCH4rZCpswXwN694Rg7uQvLg9YRlM9YN27R4Eol0gMPwBoLxUbENsr7xRjDM3tHgo1ZBZBYDYqCWnOZAwft2S99ThobBtEwqChPZAwuOVhIW7lj17u8fDfUtCQ3MS2LfEHmCrx7HZBeDlkBweRVZAXk93ajnyc6TBWe6JLfZBPP3w5ddVUYHtuOn"
engine = create_engine("mysql+pymysql://root:root@localhost:3306/pfe_reporting")

# ==========================================
# 2. MOTEUR DE MAPPING ET D'EXTRACTION (ETL)
# ==========================================
def executer_etl():
    print("🚀 Demarrage du Pipeline ETL (Version Finale Anti-Doublons)...")
    date_jour = datetime.datetime.now().strftime('%Y-%m-%d')
    
    with engine.connect() as conn:
        query_config = text("SELECT meta_ad_account_id, nom_agence FROM dim_agence LIMIT 1")
        config = conn.execute(query_config).fetchone()
        
        if not config:
            print("[Erreur] Aucune agence configuree.")
            return
            
        ad_account_id = config[0] 

        # --- PHASE 2 : APPEL API META (Correction des Zéros) ---
        url_meta = f"https://graph.facebook.com/v19.0/{ad_account_id}/campaigns"
        
        # ⚠️ CORRECTION : On attache .date_preset(maximum) directement aux insights
        parametres = {
            "fields": "id,name,insights.date_preset(maximum){reach,impressions,actions,spend,clicks,cpc,cpm,ctr},ads{adset{promoted_object},creative{object_story_spec,effective_object_story_id}}",
            "access_token": META_ACCESS_TOKEN
        }
        
        reponse = requests.get(url_meta, params=parametres)
        if reponse.status_code != 200:
            print("[Erreur] Echec API Meta :", reponse.json())
            return

        donnees_brutes_meta = reponse.json().get('data', [])
        clients_df = pd.read_sql("SELECT id_client, meta_page_id, instagram_account_id, nom_client FROM dim_client", conn)
        
        # --- PHASE 4 : ANALYSE ET INSERTION ---
        for data in donnees_brutes_meta:
            campaign_name = data.get('name')
            campaign_id = data.get('id')
            
            # 1. Extraction des performances (Sécurisée)
            insights_list = data.get('insights', {}).get('data', [])
            if len(insights_list) > 0:
                metrics = insights_list[0]
                reach = int(metrics.get('reach', 0))
                impressions = int(metrics.get('impressions', 0))
                spend = float(metrics.get('spend', 0.0))
                clicks = int(metrics.get('clicks', 0))
                cpc = float(metrics.get('cpc', 0.0))
                cpm = float(metrics.get('cpm', 0.0))
                ctr = float(metrics.get('ctr', 0.0))
                
                results = 0 
                if 'actions' in metrics:
                    for action in metrics['actions']:
                        if action.get('action_type') == 'onsite_conversion.messaging_conversation_started_7d':
                            results = int(action.get('value', 0))
            else:
                reach, impressions, results = 0, 0, 0
                spend, clicks, cpc, cpm, ctr = 0.0, 0, 0.0, 0.0, 0.0

            # 2. EXTRACTION DYNAMIQUE DES IDENTIFIANTS
            page_id = None
            instagram_id = None
            
            try:
                if 'ads' in data and 'data' in data['ads'] and len(data['ads']['data']) > 0:
                    ad_data = data['ads']['data'][0]
                    if 'creative' in ad_data and 'object_story_spec' in ad_data['creative']:
                        instagram_id = ad_data['creative']['object_story_spec'].get('instagram_actor_id')
                        page_id = ad_data['creative']['object_story_spec'].get('page_id')
                                
                    if not instagram_id and not page_id and 'adset' in ad_data and 'promoted_object' in ad_data['adset']:
                        page_id = ad_data['adset']['promoted_object'].get('page_id')
                        instagram_id = ad_data['adset']['promoted_object'].get('instagram_profile_id')

                    if not instagram_id and 'creative' in ad_data:
                        eff_story_id = ad_data['creative'].get('effective_object_story_id', '')
                        if '_' in eff_story_id:
                            instagram_id = eff_story_id.split('_')[0]
            except Exception:
                pass

            # --- LE MAPPING CROISÉ ---
            id_client_trouve = None
            nom_client_trouve = ""
            
            ids_trouves_meta = [str(page_id), str(instagram_id)]
            ids_trouves_meta = [id_val for id_val in ids_trouves_meta if id_val != 'None' and id_val != '']

            for id_meta in ids_trouves_meta:
                if id_client_trouve: break 
                match_fb = clients_df[clients_df['meta_page_id'] == id_meta]
                if not match_fb.empty:
                    id_client_trouve = match_fb.iloc[0]['id_client']
                    nom_client_trouve = match_fb.iloc[0]['nom_client']
                    break
                match_ig = clients_df[clients_df['instagram_account_id'] == id_meta]
                if not match_ig.empty:
                    id_client_trouve = match_ig.iloc[0]['id_client']
                    nom_client_trouve = match_ig.iloc[0]['nom_client']
                    break
                    
            if not id_client_trouve:
                continue
                
            # --- INSERTION (AVEC SÉCURITÉ ANTI-DOUBLONS) ---
            query_campagne = text("INSERT IGNORE INTO dim_campagne (id_client, meta_campaign_id, nom_campagne) VALUES (:client, :meta_id, :nom)")
            conn.execute(query_campagne, {"client": id_client_trouve, "meta_id": campaign_id, "nom": campaign_name})
            
            res_id_campagne = conn.execute(text("SELECT id_campagne FROM dim_campagne WHERE meta_campaign_id = :meta_id"), {"meta_id": campaign_id}).fetchone()
            id_interne_campagne = res_id_campagne[0]
            
            # ⚠️ CORRECTION : On efface les données d'aujourd'hui pour cette campagne avant d'écrire les nouvelles (Idempotence)
            conn.execute(text("DELETE FROM fact_performance WHERE id_campagne = :camp AND date_mesure = :date_m"), {"camp": id_interne_campagne, "date_m": date_jour})
            
            query_perf = text("""
                INSERT INTO fact_performance 
                (id_campagne, date_mesure, portee, impressions, resultats, depenses, clics, cpc, cpm, ctr) 
                VALUES (:camp, :date_m, :reach, :imp, :res, :spend, :clicks, :cpc, :cpm, :ctr)
            """)
            conn.execute(query_perf, {
                "camp": id_interne_campagne, "date_m": date_jour, 
                "reach": reach, "imp": impressions, "res": results,
                "spend": spend, "clicks": clicks, "cpc": cpc, "cpm": cpm, "ctr": ctr
            })
            conn.commit()
            print(f"   [Sauvegarde] Stats globales & budget mis à jour pour '{nom_client_trouve}'.")

    print("\n🏁 Pipeline ETL termine avec succès. La base est propre.")

if __name__ == "__main__":
    executer_etl()
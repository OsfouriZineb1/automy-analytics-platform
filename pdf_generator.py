import os
from fpdf import FPDF

class RapportPDF(FPDF):
    def __init__(self, nom_client, r, g, b, logo_path, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.client_nom = nom_client
        self.r = r
        self.g = g
        self.b = b
        self.logo_path = logo_path

    def header(self):
        # 1. Bandeau avec les couleurs exactes du client
        self.set_fill_color(self.r, self.g, self.b) 
        self.rect(0, 0, 210, 25, 'F')
        
        # 2. Insertion du logo s'il existe
        if os.path.exists(self.logo_path):
            self.image(self.logo_path, x=10, y=3, h=19)
        
        # 3. Le texte d'en-tête (décalé pour le logo)
        self.set_xy(50, 8) 
        self.set_font("helvetica", "B", 14)
        self.set_text_color(255, 255, 255)
        
        titre_header = f"RAPPORT DE PERFORMANCE - {self.client_nom.upper()}"
        safe_titre = titre_header.encode('latin-1', 'replace').decode('latin-1')
        self.cell(0, 8, safe_titre, 0, 0, "L")
        self.ln(25)

    def footer(self):
        self.set_y(-15)
        self.set_font("helvetica", "I", 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f"Généré par Automy SaaS - Page {self.page_no()}/{{nb}}".encode('latin-1', 'replace').decode('latin-1'), 0, 0, "C")

def creer_pdf_client(data_client, rapport_ia):
    pdf = RapportPDF(
        nom_client=data_client['nom_client'],
        r=data_client['couleur_r'],
        g=data_client['couleur_g'],
        b=data_client['couleur_b'],
        logo_path=data_client['logo_path']
    )
    pdf.alias_nb_pages()
    pdf.add_page()

    # TITRE DU DOCUMENT
    pdf.set_font("helvetica", "B", 18)
    pdf.set_text_color(data_client['couleur_r'], data_client['couleur_g'], data_client['couleur_b'])
    pdf.cell(0, 10, "Rapport Stratégique".encode('latin-1', 'replace').decode('latin-1'), ln=True)
    
    pdf.set_font("helvetica", "I", 10)
    pdf.set_text_color(100, 100, 100)
    campagnes_text = f"Campagnes incluses : {data_client['campagnes']}"
    pdf.cell(0, 6, campagnes_text.encode('latin-1', 'replace').decode('latin-1'), ln=True)
    pdf.ln(8)

    # 1) CONTEXTE & OBJECTIF
    pdf.set_font("helvetica", "B", 13)
    pdf.set_text_color(data_client['couleur_r'], data_client['couleur_g'], data_client['couleur_b'])
    pdf.cell(0, 8, "1) Contexte et objectif", ln=True)
    pdf.set_font("helvetica", "", 10)
    pdf.set_text_color(50, 50, 50)
    contexte = str(rapport_ia.get('partie_1_contexte', ''))
    pdf.multi_cell(0, 6, contexte.encode('latin-1', 'replace').decode('latin-1'))
    pdf.ln(6)

    # 2) RÉSULTATS CLÉS
    pdf.set_font("helvetica", "B", 13)
    pdf.set_text_color(data_client['couleur_r'], data_client['couleur_g'], data_client['couleur_b'])
    pdf.cell(0, 8, "2) Resultats cles cumules", ln=True)
    pdf.set_font("helvetica", "", 10)
    pdf.set_text_color(50, 50, 50)
    pdf.cell(5, 6, "-", 0, 0)
    pdf.cell(0, 6, f"Portee Globale (Reach) : {data_client['portee']:,} personnes", ln=True)
    pdf.cell(5, 6, "-", 0, 0)
    pdf.cell(0, 6, f"Impressions Totales : {data_client['impressions']:,} affichages", ln=True)
    pdf.cell(5, 6, "-", 0, 0)
    pdf.cell(0, 6, f"Conversations demarrees : {data_client['resultats']} leads qualifies", ln=True)
    pdf.ln(8)

    # 3) TABLEAU D'ANALYSE DES PERFORMANCES
    pdf.set_font("helvetica", "B", 13)
    pdf.set_text_color(data_client['couleur_r'], data_client['couleur_g'], data_client['couleur_b'])
    pdf.cell(0, 8, "3) Tableau d'analyse des performances", ln=True)
    pdf.ln(2)

    col_widths = [32, 20, 68, 70]
    headers = ["Indicateur", "Resultat", "Analyse / lecture", "Interpretation"]
    line_height = 6 # Hauteur de base d'une ligne de texte
    
    # En-têtes du tableau 
    pdf.set_font("helvetica", "B", 9)
    pdf.set_fill_color(240, 240, 240)
    pdf.set_text_color(0, 0, 0)
    
    x = 10
    y = pdf.get_y()
    for i, h in enumerate(headers):
        pdf.set_xy(x, y)
        pdf.cell(col_widths[i], 10, h, border=1, align="C", fill=True)
        x += col_widths[i]
    pdf.ln(10)

    # Récupération des données JSON de l'IA
    t_ia = rapport_ia.get('tableau_analyses', {})
    rows = [
        ["Portee", f"{data_client['portee']:,}", t_ia.get('portee', {}).get('lecture', ''), t_ia.get('portee', {}).get('interpretation', '')],
        ["Impressions", f"{data_client['impressions']:,}", t_ia.get('impressions', {}).get('lecture', ''), t_ia.get('impressions', {}).get('interpretation', '')],
        ["Frequence", f"{data_client['frequence']:.2f}", t_ia.get('frequence', {}).get('lecture', ''), t_ia.get('frequence', {}).get('interpretation', '')],
        ["Conversations", f"{data_client['resultats']}", t_ia.get('conversations', {}).get('lecture', ''), t_ia.get('conversations', {}).get('interpretation', '')],
        ["Taux (Portee)", f"{data_client['taux_initiation_portee']:.2f}%", t_ia.get('taux_portee', {}).get('lecture', ''), t_ia.get('taux_portee', {}).get('interpretation', '')],
        ["Taux (Imp.)", f"{data_client['taux_initiation_impressions']:.2f}%", t_ia.get('taux_impressions', {}).get('lecture', ''), t_ia.get('taux_impressions', {}).get('interpretation', '')]
    ]

    pdf.set_font("helvetica", "", 9)
    pdf.set_text_color(0, 0, 0)
    
    # LA MAGIE DU TABLEAU DYNAMIQUE
    for row in rows:
        # 1. Calculer la hauteur maximale dont aura besoin la ligne courante
        max_hauteur_ligne = 0
        for i, text in enumerate(row):
            safe_text = str(text).encode('latin-1', 'replace').decode('latin-1')
            # Calcul : on vérifie combien de lignes ce texte prendra en fonction de la largeur de sa case
            # pdf.get_string_width(safe_text) permet de savoir si on dépasse
            largeur_case = col_widths[i] - 2 # -2 pour la marge
            nb_lignes_estime = max(1, int(pdf.get_string_width(safe_text) / largeur_case) + 1)
            
            hauteur_estimee = nb_lignes_estime * line_height
            if hauteur_estimee > max_hauteur_ligne:
                max_hauteur_ligne = hauteur_estimee
        
        # Ajouter une marge (padding) pour aérer le tableau
        max_hauteur_ligne += 4 
        
        # 2. Vérifier si on a besoin de passer à la page suivante
        if pdf.get_y() + max_hauteur_ligne > 275:
            pdf.add_page()
            
        x = 10
        y_before = pdf.get_y()
        
        # 3. Dessiner chaque cellule avec la hauteur maximale imposée
        for i, text in enumerate(row):
            safe_text = str(text).encode('latin-1', 'replace').decode('latin-1')
            
            pdf.set_xy(x, y_before)
            
            # On dessine le texte au milieu de la cellule
            pdf.set_xy(x + 1, y_before + 2) # Petite marge interne X et Y
            pdf.multi_cell(col_widths[i] - 2, line_height, safe_text, align='L')
            
            # On dessine la bordure vide tout autour de la cellule pour qu'elle ait la bonne hauteur
            pdf.set_xy(x, y_before)
            pdf.rect(x, y_before, col_widths[i], max_hauteur_ligne)
            
            x += col_widths[i]
            
        # 4. Mettre à jour la position Y pour la prochaine ligne
        pdf.set_y(y_before + max_hauteur_ligne)

    pdf.ln(10)

    # 4) CONCLUSION
    pdf.set_font("helvetica", "B", 13)
    pdf.set_text_color(data_client['couleur_r'], data_client['couleur_g'], data_client['couleur_b'])
    pdf.cell(0, 8, "4) Conclusion - Strategie & Recommandations", ln=True)
    pdf.set_font("helvetica", "", 10)
    pdf.set_text_color(50, 50, 50)
    
    conclusion = str(rapport_ia.get('partie_4_conclusion', '')).encode('latin-1', 'replace').decode('latin-1')
    pdf.multi_cell(0, 6, conclusion)

    # SAUVEGARDE
    nom_fichier = f"Rapport_{data_client['nom_client'].replace(' ', '_')}.pdf"
    pdf.output(nom_fichier)
    print(f"🎉 SUCCESS : Le PDF '{nom_fichier}' a été créé (avec un tableau dynamique propre) !")
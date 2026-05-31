import smtplib
from email.message import EmailMessage
import os

def envoyer_email_marque_blanche(email_agence, mdp_agence, email_client_final, nom_client_final, chemin_pdf, nom_agence):
    print(f"📧 L'agence '{nom_agence}' ({email_agence}) prépare l'envoi pour {nom_client_final} ({email_client_final})...")
    
    # Configuration SMTP (Gmail par défaut)
    serveur_smtp = "smtp.gmail.com"
    port_smtp = 587
    
    msg = EmailMessage()
    msg['From'] = email_agence
    msg['To'] = email_client_final
    msg['Subject'] = f"📊 Votre Rapport de Performance Stratégique - {nom_client_final}"
    
    # Le contenu HTML de l'email
    corps_html = f"""
    <html>
        <body style="font-family: Arial, sans-serif; color: #333;">
            <h2>Bonjour l'équipe {nom_client_final},</h2>
            <p>Veuillez trouver ci-joint votre rapport de performance consolidé pour la période écoulée.</p>
            <p>Notre analyse met en évidence d'excellentes opportunités pour optimiser vos prochaines campagnes.</p>
            <br>
            <p>N'hésitez pas à nous contacter pour en discuter de vive voix.</p>
            <p>Bien cordialement,</p>
            <p><strong>L'équipe {nom_agence}</strong></p>
        </body>
    </html>
    """
    msg.set_content("Veuillez trouver ci-joint votre rapport de performance consolidé pour la période écoulée.")
    msg.add_alternative(corps_html, subtype='html')
    
    # Ajout de la pièce jointe
    try:
        with open(chemin_pdf, 'rb') as f:
            pdf_data = f.read()
            nom_fichier = os.path.basename(chemin_pdf)
            
        msg.add_attachment(
            pdf_data, 
            maintype='application', 
            subtype='pdf', 
            filename=nom_fichier
        )
    except Exception as e:
        print(f"❌ Erreur lors de la lecture du PDF pour la pièce jointe : {e}")
        return False

    # Envoi de l'email
    try:
        serveur = smtplib.SMTP(serveur_smtp, port_smtp)
        serveur.starttls()
        serveur.login(email_agence, mdp_agence)
        serveur.send_message(msg)
        serveur.quit()
        print(f"✅ Succès : L'email a été envoyé avec succès à {email_client_final} !")
        return True
    except Exception as e:
        print(f"❌ Échec de l'envoi de l'email. Erreur : {e}")
        return False
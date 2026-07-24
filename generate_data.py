"""
Génération de données fictives pour edusmart_learning (MySQL)
avec anomalies volontaires.

Usage :
    source venv/bin/activate
    python generate_data.py
"""

import os #pour récupérer les variables d'environnement qui contiennent les infos de connexion à la base
import uuid
import random
from datetime import datetime, timedelta

import mysql.connector
from faker import Faker
from dotenv import load_dotenv #pour charger les variables d'environnement depuis un fichier .env

load_dotenv()
fake = Faker("fr_FR")
random.seed(42)  #pour reproductibilité des données générées

# ---------------------------------------------------------
# Connexion
# ---------------------------------------------------------
conn = mysql.connector.connect(
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", 3306)),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    database=os.getenv("DB_NAME"),
)
cursor = conn.cursor()

# ---------------------------------------------------------
# Paramètres de volumétrie (ajuste selon tes besoins)
# ---------------------------------------------------------
N_MODULES = 400
N_COURS_PAR_MODULE = (3, 12)          # min, max
N_QUIZ_PAR_COURS_PROBA = 0.6          # 60% des cours ont un quiz
N_ETUDIANTS = 10000
N_NOTES = 300000
N_CONNEXIONS = 50000

CATEGORIES_VARIANTES = {
    "Développement": ["Développement", "developpement", "DEV"],
    "Data": ["Data", "DATA", "data science"],
    "IA": ["IA", "Intelligence Artificielle", "ia"],
    "Cybersécurité": ["Cybersécurité", "cybersecurite", "CYBER"],
    "Design": ["Design", "design", "DESIGN"],
}
CATEGORIE_ABBR = {
    "Développement": "DEV",
    "Data": "DATA",
    "IA": "IA",
    "Cybersécurité": "CYBER",
    "Design": "DESIGN",
}
NIVEAUX = ["Débutant", "Intermédiaire", "Avancé"]
TYPES_COURS = ["Vidéo", "PDF", "TP", "Projet"]
APPAREILS_VARIANTES = ["Mobile", "mobile", "Téléphone", "PC", "pc", "Tablette", "tablette"]
NAVIGATEURS = ["Chrome", "Firefox", "Safari", "Edge", "Opera"]


def new_uuid():
    return str(uuid.uuid4())


def batch_insert(query, rows, batch_size=5000):
    """Insertion par lots pour rester performant sur gros volumes."""
    for i in range(0, len(rows), batch_size):
        cursor.executemany(query, rows[i:i + batch_size])
        conn.commit()
        print(f"  -> {min(i + batch_size, len(rows))}/{len(rows)} lignes insérées")


# ---------------------------------------------------------
# 1. MODULES
# ---------------------------------------------------------
def generate_modules():
    print("Génération des modules...")
    modules = []
    compteur_par_categorie = {abbr: 0 for abbr in CATEGORIE_ABBR.values()}

    for i in range(1, N_MODULES + 1):
        id_module = new_uuid()

        cat_base = random.choice(list(CATEGORIES_VARIANTES.keys()))
        abbr = CATEGORIE_ABBR[cat_base]
        compteur_par_categorie[abbr] += 1
        code = f"MOD-{abbr}-{compteur_par_categorie[abbr]:02d}"

        categorie = random.choice(CATEGORIES_VARIANTES[cat_base])  # incohérence volontaire

        actif = random.random() > 0.1  # 10% de modules inactifs

        modules.append((
            id_module,
            code,
            f"{fake.catch_phrase()} - {cat_base}",
            categorie,
            random.choice(NIVEAUX),
            random.randint(5, 80),
            actif,
        ))

    query = """
        INSERT INTO modules
        (id_module, code_module, nom_module, categorie, niveau, duree_heures, actif)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    batch_insert(query, modules)
    return modules


# ---------------------------------------------------------
# 2. COURS
# ---------------------------------------------------------
def generate_cours(modules):
    print("Génération des cours...")
    cours = []
    titres_existants = []  # pour créer volontairement des doublons
    compteur_global = 0

    for id_module, *_ in modules:
        nb_cours = random.randint(*N_COURS_PAR_MODULE)
        for ordre in range(1, nb_cours + 1):
            id_cours = new_uuid()
            compteur_global += 1
            code_cours = f"COURSE-{compteur_global:02d}"

            # 5% de chance de dupliquer un titre déjà utilisé
            if titres_existants and random.random() < 0.05:
                titre = random.choice(titres_existants)
            else:
                titre = fake.sentence(nb_words=4).rstrip(".")
                titres_existants.append(titre)

            cours.append((
                id_cours,
                id_module,
                code_cours,
                titre,
                ordre,
                random.randint(5, 120),
                random.choice(TYPES_COURS),
                random.choice(["PUBLIE", "PUBLIE", "PUBLIE", "BROUILLON"]),
            ))

    query = """
        INSERT INTO cours
        (id_cours, id_module, code_cours, titre, ordre, duree_minutes, type_cours, statut)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    batch_insert(query, cours)
    return cours


# ---------------------------------------------------------
# 3. QUIZ
# ---------------------------------------------------------
def generate_quiz(cours_list):
    print("Génération des quiz...")
    quiz = []
    compteur_global = 0

    for id_cours, *_ in cours_list:
        if random.random() < N_QUIZ_PAR_COURS_PROBA:
            id_quiz = new_uuid()
            compteur_global += 1
            code_quiz = f"QUIZ-{compteur_global:02d}"  # un seul quiz par cours dans ce générateur

            # 5% de durées incohérentes (trop courtes ou énormes)
            if random.random() < 0.05:
                duree = random.choice([1, 500])
            else:
                duree = random.randint(5, 45)

            quiz.append((
                id_quiz,
                id_cours,
                code_quiz,
                fake.sentence(nb_words=3).rstrip("."),
                random.randint(5, 30),
                round(random.choice([10, 20, 100]), 2),
                duree,
            ))

    query = """
        INSERT INTO quiz
        (id_quiz, id_cours, code_quiz, titre, nb_questions, score_max, duree_minutes)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    batch_insert(query, quiz)
    return quiz


# ---------------------------------------------------------
# Génération des student_code
# ---------------------------------------------------------
def generate_student_codes(n):
    return [f"LMS-{i:06d}" for i in range(1, n + 1)]


# ---------------------------------------------------------
# 4. NOTES
# ---------------------------------------------------------
def generate_notes(quiz_list, student_codes):
    print("Génération des notes...")
    notes = []

    for _ in range(N_NOTES):
        quiz_row = random.choice(quiz_list)
        id_quiz = quiz_row[0]
        score_max = float(quiz_row[5])

        score = round(random.uniform(0, score_max * 1.05), 2)  # parfois légèrement > score_max (incohérence)

        date_passage = fake.date_time_between(start_date="-2y", end_date="now")

        notes.append((
            new_uuid(),
            id_quiz,
            random.choice(student_codes),
            date_passage,
            score,
            random.randint(1, 3),
            score >= (score_max * 0.5),
        ))

    query = """
        INSERT INTO notes
        (id_note, id_quiz, student_code, date_passage, score, tentative, valide)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    batch_insert(query, notes)


# ---------------------------------------------------------
# 5. PROGRESSION
# ---------------------------------------------------------
def generate_progression(modules, student_codes):
    print("Génération des progressions...")
    progression = []
    module_ids = [m[0] for m in modules]

    for student_code in student_codes:
        # chaque étudiant suit entre 1 et 5 modules
        nb_modules = random.randint(1, 5)
        modules_suivis = random.sample(module_ids, min(nb_modules, len(module_ids)))

        for id_module in modules_suivis:
            r = random.random()
            if r < 0.03:
                pourcentage = round(random.uniform(101, 150), 2)  # >100% (anomalie)
            elif r < 0.05:
                pourcentage = round(random.uniform(-20, -1), 2)   # négatif (anomalie)
            else:
                pourcentage = round(random.uniform(0, 100), 2)

            # 2% de chance de référencer un module inexistant
            module_ref = id_module if random.random() > 0.02 else new_uuid()

            progression.append((
                new_uuid(),
                student_code,
                module_ref,
                pourcentage,
                None,
                fake.date_time_between(start_date="-1y", end_date="now"),
            ))

    query = """
        INSERT INTO progression
        (id_progression, student_code, id_module, pourcentage, dernier_cours, date_maj)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    batch_insert(query, progression)


# ---------------------------------------------------------
# 6. TEMPS_CONNEXION
# ---------------------------------------------------------
def generate_temps_connexion(student_codes):
    print("Génération des connexions...")
    connexions = []

    for _ in range(N_CONNEXIONS):
        date_connexion = fake.date_time_between(start_date="-1y", end_date="now")

        r = random.random()
        if r < 0.1:
            # connexion incomplète : pas de déconnexion
            date_deconnexion = None
            duree = None
        else:
            duree_reelle = random.randint(1, 180)
            date_deconnexion = date_connexion + timedelta(minutes=duree_reelle)
            # 3% de durées négatives (anomalie volontaire)
            duree = -duree_reelle if random.random() < 0.03 else duree_reelle

        # IP parfois invalide
        if random.random() < 0.05:
            adresse_ip = fake.word() + "." + str(random.randint(1, 999))  # IP invalide volontaire
        else:
            adresse_ip = fake.ipv4() if random.random() > 0.3 else fake.ipv6()

        connexions.append((
            new_uuid(),
            random.choice(student_codes),
            date_connexion,
            date_deconnexion,
            duree,
            random.choice(APPAREILS_VARIANTES),
            random.choice(NAVIGATEURS) if random.random() > 0.05 else None,
            adresse_ip,
        ))

    query = """
        INSERT INTO temps_connexion
        (id_connexion, student_code, date_connexion, date_deconnexion,
         duree_minutes, appareil, navigateur, adresse_ip)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    batch_insert(query, connexions)


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------
if __name__ == "__main__":
    print("=== Génération edusmart_learning ===\n")

    modules = generate_modules()
    cours_list = generate_cours(modules)
    quiz_list = generate_quiz(cours_list)
    student_codes = generate_student_codes(N_ETUDIANTS)

    generate_notes(quiz_list, student_codes)
    generate_progression(modules, student_codes)
    generate_temps_connexion(student_codes)

    cursor.close()
    conn.close()
    print("\n=== Terminé ! ===")
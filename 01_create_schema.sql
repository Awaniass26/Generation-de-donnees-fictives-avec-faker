-- =========================================================
-- Base de données : edusmart_learning
-- Script de création du schéma (MySQL 8.0+)
-- =========================================================

CREATE DATABASE IF NOT EXISTS edusmart_learning
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE edusmart_learning;

-- ---------------------------------------------------------
-- 1. Table : modules
-- ---------------------------------------------------------
DROP TABLE IF EXISTS modules;
CREATE TABLE modules (
    id_module      CHAR(36)      PRIMARY KEY,
    code_module    VARCHAR(20)   NOT NULL UNIQUE,  -- ex: MOD-IA-01 (numéro recommence par catégorie)
    nom_module     VARCHAR(150)  NOT NULL,
    categorie      VARCHAR(100)  NOT NULL,   -- volontairement incohérent : Data / DATA / data science
    niveau         VARCHAR(30)   NOT NULL,   -- Débutant, Intermédiaire, Avancé
    duree_heures   INT,
    actif          BOOLEAN       DEFAULT TRUE,
    CONSTRAINT chk_duree_heures CHECK (duree_heures > 0)
);

-- ---------------------------------------------------------
-- 2. Table : cours
-- ---------------------------------------------------------
DROP TABLE IF EXISTS cours;
CREATE TABLE cours (
    id_cours       CHAR(36)      PRIMARY KEY,
    id_module      CHAR(36),
    code_cours     VARCHAR(30)   NOT NULL,   -- ex: COURSE-01 (recommence à chaque module)
    titre          VARCHAR(200)  NOT NULL,
    ordre          INT,
    duree_minutes  INT,
    type_cours     VARCHAR(30)   NOT NULL,   -- Vidéo, PDF, TP, Projet
    statut         VARCHAR(20)   DEFAULT 'PUBLIE',
    CONSTRAINT chk_ordre CHECK (ordre > 0),
    CONSTRAINT chk_duree_cours CHECK (duree_minutes > 0),
    CONSTRAINT uq_code_cours UNIQUE (code_cours),    
    CONSTRAINT fk_cours_module FOREIGN KEY (id_module)
        REFERENCES modules(id_module)
        ON DELETE SET NULL
);

-- ---------------------------------------------------------
-- 3. Table : quiz
-- ---------------------------------------------------------
DROP TABLE IF EXISTS quiz;
CREATE TABLE quiz (
    id_quiz        CHAR(36)      PRIMARY KEY,
    id_cours       CHAR(36),
    code_quiz      VARCHAR(30)   NOT NULL,   -- ex: QUIZ-01 (recommence à chaque cours)
    titre          VARCHAR(150)  NOT NULL,
    nb_questions   INT,
    score_max      NUMERIC(5,2),
    duree_minutes  INT,          -- volontairement incohérent parfois (trop courte/longue)
    CONSTRAINT chk_nb_questions CHECK (nb_questions > 0),
    CONSTRAINT chk_score_max CHECK (score_max > 0),
    CONSTRAINT chk_duree_quiz CHECK (duree_minutes > 0),
    CONSTRAINT uq_code_quiz UNIQUE (code_quiz),    
    CONSTRAINT fk_quiz_cours FOREIGN KEY (id_cours)
        REFERENCES cours(id_cours)
        ON DELETE SET NULL
);

-- ---------------------------------------------------------
-- 4. Table : notes
-- ---------------------------------------------------------
DROP TABLE IF EXISTS notes;
CREATE TABLE notes (
    id_note        CHAR(36)      PRIMARY KEY,
    id_quiz        CHAR(36),
    student_code   VARCHAR(30)   NOT NULL,   -- ex: LMS-000154
    date_passage   DATETIME      NOT NULL,
    score          NUMERIC(5,2),
    tentative      INT           DEFAULT 1,
    valide         BOOLEAN       DEFAULT FALSE,
    CONSTRAINT chk_score CHECK (score >= 0),
    CONSTRAINT fk_notes_quiz FOREIGN KEY (id_quiz)
        REFERENCES quiz(id_quiz)
        ON DELETE SET NULL
);

-- ---------------------------------------------------------
-- 5. Table : progression
-- ---------------------------------------------------------
DROP TABLE IF EXISTS progression;
CREATE TABLE progression (
    id_progression CHAR(36)      PRIMARY KEY,
    student_code   VARCHAR(30)   NOT NULL,
    id_module      CHAR(36),     -- volontairement parfois un module inexistant (pas de FK stricte -> voir note)
    pourcentage    NUMERIC(5,2), -- volontairement >100 ou <0 dans les données
    dernier_cours  CHAR(36)      NULL,
    date_maj       DATETIME      DEFAULT CURRENT_TIMESTAMP
    -- Pas de contrainte FK stricte sur id_module ici,
    -- car le cahier des charges demande d'injecter des "modules inexistants".
    -- Si tu veux la FK quand même, active la ligne ci-dessous
    -- et génère les anomalies via un id_module valide mais orphelin ensuite.
    -- , CONSTRAINT fk_progression_module FOREIGN KEY (id_module) REFERENCES modules(id_module)
);

-- ---------------------------------------------------------
-- 6. Table : temps_connexion
-- ---------------------------------------------------------
DROP TABLE IF EXISTS temps_connexion;
CREATE TABLE temps_connexion (
    id_connexion      CHAR(36)     PRIMARY KEY,
    student_code      VARCHAR(30)  NOT NULL,
    date_connexion    DATETIME     NOT NULL,
    date_deconnexion  DATETIME     NULL,       -- volontairement NULL parfois (connexion incomplète)
    duree_minutes     INT,                     -- volontairement négatif parfois
    appareil          VARCHAR(50)  NULL,       -- Mobile / mobile / Téléphone (incohérent volontaire)
    navigateur        VARCHAR(50)  NULL,
    adresse_ip        VARCHAR(45)  NULL        -- volontairement invalide parfois
);

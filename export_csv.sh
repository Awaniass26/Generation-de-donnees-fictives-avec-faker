#!/bin/bash
# =========================================================
# Export des tables de edusmart_learning en fichiers CSV
# =========================================================

set -e

# Charger les variables depuis .env si présent
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

DB_USER="${DB_USER:-edusmart}"
DB_NAME="${DB_NAME:-edusmart_learning}"
DATE=$(date +%Y%m%d_%H%M%S)
OUTPUT_DIR="edusmart_csv_export_${DATE}"

mkdir -p "${OUTPUT_DIR}"

echo "=== Export CSV de la base ${DB_NAME} ==="
echo "Dossier de sortie : ${OUTPUT_DIR}"
echo ""
echo "Mot de passe MySQL :"
read -s DB_PASSWORD
echo ""

TABLES=("modules" "cours" "quiz" "notes" "progression" "temps_connexion")

for TABLE in "${TABLES[@]}"; do
    echo "Export de la table ${TABLE}..."
    mysql -u "${DB_USER}" -p"${DB_PASSWORD}" "${DB_NAME}" \
        --batch \
        --execute="SELECT * FROM ${TABLE}" \
        | sed 's/\t/","/g;s/^/"/;s/$/"/;s/\\n/\n/g' \
        > "${OUTPUT_DIR}/${TABLE}.csv"
    LIGNES=$(wc -l < "${OUTPUT_DIR}/${TABLE}.csv")
    echo "  -> ${TABLE}.csv créé (${LIGNES} lignes, en-tête incluse)"
done

echo ""
echo "Compression du dossier..."
zip -r -q "${OUTPUT_DIR}.zip" "${OUTPUT_DIR}"

echo ""
echo "=== Terminé ! ==="
echo "Fichiers créés :"
echo "  - Dossier : ${OUTPUT_DIR}/ (6 fichiers CSV)"
echo "  - Archive : ${OUTPUT_DIR}.zip (à partager)"
du -sh "${OUTPUT_DIR}.zip"
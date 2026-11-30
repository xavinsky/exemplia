-- Rôle en lecture seule utilisé par l'exemple d'analyse de données.
CREATE ROLE lecteur LOGIN PASSWORD 'lecteur';
GRANT CONNECT ON DATABASE entreprise TO lecteur;
GRANT USAGE ON SCHEMA public TO lecteur;
-- Les droits de lecture, table par table et colonne par colonne, sont donnés au chargement des
-- données, après la création des tables (exemplia.socle.base_donnees.donner_droits_lecture).
ALTER ROLE lecteur SET statement_timeout = '5s';
ALTER ROLE lecteur SET default_transaction_read_only = on;

-- Banco e role usados pelo Langfuse no mesmo Postgres compartilhado.
CREATE ROLE langfuse LOGIN PASSWORD 'langfuse';
CREATE DATABASE langfuse OWNER langfuse;

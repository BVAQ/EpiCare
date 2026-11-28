-- Runs once, only when the postgres volume is empty.
-- A separate database keeps pytest runs from touching dev data.
CREATE DATABASE epicare_test;

\connect epicare_test
CREATE EXTENSION IF NOT EXISTS pgcrypto;

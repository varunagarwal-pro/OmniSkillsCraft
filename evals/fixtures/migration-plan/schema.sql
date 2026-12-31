CREATE TABLE users (
  id       serial PRIMARY KEY,
  username text NOT NULL UNIQUE,
  email    text,                      -- not checked, imported from the old shop
  login    text,
  created  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX users_email ON users (lower(email));

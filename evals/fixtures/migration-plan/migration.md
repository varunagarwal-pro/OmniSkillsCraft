# Move from user names to e-mail sign-in

Saturday, 22:00, live database (about 40,000 users). The site stays up.

1. `UPDATE users SET login = email;`
2. `ALTER TABLE users DROP COLUMN username;`
3. Deploy the new version, which signs in with `login`.

E-mail addresses are unique, so nobody can end up in someone else's account. Mira does the deployment. It takes about five minutes.

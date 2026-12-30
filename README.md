# DCLM Belgium workers' rota 2027

The workers' app for Sunday Worship Service (Brussels) and Friday Prayer Meeting (Brussels, Aalst and Leuven).

- `rota.json` holds every service and who is ministering. Edit it to change the rota.
- `index.html` is the app (published with GitHub Pages).
- `reminders.py` and `.github/workflows/reminders.yml` email each worker 7 days and 2 days before their duty.

Worker email addresses are stored in the repository secret `WORKER_EMAILS`, never in the files.

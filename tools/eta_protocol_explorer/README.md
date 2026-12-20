# ETA Protocol Explorer 0.3.8 (development)

Python/Qt desktop tool for read-only observation, capture and monitor-index
analysis. This release adds the 0.4.7 identity-compatible gateway to the
supported firmware list and removes the installation-specific host default.
Select your own gateway address in the UI. No token is stored in this source tree.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python explorer/main.py
```

When updating an existing Explorer, back up and retain the local SQLite database.
Do not start a fast measurement while OTA is running. Captures/exports may
contain personal data and must not be committed. No Qt runtime test has been done.

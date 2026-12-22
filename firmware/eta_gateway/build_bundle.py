"""Build the four-file application bundle expected by the installed ETA OTA manager."""
import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = ("app.py", "eta_monitor.py", "eta_protocol.py", "rest_server.py")


def main():
    bundle = {}
    for name in FILES:
        data = (ROOT / name).read_bytes()
        compile(data, name, "exec")
        if not 0 < len(data) <= 24576:
            raise ValueError(f"{name}: file exceeds OTA limit")
        bundle[name] = {
            "data": base64.b64encode(data).decode("ascii"),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    output = ROOT / "eta_v047_update.json"
    output.write_text(json.dumps(bundle, separators=(",", ":")))
    print(output)


if __name__ == "__main__":
    main()

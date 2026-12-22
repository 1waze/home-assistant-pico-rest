# ETA gateway 0.4.7 (development)

W5100S-EVB-Pico, MicroPython, external RS232 level conversion. The four application
files are based on ETA 0.4.6; this version adds Pico REST v1 identity (stable
hardware ID) and the system Ethernet status block. Existing monitor, capture,
error and OTA routes remain unchanged. No writes to the heating controller.

**Existing installations only:** the bootloader, OTA manager, configuration and
token must already be installed. Their files are not included here; this is not
a fresh-install image. Do not copy application files over the active slot.

After backing up your gateway and confirming that its OTA slots are stable:

```sh
python3 build_bundle.py
# Substitute your gateway address. Do not run during capture or exploration.
python3 -u eta_ota.py eta_v047_update.json --host <gateway-ip> --version 0.4.7
```

The standalone hsz_eta 0.3.5 integration has an explicit version allowlist:
add 0.4.7 to its api.py status validation before testing this firmware, or use
a separate test gateway. Do not remove the production integration first.
See ../../docs/eta/README.md for migration details. No physical gateway
verification yet. Do not expose the HTTP API to the public Internet.

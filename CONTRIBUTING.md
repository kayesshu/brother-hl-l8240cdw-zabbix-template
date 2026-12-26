# Contributing

## Verify a printer

A report from an HL-L8240CDW is especially useful. Follow the [hardware checklist](docs/verification.md) and open an issue with the printer model, firmware version, Zabbix version, SNMP version and which readings agree with the printer. For a wrong calculation, include the unit, capacity, current level and expected result for that one row.

Leave out serial numbers, IP addresses, hostnames, usernames, community strings, keys and passphrases. Avoid attaching full SNMP walks or host exports. Use fictional data for test fixtures.

## Run the integration suite

Use Docker Engine with Docker Compose v2 on Linux amd64. From the repository root, run the following commands. Start each run with a fresh lab. The final command removes the lab containers and sample volume.

```sh
docker compose -f tests/compose.yaml run --rm -T verify
docker compose -f tests/compose.yaml down -v
```

The lab starts the Zabbix 7.4.14 server and frontend, PostgreSQL, a simulator and a Python verifier. It uses an internal Docker network with no published ports. The database lives in memory and the example credentials only work inside this disposable lab. No connection to your printer or production Zabbix is needed.

The verifier imports the same template twice, links two hosts, checks the dashboard and asks the server to poll the simulator. The SNMPv2c community selects a synthetic profile.

| Profile | What is checked |
| --- | --- |
| `standard` | No Brother enterprise OIDs, non-default device index, sparse rows, paper state, sheets, sentinel values and invalid capacities |
| `fault` | Colour, monochrome and duplex counters, maintenance records, jam, output full, low magenta and critical black toner |
| `ready` | Recovery of all four alerts, no warning for an unused empty tray |
| `down` | Device down, no paper, missing supply and open cover |

The first poll runs discovery. A pending-values message during startup is expected. On failure, inspect `docker compose -f tests/compose.yaml logs --tail=80 server web printer` before cleanup.

## Change the template

Edit the YAML in `templates/` directly. Preserve existing UUIDs and item keys so upgrades retain their history. Add tests for new record types or printer quirks in `tests/fixtures.py` and `tests/verify.py`. Check that a missing optional OID leaves standard polling usable. Document any change to alert semantics or dashboard thresholds.

The GitHub Actions workflow runs the same integration test on pushes and pull requests with read-only repository access.

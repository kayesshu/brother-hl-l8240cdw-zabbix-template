"""Generate synthetic SNMPv2c fixtures inside the isolated lab, without a printer."""

from pathlib import Path

MIB = "1.3.6.1.2.1."
BROTHER = "1.3.6.1.4.1.2435.2.3.9."


def make_fixture(scenario):
    values = {}
    fault = scenario == "fault"
    standard = scenario == "standard"
    down = scenario == "down"

    def put(suffix, value, kind=2, base=MIB):
        oid = tuple(map(int, (base + suffix).split(".")))
        values[oid] = f"{kind}|{value}"

    put("1.1.0", "Brother HL-L8240CDW (simulated)", 4)
    put("1.3.0", 35042820, 67)
    # Device 3 has no printer row. Device 7 has sparse supply and tray indexes.
    put("25.3.2.1.5.3", 2)
    put("25.3.2.1.5.7", 5 if down else 3 if fault else 2)
    put("25.3.5.1.1.7", 3)
    put("25.3.5.1.2.7", "4820" if down else "0408" if fault else "0000", "4x")
    put("43.5.1.1.17.7", "LAB0000000", 4)
    put("43.10.2.1.3.7.1", 8 if standard else 7)
    put("43.10.2.1.4.7.1", 12345, 65)

    # Index, description, supply type, capacity, current level.
    supplies = [
        (1, "Black toner", 3, 3000, 120 if fault else 2160),
        (3, "Cyan toner", 3, 100, 48),
        (4, "Magenta toner", 3, 100, 11 if fault else 56),
        (9, "Yellow toner", 3, 100, 83),
        (22, "Drum", 9, 20000, 15400),
        (23, "Belt unit", 11, 50000, 39000),
        (32, "Waste toner box", 4, 100, 30),
        (38, "Fuser", 15, 100000, 92000),
    ]
    if standard:
        supplies += [(52, "Unknown", 1, -2, -2), (53, "Unmeasured", 1, 0, 25),
                     (54, "Out of range", 1, 200, 201), (55, "Some", 1, 200, -3),
                     (56, "Other", 1, 200, -1), (57, "Percentage", 1, -2, 63)]
    for index, name, kind, capacity, level in supplies:
        columns = {4: 4 if kind == 4 else 3, 5: kind, 6: name,
                   7: 19 if capacity == 100 or index == 57 else 7, 8: capacity, 9: level}
        for column, value in columns.items():
            put(f"43.11.1.1.{column}.7.{index}", value, 4 if column == 6 else 2)

    for index, name, capacity, level in [(1, "Tray 1", 250, 0 if fault else -3), (3, "MP tray", 30, 0)]:
        columns = {2: 3 if index == 1 else 5, 8: 8, 9: capacity, 10: level, 12: "A4", 13: name}
        for column, value in columns.items():
            put(f"43.8.2.1.{column}.7.{index}", value, 4 if column > 10 else 2)

    if not standard:
        put("1.1.7.0", "MFG:Brother;MDL:HL-L8240CDW;CLS:PRINTER;", 4, BROTHER)
        put("4.2.1.5.4.5.2.0", "Paper Jam" if fault else "Ready", 4, BROTHER)
        put("4.2.1.5.5.17.0", "DEMO", 4, BROTHER)
        life = {"6f": 400 if fault else 7200, "70": 4800, "71": 1100 if fault else 5600,
                "72": 8300, "41": 7700, "69": 7800, "6a": 9200, "6d": 8900,
                "6b": 12000, "ee": 42}  # Invalid percentage and unknown record.
        counts = {"00": 12345, "01": 8000, "02": 4345, "06": 2450}
        for field, records in [(8, life), (10, counts)]:
            data = "".join(f"{key}0104{number:08x}" for key, number in records.items())
            put(f"4.2.1.5.5.{field}.0", data + "ff", "4x", BROTHER)

    with Path(f"/samples/{scenario}.snmprec").open("w") as output:
        for oid in sorted(values):
            print(".".join(map(str, oid)), values[oid], sep="|", file=output)


for profile in ("ready", "standard", "fault", "down"):
    make_fixture(profile)

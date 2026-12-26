"""Integration test for the disposable Zabbix instance in tests/compose.yaml."""

import json
import time
from http.client import HTTPConnection, HTTPException
from pathlib import Path

API = "/api_jsonrpc.php"
TEMPLATE = "Brother HL-L8240CDW by SNMP"
TOKEN = None


def call(method, **params):
    headers = {"Content-Type": "application/json-rpc"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    payload = json.dumps(dict(jsonrpc="2.0", method=method, params=params, id=1)).encode()
    client = HTTPConnection("web", 8080, timeout=10)
    try:
        client.request("POST", API, payload, headers)
        data = json.load(client.getresponse())
    finally:
        client.close()
    if "error" in data:
        raise RuntimeError(data["error"])
    return data["result"]


def login():
    for attempt in range(60):
        try:
            version = call("apiinfo.version")
            assert version == "7.4.14", version
            return call("user.login", username="Admin", password="zabbix")
        except (OSError, ValueError, RuntimeError, HTTPException):
            if attempt == 59:
                raise
            time.sleep(2)


def install():
    source = Path("/templates/brother-hl-l8240cdw-7.4.yaml").read_text()
    rules = {key: dict(createMissing=True, updateExisting=True)
             for key in ["templates", "items", "triggers", "discoveryRules", "templateDashboards", "valueMaps"]}
    rules["template_groups"] = dict(createMissing=True)
    for _ in range(2):
        imported = call("configuration.import", format="yaml", source=source, rules=rules)
        assert imported
    template, = call("template.get", filter={"host": TEMPLATE})
    print("Zabbix 7.4.14 imported the YAML twice.")
    return template["templateid"]


def interface(profile):
    return dict(version=2, bulk=1, community=profile)


def add_host(profile, group_id, template_id):
    ident = call("host.create", host="Simulated-" + profile, groups=[{"groupid": group_id}],
                 interfaces=[dict(type=2, main=1, ip="", dns="printer", useip=0, port="161",
                                  details=interface(profile))], templates=[dict(templateid=template_id)])["hostids"][0]
    dashboard, = call("hostdashboard.get", hostids=ident, selectPages="extend")
    assert len(dashboard["pages"]) == 2, dashboard
    return ident


def poll(host):
    for item in call("item.get", hostids=host, filter={"type": 20}, output=["itemid"]):
        call("task.create", type=6, request=dict(itemid=item["itemid"]))


def check(host, expected, problems, standard=False):
    """Wait for configuration sync, discovery and at least two dependent item updates."""
    for attempt in range(15):
        poll(host)
        time.sleep(7)
        items = call("item.get", hostids=host, output=["key_", "lastvalue", "lastclock", "error"])
        rules = call("discoveryrule.get", hostids=host, output=["key_", "error"])
        triggers = call("trigger.get", hostids=host, output=["description", "error", "value"])
        errors = [obj for obj in items + rules + triggers if obj["error"]]
        values = {row["key_"]: row["lastvalue"] for row in items if int(row["lastclock"])}
        mismatch = {k: (v, values.get(k)) for k, v in expected.items() if values.get(k) != v}
        active = {t["description"].split(" (")[0] for t in triggers if t["value"] == "1"}
        if errors or mismatch or active != problems or len(rules) != 4:
            print(f"Poll {attempt + 1} · {len(mismatch)} values pending, {len(active)} active alarms, {len(errors)} errors")
            continue
        if standard:
            assert not any(k.startswith(("brother.meters[", "brother.life[")) for k in values)
            for index in (52, 53, 54, 55, 56):
                assert f"brother.supply.level[7.{index}]" in values
                assert f"brother.supply.pct[7.{index}]" not in values
        else:
            assert len([k for k in values if k.startswith("brother.life[")]) == 8
        print("Verified", len(values), "values and", len(active), "active triggers.")
        return
    raise AssertionError((mismatch, active, errors))


TOKEN = login()
template_id = install()
group_id = call("hostgroup.create", name="Test printers")["groupids"][0]
standard_id = add_host("standard", group_id, template_id)
fault_id = add_host("fault", group_id, template_id)
time.sleep(7)
common = {"brother.uptime": "350428", "brother.serial": "LAB0000000", "brother.print.total": "12345",
          "brother.tray.level[7.3]": "0", "brother.supply.pct[7.32]": "30", "brother.status": "3"}
vendor = {"brother.model": "HL-L8240CDW", "brother.firmware": "DEMO", "brother.print.unit": "Impressions",
          "brother.meters[meters02]": "4345", "brother.meters[meters01]": "8000",
          "brother.meters[meters06]": "2450", "brother.meters[meters00]": "12345"}
normal = {"brother.error.mask": "0", "brother.errors": "No faults reported",
          "brother.supply.pct[7.1]": "72", "brother.tray.level[7.1]": "-3"}
print("Standard MIBs only")
check(standard_id, common | normal | {"brother.print.unit": "Sheets", "brother.supply.pct[7.57]": "63"}, set(), standard=True)
print("Brother extensions and simultaneous faults")
check(fault_id, common | vendor | {"brother.error.mask": "1032", "brother.errors": "Paper jam, Output full",
      "brother.supply.pct[7.1]": "4", "brother.life[life6f]": "4", "brother.panel": "Paper Jam"},
      {"Brother printer: Paper jam", "Brother printer: Output tray full",
       "Brother printer: Black toner critical", "Brother printer: Magenta toner low"})
print("Recovery")
iface, = call("hostinterface.get", hostids=fault_id)
call("hostinterface.update", interfaceid=iface["interfaceid"], details=interface("ready"))
time.sleep(7)
check(fault_id, common | vendor | normal | {"brother.panel": "Ready", "brother.life[life6f]": "72"}, set())
print("Device down, no paper, missing supply and open cover")
call("hostinterface.update", interfaceid=iface["interfaceid"], details=interface("down"))
time.sleep(7)
check(fault_id, common | vendor | {"brother.device": "5", "brother.error.mask": "18464",
      "brother.errors": "No paper, Door open, Supply missing"},
      {"Brother printer: Device down", "Brother printer: Out of paper",
       "Brother printer: Toner empty or supply missing", "Brother printer: Cover open"})
print("All integration checks passed.")

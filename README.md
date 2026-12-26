# Brother HL-L8240CDW for Zabbix

[![Zabbix 7.4.14](https://img.shields.io/badge/Zabbix-7.4.14-B51C28)](https://www.zabbix.com/documentation/7.4/en/manual/config/items/itemtypes/snmp)
![SNMP v2c and v3](https://img.shields.io/badge/SNMP-v2c%20%2F%20v3-255485)
[![MIT license](https://img.shields.io/badge/license-MIT-147366)](LICENSE)

Check toner levels, see which tray needs attention and track colour versus monochrome printing from a Zabbix host dashboard. The template runs on the Zabbix server or proxy using numeric SNMP OIDs. It needs no agent, external scripts or vendor MIB files.

**[Download the template](templates/brother-hl-l8240cdw-7.4.yaml?raw=1)** · [Check a physical printer](docs/verification.md) · [Run the test lab](CONTRIBUTING.md)

![Zabbix dashboard for a simulated HL-L8240CDW with black toner at 4%, magenta at 11%, a paper jam and a full output tray](docs/dashboard.png)

*Zabbix 7.4.14 with simulated SNMP data. The screenshot shows four simultaneous alerts. The template has passed lab tests. Hardware verification on an HL-L8240CDW is still pending.*

## Install

1. Enable SNMP on the printer through Brother Web Based Management. Prefer **SNMPv3 with authentication and privacy**. If using v2c, configure a dedicated read-only community on a trusted network. Permit queries from your Zabbix server or proxy to UDP 161.
2. Save [the YAML file](templates/brother-hl-l8240cdw-7.4.yaml) using GitHub’s **Download raw file** button. In **Data collection → Templates → Import**, select it, review the changes and import. The group is **Templates/Printers**.
3. Open or create the printer host under **Data collection → Hosts**. Add an **SNMP** interface with its address, port and matching SNMP settings. Keep credentials on the host interface or in secret macros. An existing interface can be reused.
4. Link **Brother HL-L8240CDW by SNMP** and save. This template works independently. If you also use a generic template, check for overlapping availability alerts before removing anything.
5. Check **Monitoring → Latest data** for uptime and printer status. Allow two five-minute polling cycles for discovered items. Open **Monitoring → Hosts → Dashboards** for **Overview** and **Maintenance and paper**.

## What appears

| Reading | Source | Interval |
| --- | --- | --- |
| SNMP uptime, printer and device state, error flags, serial number | SNMPv2-MIB, HOST-RESOURCES-MIB, Printer-MIB | 1 min |
| System description | SNMPv2-MIB | 1 hour |
| Supply levels, waste receptacle space, input trays, media, lifetime print meter | Printer-MIB | 5 min |
| Model, firmware, panel message, total, monochrome, colour and duplex counts | Brother enterprise 2435, where available | 5 min |
| Toner, drums, belt, fuser and paper feed kit life | Brother enterprise 2435, where available | 5 min |

Four discovery rules follow the reported supply, tray, counter and maintenance records. A changed row order or an optional tray needs no hand-edited OIDs. Brother-specific data depends on firmware and SNMP access. The standard tables continue to work if the private branch is unavailable.

**Reading the numbers**

- A waste toner box shows **free space**. A low percentage means it is nearly full.
- The raw level preserves the printer's status codes. For example, `-3` means some material remains, with no precise quantity. An unknown level produces no percentage sample. Check the timestamp before relying on an old percentage.
- **Meter unit** distinguishes impressions from sheets. A double-sided sheet can count as two impressions. Duplex is a separate counter and can overlap colour and monochrome counts.
- The supply alerts use the standard Printer-MIB readings. Brother maintenance percentages appear separately so the same cartridge does not generate two sets of percentage alerts.

## Alerts and tuning

Paper jams, an open cover, no paper, missing trays, an empty or missing supply, a full output tray, offline state, device down and service requests require two detections. An empty multipurpose tray by itself does not open a problem.

Override these template macros on a host to adjust the defaults.

| Macro | Default | Effect |
| --- | --- | --- |
| `{$BROTHER.NODATA}` | `5m` | Raise an Average problem when SNMP uptime stops arriving. |
| `{$BROTHER.SUPPLY.WARN}` | `15` | Raise a Warning when both latest valid percentages are at or below 15%. |
| `{$BROTHER.SUPPLY.CRIT}` | `5` | Raise an Average problem in place of the warning when both readings are at or below 5%. |

Keep the critical threshold below the warning threshold. Both samples must be within 15 minutes. A valid reading above the warning threshold clears a supply problem. The dashboard uses fixed colour bands for the defaults. Adjust the honeycomb widget thresholds separately if you change the macros.

## Compatibility and support

The target is **Zabbix 7.4.14** and the **Brother HL-L8240CDW**. The integration suite uses Zabbix 7.4.14 and simulated SNMPv2c responses. SNMPv3 uses the same OIDs and needs local verification. Other printer models and Zabbix versions have not been tested.

See the [verification guide and OID reference](docs/verification.md) for missing data or unusual readings. Hardware reports are welcome through [GitHub Issues](https://github.com/kayesshu/brother-hl-l8240cdw-zabbix-template/issues). Remove identifiers and secrets before sharing any findings.

Independent community project, licensed under [MIT](LICENSE). Brother and Zabbix are trademarks of their respective owners.

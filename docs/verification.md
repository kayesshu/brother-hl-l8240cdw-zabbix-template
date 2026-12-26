# Verify an HL-L8240CDW

Start with the [installation steps](../README.md#install). No printer changes or test faults are needed for these checks.

## First ten minutes

1. Open **Monitoring → Latest data** for the printer. Check **SNMP agent uptime** and **Printer status** first. An idle or sleeping printer may report Idle.
2. Compare **Lifetime print count** with the counter on the printer. Read **Meter unit** beside it. If you have an ordinary print job to send, compare before and after the next five-minute poll.
3. Filter by the tag `component: supply`. Compare the discovered names and percentages with the supplies section of Brother Web Based Management. Look at the raw level and its timestamp if a percentage is missing.
4. Check **Maintenance and paper**. An unused MP tray may be empty. A tray reporting `Some remaining` has no precise sheet count.
5. Check the optional Brother entries under `component: maintenance` and `component: usage`. Compare the colour and monochrome counts with the printer. A missing Brother field may reflect firmware support or the SNMP view.

The raw table items deliberately keep no history. Their dependent items store the individual readings. After discovery, the next poll fills the new items. To accelerate a check, select **Execute now** on the relevant **Collect…** master item, then repeat after discovery finishes.

## If readings are missing

| Symptom | Check |
| --- | --- |
| No uptime | Confirm the selected server or proxy can reach the printer on UDP 161. Check the v3 security level, authentication, privacy and context, or the v2c community. |
| Uptime works, printer readings do not | Check whether the read view includes HOST-RESOURCES-MIB and Printer-MIB. In **Data collection → Hosts → Items**, inspect the error on the corresponding master item. |
| Timeouts on table walks | Try lowering **Max repetition count** on the SNMP interface to 5. Confirm the printer responds while asleep. |
| Some percentages are missing | Look for a negative level, missing capacity, or level above capacity. The template skips percentages it cannot calculate safely. |
| Private counters are empty | Confirm access to the Brother branch below. Only recognised four-byte records are decoded. Standard monitoring is independent. |
| No notifications | Open **Monitoring → Problems** first. Configure your own Zabbix actions and media for notifications. The template creates triggers only. |

## Read-only SNMP checks

If you use Net-SNMP, run these from a machine with the same access as the monitoring server. The examples assume your Net-SNMP client already has its SNMP version and read credentials in a protected local configuration. Replace the documentation address. Keep credentials out of commands, shell history, screenshots and issues.

```sh
printer=192.0.2.25
snmpget  -On -t 3 -r 1 "$printer" 1.3.6.1.2.1.1.3.0
snmpwalk -On -t 3 -r 1 "$printer" 1.3.6.1.2.1.25.3.5.1
snmpwalk -On -t 3 -r 1 "$printer" 1.3.6.1.2.1.43.11.1.1
snmpwalk -On -t 3 -r 1 "$printer" 1.3.6.1.2.1.43.8.2.1
snmpwalk -On -t 3 -r 1 "$printer" 1.3.6.1.2.1.43.10.2.1
```

For the optional Brother counters, check locally for non-empty octet strings. Do not post the raw payloads.

```sh
snmpget -On -Ox -t 3 -r 1 "$printer" \
  1.3.6.1.4.1.2435.2.3.9.4.2.1.5.5.8.0 \
  1.3.6.1.4.1.2435.2.3.9.4.2.1.5.5.10.0
```

## OID reference

All standard entries below are relative to `1.3.6.1.2.1`.

| Object | Suffix | How the template uses it |
| --- | --- | --- |
| sysDescr, sysUpTime | `.1.1.0`, `.1.3.0` | Description and hundredths of a second converted to seconds |
| hrDeviceStatus | `.25.3.2.1.5` | Matched to the first valid hrPrinterStatus index |
| hrPrinterStatus, hrPrinterDetectedErrorState | `.25.3.5.1.1`, `.25.3.5.1.2` | Printer state and the 15 defined flags, most significant bit first |
| prtGeneralSerialNumber | `.43.5.1.1.17` | Serial for the same device index, when exposed |
| prtInputEntry | `.43.8.2.1` | Columns 9, 10, 12 and 13 for capacity, level, media and name |
| prtMarkerEntry | `.43.10.2.1` | Columns 3 and 4 for the first meter in impressions (7) or sheets (8) |
| prtMarkerSuppliesEntry | `.43.11.1.1` | Columns 4, 6, 7, 8 and 9 for class, description, unit, capacity and level |

Supply and input indexes retain both device and row numbers. Negative values mean other/unrestricted (`-1`), unknown (`-2`) or some remaining (`-3`). Supply unit 19 is already a percentage. Other units require a positive maximum and a level between zero and that maximum. Class 4 is a receptacle, so its reported free space is used directly.

Brother objects below are relative to `1.3.6.1.4.1.2435.2.3.9`. Their availability on this model is unconfirmed.

| Object | Suffix | Interpretation |
| --- | --- | --- |
| Device ID | `.1.1.7.0` | Model from the MDL field |
| Panel message | `.4.2.1.5.4.5.2.0` | Display text when available |
| Firmware | `.4.2.1.5.5.17.0` | Version text |
| Maintenance | `.4.2.1.5.5.8.0` | Recognised life records, in hundredths of a percent |
| Print counters | `.4.2.1.5.5.10.0` | Record codes 00, 01, 02 and 06 for total, monochrome, colour and duplex |

The decoder expects a one-byte record identifier, `01 04`, and four big-endian value bytes. It accepts a final `FF` terminator and ignores unknown codes, all-ones values and life readings over 100%. The older two-byte format is outside the tested scope.

## References

- [Brother HL-L8240CDW specifications and network protocols](https://support.brother.com/g/s/id/htmldoc/printer/cv_hll3220cw/uke/html/GUID-2E7A7E59-10C1-4182-864D-7D1C021BC548_1.html?c=gb&lang=en&prod=hll8240cdw_eu_as)
- [RFC 2790, Host Resources MIB](https://www.rfc-editor.org/rfc/rfc2790#page-18) and [RFC 3805, Printer MIB v2](https://www.rfc-editor.org/rfc/rfc3805)
- [Brother Python library](https://pypi.org/project/brother/5.1.1/) for the community-documented Brother OIDs and record identifiers. It is not a runtime dependency.
- [Zabbix 7.4 SNMP agent items](https://www.zabbix.com/documentation/7.4/en/manual/config/items/itemtypes/snmp) and [low-level discovery](https://www.zabbix.com/documentation/7.4/en/manual/discovery/low_level_discovery)

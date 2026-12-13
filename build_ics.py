#!/usr/bin/env python3
"""Build zenit-kazan.ics from matches.json.

Times in matches.json are Moscow time (UTC+3, no DST); the ICS stores UTC,
so Outlook shows each match in the viewer's local time zone.
Each match has a stable UID, so a refreshed subscription updates events in place.
"""
import json
import sys
from datetime import datetime, timedelta, timezone

MSK = timezone(timedelta(hours=3))
DURATION = timedelta(hours=2)


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line: str) -> str:
    # RFC 5545: lines max 75 octets, continuation starts with a space
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > 74:
            out.append(cur.decode("utf-8"))
            cur = b" " + b
        else:
            cur += b
    out.append(cur.decode("utf-8"))
    return "\r\n".join(out)


def main(src: str, dst: str) -> None:
    matches = json.load(open(src, encoding="utf-8"))
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    fmt = "%Y%m%dT%H%M%SZ"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//zenit-kazan-calendar//Zenit-Kazan volleyball//RU",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Зенит-Казань — матчи",
        "X-WR-CALDESC:Календарь матчей ВК «Зенит-Казань». Обновляется раз в неделю.",
        "X-WR-TIMEZONE:Europe/Moscow",
        "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
        "X-PUBLISHED-TTL:PT12H",
    ]
    for m in matches:
        start = datetime.strptime(m["msk"], "%Y-%m-%d %H:%M").replace(tzinfo=MSK).astimezone(timezone.utc)
        end = start + DURATION
        home_game = m["home"].startswith("Зенит-Казань")
        tag = "🏠" if home_game else "✈️"
        summary = f"🏐 {tag} {m['home']} — {m['away']}"
        loc = "Центр волейбола «Санкт-Петербург», Казань" if home_game else m["city"]
        desc = (f"{m['comp']}\nНачало: {m['msk'][11:]} МСК\n"
                f"Источник: zenit-kazan.com/statistics/games/")
        lines += [
            "BEGIN:VEVENT",
            f"UID:{m['id']}@zenit-kazan-calendar",
            f"DTSTAMP:{now}",
            f"DTSTART:{start.strftime(fmt)}",
            f"DTEND:{end.strftime(fmt)}",
            f"SUMMARY:{esc(summary)}",
            f"LOCATION:{esc(loc)}",
            f"DESCRIPTION:{esc(desc)}",
            "CATEGORIES:Волейбол",
            "TRANSP:TRANSPARENT",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "DESCRIPTION:Скоро матч Зенит-Казань",
            "TRIGGER:-PT30M",
            "END:VALARM",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    with open(dst, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(fold(l) for l in lines) + "\r\n")
    print(f"{len(matches)} events -> {dst}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "matches.json",
         sys.argv[2] if len(sys.argv) > 2 else "zenit-kazan.ics")

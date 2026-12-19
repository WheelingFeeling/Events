#!/usr/bin/env python3
"""Publish legacy feeds and combined, auto-updating selections from the master ICS."""
from __future__ import annotations
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "docs" / "wheeling-events.ics"
OUTPUT = ROOT / "docs" / "feeds"

def unfold(text: str) -> list[str]:
    lines=[]
    for line in text.replace("\r\n","\n").replace("\r","\n").split("\n"):
        if line.startswith((" ","\t")) and lines:
            lines[-1]+=line[1:]
        elif line:
            lines.append(line)
    return lines

def escape(value: str) -> str:
    return value.replace("\\","\\\\").replace("\n","\\n").replace(",","\\,").replace(";","\\;")

def fold(line: str) -> str:
    parts=[]; current=""
    for char in line:
        if len((current+char).encode("utf-8")) > 73:
            parts.append(current); current=char
        else: current+=char
    parts.append(current)
    return "\r\n ".join(parts)

def event_properties(event: list[str]) -> dict[str,str]:
    result={}
    for line in event:
        key, sep, val=line.partition(":")
        if sep: result[key.split(";",1)[0]]=val
    return result

def labels(props: dict[str,str]) -> set[str]:
    """Return zero or one focused category per event; only All intentionally overlaps."""
    summary=props.get("SUMMARY","")
    description=props.get("DESCRIPTION","")
    desc=description.replace("\\n"," ").replace("\\, ",", ").casefold()
    location=props.get("LOCATION","").replace("\\, ",", ").casefold()
    searchable=" ".join((summary.casefold(),desc,location))
    categories=set()
    m=re.search(r"(?:^|\\n)Categories:\s*(.*?)(?:\\n|$)", description, re.I)
    if m:
        categories={x.strip().casefold() for x in re.split(r"\\,",m.group(1))}

    # Assign one primary bucket. The order keeps the named special-interest feeds distinct.
    if re.search(r"\b(?:wheeling\s+)?nailers\b", summary, re.I):
        return {"nailers"}
    if ("smart centre market" in location
            or "smart-centre-market" in desc
            or re.search(r"\briver watches?\b", summary, re.I)):
        return {"smart-centre-market"}
    # Waterfront Hall is treated as nightlife by venue, regardless of source category.
    # "All Events" still includes it automatically because that feed contains everything.
    if "waterfront hall" in location:
        return {"nightlife"}
    shopping_terms=re.search(
        r"\b(craft\s+(?:fair|show|market)|holiday\s+(?:market|bazaar|craft\s+show)|"
        r"christmas\s+(?:market|bazaar|craft\s+show)|vendor\s+(?:fair|market|show)|"
        r"artisan\s+(?:market|fair|show)|makers?\s+market|shopping\s+event|"
        r"craft\s+and\s+vendor\s+show|craft\s+vendor\s+fair)\b",
        searchable,
    )
    if "shopping" in categories or "antiques" in categories or shopping_terms:
        return {"shopping"}
    nightlife=( "food and wine" in categories
        or re.search(r"\b(?:bar|pub|brewery|casino|wine|cocktail|lounge|nightlife|late night)\b",searchable)
        or re.search(r"\b(21\+|21 and over|adults only)\b",searchable))
    if nightlife:
        return {"nightlife"}
    if any(x in categories for x in ("art","music","theater","theatre","comedy")):
        return {"arts-live"}
    family_terms=("family fun" in categories or "all ages" in searchable or "all-ages" in searchable
                  or "families and children" in searchable or "children of all ages" in searchable
                  or "family-friendly" in searchable or "family friendly" in searchable)
    if family_terms:
        return {"family-friendly"}
    return set()

def main() -> None:
    raw=MASTER.read_text(encoding="utf-8")
    logical=unfold(raw)
    header=[]; events=[]; current=None
    for line in logical:
        if line=="BEGIN:VEVENT": current=[line]
        elif current is not None:
            current.append(line)
            if line=="END:VEVENT": events.append(current); current=None
        elif line!="END:VCALENDAR": header.append(line)
    if not events: raise SystemExit("Master calendar has no events")

    groups={
        # All is a complete feed; focused feeds use exclusive primary buckets.
        "all":("All Wheeling Events",lambda tags: True),
        "smart-centre-market":("SMART Centre Market Events",lambda tags:"smart-centre-market" in tags),
        "nailers":("Wheeling Nailers",lambda tags:"nailers" in tags),
        "family-friendly":("Family Friendly — All Ages",lambda tags:"family-friendly" in tags),
        "nightlife":("Nightlife & Evening Events",lambda tags:"nightlife" in tags),
        "arts-live":("Arts & Live Entertainment",lambda tags:"arts-live" in tags),
        "shopping":("Shopping & Markets",lambda tags:"shopping" in tags),
        # Preserve this URL for anyone who used the earlier combined selection.
        "nailers-shopping":("Wheeling Nailers and Shopping & Markets",
                           lambda tags:bool(tags & {"nailers","shopping"})),
    }
    for slug,(name,include) in groups.items():
        selected=[]; seen=set()
        for event in events:
            props=event_properties(event)
            if not include(labels(props)): continue
            uid=props.get("UID","")
            if uid and uid in seen: continue
            if uid: seen.add(uid)
            selected.append(event)
        if not selected: raise SystemExit(f"{name} feed is empty; refusing to publish")
        lines=[x for x in header if not x.startswith(("NAME:","X-WR-CALNAME:"))]
        lines.extend((f"NAME:{escape(name)}",f"X-WR-CALNAME:{escape(name)}"))
        for event in selected: lines.extend(event)
        lines.append("END:VCALENDAR")
        out=OUTPUT/f"{slug}.ics"; out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text("\r\n".join(fold(x) for x in lines)+"\r\n",encoding="utf-8",newline="")
        print(f"Wrote {len(selected)} events to {out.relative_to(ROOT)}")

if __name__=="__main__": main()

from pathlib import Path
import json, re
from datetime import datetime, timezone
from email.utils import format_datetime
from html import unescape
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
base = "https://tmarsee530.github.io/reformed-ledger-site/"
atom = "http://www.w3.org/2005/Atom"
ET.register_namespace("atom", atom)
rss = ET.Element("rss", version="2.0")
channel = ET.SubElement(rss, "channel")
for key, value in {"title":"The Reformed Ledger","link":base,"description":"Examining all things in the light of Scripture.","language":"en-us"}.items():
    ET.SubElement(channel,key).text = value
ET.SubElement(channel, "{"+atom+"}link", href=base+"feed.xml", rel="self", type="application/rss+xml")
entries = []
for folder in ("articles", "devotions"):
    for path in (root/folder).rglob("index.html"):
        raw = path.read_text(encoding="utf-8")
        match = re.search(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)
        if not match:
            continue
        data = json.loads(match.group(1))
        if data.get("@type") != "Article":
            continue
        date = datetime.fromisoformat(data["datePublished"]).replace(tzinfo=timezone.utc)
        url = base + path.parent.relative_to(root).as_posix() + "/"
        entries.append((date,url,unescape(data["headline"]),unescape(data.get("description",""))))
for date,url,title,desc in sorted(entries,reverse=True):
    item = ET.SubElement(channel,"item")
    for key,value in {"title":title,"link":url,"description":desc,"pubDate":format_datetime(date,usegmt=True)}.items():
        ET.SubElement(item,key).text = value
    ET.SubElement(item,"guid",isPermaLink="true").text = url
ET.indent(rss)
ET.ElementTree(rss).write(root/"feed.xml",encoding="utf-8",xml_declaration=True)

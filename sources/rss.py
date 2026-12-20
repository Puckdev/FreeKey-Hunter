
import xml.etree.ElementTree as ET
import requests

def fetch_rss(feed_url):
    response = requests.get(feed_url, timeout=20,
                            headers={"User-Agent": "FreeKeyHunter/0.4"})
    response.raise_for_status()
    root = ET.fromstring(response.content)
    out = []
    # RSS 2.0 y Atom básico
    for node in root.findall(".//item"):
        out.append({
            "title": node.findtext("title", default=""),
            "url": node.findtext("link", default=""),
            "description": node.findtext("description", default=""),
            "published_date": node.findtext("pubDate", default=""),
            "source": feed_url
        })
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    for node in root.findall(".//atom:entry", ns):
        link = node.find("atom:link", ns)
        out.append({
            "title": node.findtext("atom:title", default="", namespaces=ns),
            "url": link.attrib.get("href", "") if link is not None else "",
            "description": node.findtext("atom:summary", default="", namespaces=ns),
            "published_date": node.findtext("atom:updated", default="", namespaces=ns),
            "source": feed_url
        })
    return out

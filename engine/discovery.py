"""Offline candidate matching; never overwrites verified lead data."""
import re
import unicodedata
from urllib.parse import urlsplit

def normalize(name):
    return " ".join(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", name).encode("ascii","ignore").decode().lower()))

def candidates(company, elements, source_url=None):
    result = {}
    name = normalize(company)
    if not name:
        return []
    for element in elements:
        tags = element.get("tags", {})
        source = "https://www.openstreetmap.org/{}/{}".format(element.get("type"), element.get("id"))
        exact_source = source_url == source
        if not exact_source and normalize(tags.get("name", "")) != name:
            continue
        site = tags.get("contact:website") or tags.get("website")
        if not isinstance(site,str):
            continue
        try:
            u = urlsplit(site)
            if u.scheme != "https" or not u.hostname or u.username or u.password or u.port or "." not in u.hostname:
                continue
        except ValueError:
            continue
        result[site] = {"website":site,"source_url":source,"match":"same_osm_record" if exact_source else "name_only","verified":False}
    return list(result.values())

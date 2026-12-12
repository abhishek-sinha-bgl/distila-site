from generate_public_information import build, graph, entity_node, ROOT, J, READ, PREFIX
import hashlib,json
from jsonschema import Draft202012Validator
p=J("data/public-boundary.json");d=J("data/publications.json");files,s,o=build()
ids={x["id"] for x in d["publications"] if x["standing"]=="published"}
assert ids=={x["id"] for x in s["publications"]}
assert len(o)==9 and len({x["id"] for x in o})==9
by={x["id"]:x for x in s["publications"]}
research=graph(READ("insights/research/index.html"));coll=next(x for x in research if x["@type"]=="CollectionPage")
expected={x["canonical_url"]+("#report" if x["type"]=="institutional_report" else "#publication") for x in by.values() if x["type"] in ("institutional_report","technical_paper")}
assert {x["@id"] for x in coll["hasPart"]}==expected and len(coll["hasPart"])==len(expected)
c=graph(READ("insights/publications/index.html"))[0]["mainEntity"]
assert c["numberOfItems"]==len(ids) and {x["item"]["url"] for x in c["itemListElement"]}=={x["canonical_url"] for x in by.values()}
for w in d["publications"]:
 if w["type"] not in ("institutional_report","technical_paper"):continue
 r=by[w["id"]];n=entity_node(graph(READ(w["source"]["path"])),w)
 assert n["name"]==r["title"] and n["datePublished"]==r["publication_date"] and n["version"]==r["editions"][0]["label"]
 assert n["abstract"]==r["abstract"] and r["citation"]
 if r["rights"]:assert n["license"]==r["rights"]["license_url"] and "third-party" in r["rights"]["notice"].lower()
 if r["review_status"]:assert n["creativeWorkStatus"]==r["review_status"]
 if r["editions"][0].get("doi"):assert n.get("identifier")==r["editions"][0]["doi"]
for w in s["publications"]:
 assert set(w["availability"])=={"abstract","citation","rights","review_status","edition","qualifications","doi","relationships","artifact_identity"}
 assert w["provenance"]["identity_and_associations"]=="publication_registry"
 assert (w["abstract"] is None)==(w["abstract_status"]=="not_available_in_projection")
 if w["type"]=="institutional_report":assert w["rights"] and w["abstract"] and w["material_qualifications"] and w["editions"][0]["artifacts"][0]["sha256"]
assert all(x in ids for rel in s["relationships"] for x in (rel["from"],rel["to"]))
def walk(x):
 if isinstance(x,dict):
  for k,v in x.items():
   assert k not in {"source","manifest","manifest_revision","path","metadata_basis","local_aliases"},k
   walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
walk(s);walk(o)
if p["public_information"]:
 folder=PREFIX.lstrip("/")
 data=J(folder+"publications.json");offers=J(folder+"offerings.json");schema=J(folder+"schema.json");index=J(folder+"index.json")
 Draft202012Validator.check_schema(schema)
 Draft202012Validator(schema).validate(data)
 Draft202012Validator(schema).validate(offers)
 Draft202012Validator(schema).validate(index)
 assert len({x["id"] for x in offers["offerings"]})==len(offers["offerings"])
 assert all(x["enquiry_url"].startswith("mailto:") and x["availability"]=="confirm_by_enquiry" for x in offers["offerings"])
 assert offers["offerings"]==o
 checksum=data.pop("snapshot_sha256")
 assert checksum==hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()==index["snapshot_sha256"]
 assert "observed_on" not in data and "events" not in data
 assert all(PREFIX+"index.json" in READ(x) for x in ("index.html","insights/research/index.html","insights/publications/index.html"))
 assert not (ROOT/"public-build"/folder/"updates.atom").exists()
else:
 assert all(PREFIX+"index.json" not in READ(x) for x in ("index.html","insights/research/index.html","insights/publications/index.html"))
print(json.dumps({"semantic_collection":len(expected),"catalogue_items":len(ids),"offering_routes_examined":len(o),"public_information_enabled":p["public_information"],"verified_abstracts":sum(bool(x["abstract"]) for x in by.values()),"status":"PASS"}))

"""Independent DOI registration metadata diagnostic. Never substitutes for destination checks."""
import json, urllib.request, urllib.error, concurrent.futures
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/"data/publications.json").read_text())
records=[(p,e) for p in data["publications"] for e in p.get("editions",[]) if e.get("doi")]
def inspect(pair):
    p,e=pair;doi=e["doi"];url="https://api.datacite.org/dois/"+doi
    row={"doi":doi,"url":url,"expected_title":p["title"],"expected_author":"Abhishek Sinha"}
    try:
        req=urllib.request.Request(url,headers={"Accept":"application/vnd.api+json","User-Agent":"Epistamate publication registration diagnostic"})
        with urllib.request.urlopen(req,timeout=15) as response:
            a=json.load(response)["data"]["attributes"];row["http_status"]=response.status
        row.update({"registered_doi":a.get("doi"),"titles":[t["title"] for t in a.get("titles",[])],"creators":a.get("creators",[]),"version":a.get("version"),"registered_url":a.get("url"),"state":a.get("state")})
        same=a.get("doi","").lower()==doi.lower()
        author=any("sinha" in c.get("name","").lower() and "abhishek" in c.get("name","").lower() for c in a.get("creators",[]))
        row["classification"]="registered_identity_candidate" if same and author else "identity_mismatch"
        row["qualification"]="Compare exact title, edition and registered URL manually; registration alone does not establish live landing-page availability."
    except urllib.error.HTTPError as ex:
        row.update({"http_status":ex.code,"classification":"registration_not_found" if ex.code==404 else "http_failure","error":str(ex)})
    except Exception as ex:
        row.update({"classification":"transport_or_retrieval_failure","error":str(ex)})
    return row
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: rows=list(pool.map(inspect,records))
(ROOT/"qa").mkdir(exist_ok=True)
(ROOT/"qa"/"doi-registration-diagnostic.json").write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))

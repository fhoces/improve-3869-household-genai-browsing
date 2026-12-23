"""Label websites with the paper's prompts (Internet Appendix IA.1).

  python3 s1_label_sites.py prepare <sites.csv> <work folder>     reads each site's home page, writes the first requests
  python3 s1_label_sites.py second <work folder>                  from the first answers, writes requests 2 and 4
  python3 s1_label_sites.py table <work folder> <site_labels.csv> reads all answers, writes the site table

sites.csv: column domain, one line per site, most page views first (the paper: top 160,000 of 2023, PDF p. 57).
This program calls no model and needs no key. It writes requests; the user has them answered by a model (a paid service, never used by us)
and saves the answers as answers1.jsonl, answers2.jsonl and answers4.jsonl in the work folder.
The prompts are the authors' text: paste them in the files of prompts/ first. Without them the program stops.
Requests are lines {"id", "prompt"}; answers are lines {"id", "answer"} with the model's text, or an empty text for a refusal.
The paper's prompt for the exposure of a whole site is not used: equation (1) uses the activities."""
import csv, json, os, re, sys, urllib.request

PROMPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompts")
ADULT = "adult content, likely of a sexual nature"   # PDF p. 57: text used when the model refuses


def prompt(name, **fields):
    t = open(os.path.join(PROMPTS, name), encoding="utf8").read()
    if t.startswith("PASTE HERE"):
        raise SystemExit(f"code/prompts/{name}: paste the paper's prompt first (the file says where it is)")
    t = t.replace('{available_data if metadata else "No additional metadata available."}', "{available_data}")
    t = t.replace("{{", "{").replace("}}", "}")
    for k, v in fields.items():
        t = t.replace("{" + k + "}", v)
    return t


def metadata(html):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    out = []
    if soup.title and soup.title.get_text(strip=True):
        out.append("title: " + soup.title.get_text(strip=True))
    for name in ("description", "keywords"):
        tag = soup.find("meta", attrs={"name": re.compile(f"^{name}$", re.I)})
        if tag and tag.get("content", "").strip():
            out.append(f"{name}: " + tag["content"].strip())
    return "\n".join(out)


def as_json(text):
    m = re.search(r"\{.*\}", text or "", flags=re.S)
    if not m:
        return None
    try:
        return json.loads(re.sub(r",\s*\}", "}", m.group(0)))
    except ValueError:
        return None


def final_label(usage_type, diversity):
    """Ad platforms first, then mixed use, then the main use (PDF pp. 13-14: four final labels)."""
    if usage_type.lower().startswith("ad"):
        return "ad"
    if diversity.lower().startswith("mixed"):
        return "mixed"
    return {"productive": "productive", "leisure": "leisure"}[usage_type.lower()]


def lines(path):
    with open(path, encoding="utf8") as f:
        return [json.loads(x) for x in f if x.strip()]


def write(path, rows):
    with open(path, "w", encoding="utf8") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)


def prepare(sites, folder):
    seen, rows = set(), []
    for r in csv.DictReader(open(sites, encoding="utf8")):
        d = r["domain"].strip().lower()
        if d in seen:
            continue
        seen.add(d)
        try:
            with urllib.request.urlopen("https://" + d, timeout=20) as u:
                meta = metadata(u.read(2_000_000))
        except Exception:
            meta = ""
        rows.append({"id": d, "prompt": prompt("1_description_and_activities.txt", domain=d,
                     available_data=meta or "No additional metadata available.")})
    write(os.path.join(folder, "requests1.jsonl"), rows)


def first_answers(folder):
    for r in lines(os.path.join(folder, "answers1.jsonl")):
        a = as_json(r["answer"]) or {}
        yield r["id"], a.get("website_description") or ADULT, (a.get("top_activities") or [])[:5]


def second(folder):
    use, act = [], []
    for d, desc, acts in first_answers(folder):
        use.append({"id": d, "prompt": prompt("2_usage_type.txt", domain=d, website_description=desc)})
        act += [{"id": f"{d}|{i}", "prompt": prompt("4_activity_exposure.txt", domain=d, website_description=desc, activity=a)}
                for i, a in enumerate(acts)]
    write(os.path.join(folder, "requests2.jsonl"), use)
    write(os.path.join(folder, "requests4.jsonl"), act)


def table(folder, out):
    use = {r["id"]: as_json(r["answer"]) for r in lines(os.path.join(folder, "answers2.jsonl"))}
    exposed = {}
    for r in lines(os.path.join(folder, "answers4.jsonl")):
        a = as_json(r["answer"])
        if a:
            exposed.setdefault(r["id"].split("|")[0], []).append(str(a.get("is_exposed", "")).lower() == "yes")
    with open(out, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["domain", "label", "exposed_activities"])
        for d, desc, acts in first_answers(folder):
            u = use.get(d)
            label = final_label(u["usage_type"], u["usage_diversity"]) if u else ("leisure" if desc == ADULT else "")
            w.writerow([d, label, sum(exposed[d]) if d in exposed else (0 if desc == ADULT else "")])


if __name__ == "__main__":
    {"prepare": prepare, "second": second, "table": table}[sys.argv[1]](*sys.argv[2:])

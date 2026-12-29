"""Client reporting reads signed snapshots only. Never starts a website visit."""
from datetime import date, datetime, timezone

from fastapi import HTTPException

from . import governance, history, correspondence
from .compare import coverage


def point(key, report):
    rows = report.get("comparison", {}).get("rows", [])
    return dict(id=key, started=report["started_utc"], version=report.get("version", ""),
                gap=coverage(report["policy"]) != "extracted" or bool(report.get("partial")),
                alerts=sum(r["status"] == "潜在差异，需核实" for r in rows),
                hosts=len({r["host"] for r in report["third_party_attempts"]}),
                cookies=len(report["cookies"]))


def evidence(report):
    rows = {}
    for task in history.valid_tasks(report):
        if task == "coverage":
            rows[task] = dict(topic="政策覆盖", refs=[], citations=[])
        elif task.startswith("row:"):
            row = report["comparison"]["rows"][int(task.split(":")[1])]
            refs = ["R"+str(i+1) for i in row.get("requests", [])]
            refs.extend("C"+str(i+1) for i in row.get("cookies", []))
            rows[task] = dict(topic=row.get("topic", "未识别"), host=row.get("observed") if "requests" in row else "",
                              refs=refs, citations=row.get("citations", []), status=row["status"],
                              endpoint_role=row.get("endpoint_role"), coverage=row.get("coverage"))
            if row.get("match_type") == "domain":
                rows[task].update(match_type="domain", matched_host=row["matched_host"])
            if row.get("match_confidence"):
                rows[task].update(match_confidence=row["match_confidence"], provider=row.get("provider"))
            if row.get("init_requests"):
                rows[task]["init_requests"] = row["init_requests"]
            if row.get("event_requests"):
                rows[task]["event_requests"] = row["event_requests"]
                rows[task]["blocked"] = ["R"+str(i+1) for i in row["event_requests"]
                                         if report["third_party_attempts"][i].get("blocked_by_guard")]
        elif task.startswith("excerpt:"):
            item = report["overview"][int(task.split(":")[1])]
            rows[task] = dict(topic=item["topic"], refs=[], citations=[item])
    seen = {item["topic"] for item in rows.values()}
    for i, item in enumerate(report["policy"].get("excerpts", [])):
        topic = item["topic"]
        if topic not in seen and topic in {"跨境传输", "删除请求", "撤回同意", "共享", "第三方", "数据保留"}:
            rows[f"notice:{i}"] = dict(topic=topic, refs=[], citations=[item])
            seen.add(topic)
    for i, item in enumerate(report.get("pages", [])):
        if "report" not in item:
            continue
        for task, row in evidence(item["report"]).items():
            if not task.startswith("notice:"):
                rows[f"page:{i}:{task}"] = dict(row, page=item["path"], source=item["report"]["policy"].get("source"))
        if item["consistency"]["wording"] == "different":
            rows[f"page:{i}:wording"] = dict(topic="政策覆盖", page=item["path"], refs=[], citations=[],
                                                   source=item["report"]["policy"].get("source"))
    return rows


def portfolio(db, client):
    name = db.execute("SELECT name FROM clients WHERE id=?", (client,)).fetchone()
    if not name:
        raise HTTPException(404)
    sites, tasks, findings = [], [], []
    by_site = {}
    latest_rules = {}
    topics = []
    for key, title, url, status in db.execute("""SELECT id,name,url,status FROM projects JOIN grants
            ON project=id WHERE client=? ORDER BY name""", (client,)):
        site = dict(name=title, url=url, status=status, grant=governance.authorization(db, key)["state"], points=[])
        by_site[key] = site
        sites.append(site)
    for sid, project, title, url in db.execute("""SELECT snapshot,project,name,url FROM evidence_scope
            JOIN snapshots ON snapshot=id WHERE client=? ORDER BY started DESC,id DESC""", (client,)):
        site = by_site.get(project)
        saved = list(db.execute("""SELECT task,state,due_date,retest FROM remediation WHERE baseline=?
            ORDER BY task""", (sid,)))
        related = correspondence.delivery_topics(db, sid)
        reviews = history.latest_reviews(db, sid)
        if not related and not saved and not reviews and (not site or len(site["points"]) >= 8):
            continue
        report = history.read(db, sid)
        scope = report["engagement"]
        if (scope["project"], scope["client"], scope["url"]) != (project, client, url):
            raise HTTPException(409)
        topics.extend(dict(item, name=title, started=report["started_utc"]) for item in related)
        latest = site and not site["points"]
        if site and len(site["points"]) < 8:
            observation = point(sid, report)
            rules = tuple(report.get(k, {}).get("version") for k in ("services", "comparison"))
            if latest_rules.setdefault(project, rules) != rules:
                observation["different_rules"] = True
            site["points"].append(observation)
        if not latest and not saved and not reviews:
            continue
        rows = evidence(report)
        def entry(task):
            return dict(name=title, url=url, id=sid, started=report["started_utc"], key=task,
                        **{"source": report["policy"].get("source"), **rows[task]},
                        **({"review": reviews[task]} if task in reviews else {}))
        for task, state, due, retest in saved:
            tasks.append(dict(entry(task), state=state, due=due, retest=retest,
                              overdue=bool(due and state != "resolved" and due < date.today().isoformat())))
        if latest or reviews:
            tracked = {r[0] for r in saved}
            findings.extend(entry(k) for k in rows if k not in tracked and (latest or k in reviews))
    paired = [s["points"] for s in sites if s["status"] != "failed" and len(s["points"]) >= 2 and
              all(not x["gap"] and not x.get("different_rules") for x in s["points"][:2]) and
              s["points"][0]["version"] and s["points"][0]["version"] == s["points"][1]["version"]]
    return dict(name=name[0], generated=datetime.now(timezone.utc).isoformat(), sites=sites,
                tracked=len(tasks), resolved=sum(t["state"] == "resolved" for t in tasks),
                comparable=len(paired), current=sum(p[0]["alerts"] for p in paired),
                prior=sum(p[1]["alerts"] for p in paired), tasks=tasks, findings=findings, topics=topics)

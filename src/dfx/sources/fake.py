"""A small synthetic OpenAlex served through httpx.MockTransport.

It imitates the parts of the API the pipeline uses (filters, OR lists, cursor paging, sampling, grouped counts)
so the whole pipeline can run offline: in tests, in CI and with `dfx dryrun --fixture`.
The corpus has planted structure: papers with high `generality` attract citations from other subfields.
"""
from __future__ import annotations

import bisect
import json
import random
from collections import Counter, defaultdict
from typing import Any

import httpx

FIELDS = {26: ("Mathematics", 3), 31: ("Physics and Astronomy", 3), 17: ("Computer Science", 3),
          32: ("Psychology", 2), 27: ("Medicine", 4)}
DOMAINS = {2: "Social Sciences", 3: "Physical Sciences", 4: "Health Sciences"}


def _url(kind: str, ident: int | str) -> str:
    return f"https://openalex.org/{kind}{ident}"


class FakeOpenAlex:
    def __init__(self, seed: int = 7, n_works: int = 6000, n_authors: int = 900, years: tuple[int, int] = (2004, 2025)):
        rng = random.Random(seed)
        self.subfields = {f * 100 + k: f for f in FIELDS for k in (1, 2, 3)}
        self.sub_ids = sorted(self.subfields)
        self.requests = 0
        self.fail_next = 0            # answer the next k requests with HTTP 500
        self.exhaust_after: int | None = None  # after this many requests, answer 429 "budget exceeded"
        weights = [3 if self.subfields[s] in (26, 31) else 1 for s in self.sub_ids]
        author_home = {a: rng.choices(self.sub_ids, weights)[0] for a in range(1, n_authors + 1)}
        by_home: dict[int, list[int]] = defaultdict(list)
        for a, s in author_home.items():
            by_home[s].append(a)
        self.works: dict[int, dict[str, Any]] = {}
        by_sub: dict[int, list[int]] = defaultdict(list)
        by_field: dict[int, list[int]] = defaultdict(list)
        general: list[int] = []
        by_author: dict[int, list[int]] = defaultdict(list)
        dates = sorted(
            (rng.randint(years[0], years[1]), rng.randint(1, 12), rng.randint(1, 28)) for _ in range(n_works)
        )
        for wid, (y, m, d) in enumerate(dates, start=1):
            sub = rng.choices(self.sub_ids, weights)[0]
            field = self.subfields[sub]
            gen = rng.betavariate(1, 3)
            team = [rng.choice(by_home[sub]) if rng.random() < 0.8 else rng.randint(1, n_authors)
                    for _ in range(rng.randint(1, 4))]
            team = list(dict.fromkeys(team))
            s1 = rng.uniform(0.55, 1.0)
            topics = [(sub, s1)]
            if s1 < 0.9:
                other = [s for s in self.sub_ids if s != sub and (self.subfields[s] == field or rng.random() < 0.4)]
                topics.append((rng.choice(other), round((1 - s1) * 0.8, 3)))
            refs: set[int] = set()
            if wid > 30:
                for _ in range(rng.randint(4, 14)):
                    r = rng.random()
                    pool = by_sub[sub] if r < 0.6 else by_field[field] if r < 0.8 else general
                    if pool:
                        refs.add(pool[rng.randrange(bisect.bisect_left(pool, wid) or 1) % len(pool)])
                if rng.random() < 0.15:
                    own = [w for a in team for w in by_author[a]]
                    if own:
                        refs.add(rng.choice(own))
            refs.discard(wid)
            vocab = ([f"s{sub}w{rng.randint(0, 39)}" for _ in range(18)] + [f"f{field}w{rng.randint(0, 39)}" for _ in range(6)]
                     + [f"g{rng.randint(0, 59)}" for _ in range(6)])
            rng.shuffle(vocab)
            typ = rng.choices(["article", "review", "preprint", "dataset"], [86, 5, 5, 4])[0]
            self.works[wid] = {
                "id": wid, "year": y, "date": f"{y:04d}-{m:02d}-{d:02d}", "type": typ, "sub": sub, "field": field,
                "gen": gen, "authors": team, "topics": topics, "refs": sorted(refs), "words": vocab,
                "source": 999 if rng.random() < 0.05 else 1000 + self.sub_ids.index(sub), "cited_by": [],
            }
            by_sub[sub].append(wid)
            by_field[field].append(wid)
            if gen > 0.45:
                general.append(wid)
            for a in team:
                by_author[a].append(wid)
        for wid, w in self.works.items():
            for r in w["refs"]:
                self.works[r]["cited_by"].append(wid)

    # ------------------------------------------------------------------ JSON shapes
    def _topic_json(self, sub: int, score: float) -> dict[str, Any]:
        field = self.subfields[sub]
        dom = FIELDS[field][1]
        return {
            "id": _url("T", 10000 + self.sub_ids.index(sub)), "display_name": f"Topic {sub}", "score": score,
            "subfield": {"id": _url("subfields/", sub), "display_name": f"Subfield {sub}"},
            "field": {"id": _url("fields/", field), "display_name": FIELDS[field][0]},
            "domain": {"id": _url("domains/", dom), "display_name": DOMAINS[dom]},
        }

    def _work_json(self, w: dict[str, Any]) -> dict[str, Any]:
        inv: dict[str, list[int]] = defaultdict(list)
        for pos, word in enumerate(w["words"]):
            inv[word].append(pos)
        topics = [self._topic_json(s, sc) for s, sc in w["topics"]]
        n = len(w["authors"])
        return {
            "id": _url("W", w["id"]), "doi": f"https://doi.org/10.0000/fake.{w['id']}", "display_name": f"Paper {w['id']}",
            "publication_year": w["year"], "publication_date": w["date"], "type": w["type"], "language": "en",
            "cited_by_count": len(w["cited_by"]),
            "primary_location": {"source": {"id": _url("S", w["source"]), "display_name": f"Journal {w['source']}"}},
            "authorships": [
                {"author_position": "first" if i == 0 else "last" if i == n - 1 else "middle",
                 "author": {"id": _url("A", a), "display_name": f"Author {a}"},
                 "institutions": [{"id": _url("I", 1 + a % 40)}]}
                for i, a in enumerate(w["authors"])
            ],
            "primary_topic": topics[0], "topics": topics,
            "referenced_works": [_url("W", r) for r in w["refs"]],
            "abstract_inverted_index": dict(inv),
        }

    # ------------------------------------------------------------------ filtering
    @staticmethod
    def _tail(value: str) -> int:
        return int(value.rstrip("/").rsplit("/", 1)[-1].lstrip("WASITFPCD"))

    @staticmethod
    def _num(value: str, x: int) -> bool:
        if value.startswith(">"):
            return x > int(value[1:])
        if value.startswith("<"):
            return x < int(value[1:])
        if "-" in value:
            lo, hi = value.split("-")
            return int(lo) <= x <= int(hi)
        return x == int(value)

    def _match(self, w: dict[str, Any], key: str, value: str) -> bool:
        if key == "primary_topic.field.id":
            return w["field"] == self._tail(value)
        if key == "primary_topic.subfield.id":
            return w["sub"] == self._tail(value)
        if key == "publication_year":
            return self._num(value, w["year"])
        if key == "cited_by_count":
            return self._num(value, len(w["cited_by"]))
        if key == "type":
            return w["type"] in value.split("|")
        if key == "has_abstract":
            return value == "true"
        if key == "cites":
            return bool({self._tail(v) for v in value.split("|")} & set(w["refs"]))
        if key in ("openalex", "ids.openalex", "openalex_id"):
            return w["id"] in {self._tail(v) for v in value.split("|")}
        if key in ("author.id", "authorships.author.id"):
            return bool({self._tail(v) for v in value.split("|")} & set(w["authors"]))
        raise KeyError(key)

    # ------------------------------------------------------------------ transport
    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests += 1
        if self.fail_next > 0:
            self.fail_next -= 1
            return httpx.Response(500, text="temporary server error")
        if self.exhaust_after is not None and self.requests > self.exhaust_after:
            return httpx.Response(429, json={"error": "You have exceeded your daily budget of API credits."})
        q = dict(request.url.params)
        path = request.url.path.rstrip("/")
        per_page = int(q.get("per_page") or q.get("per-page") or 25)
        if per_page > 200:
            return httpx.Response(400, json={"error": "per_page too large"})
        if path == "/subfields":
            rows = [
                {"id": _url("subfields/", s), "display_name": f"Subfield {s}",
                 "field": {"id": _url("fields/", f), "display_name": FIELDS[f][0]},
                 "domain": {"id": _url("domains/", FIELDS[f][1]), "display_name": DOMAINS[FIELDS[f][1]]}}
                for s, f in sorted(self.subfields.items())
            ]
            return self._page(rows, q, per_page)
        if path.startswith("/works/"):
            w = self.works.get(self._tail(path))
            return httpx.Response(200, json=self._work_json(w)) if w else httpx.Response(404, json={"error": "not found"})
        if path != "/works":
            return httpx.Response(404, json={"error": "unknown endpoint"})
        try:
            matched = [w for w in self.works.values() if all(
                self._match(w, *cond.split(":", 1)) for cond in (q.get("filter") or "").split(",") if cond)]
        except (KeyError, ValueError) as exc:
            return httpx.Response(400, json={"error": f"Invalid query parameter: {exc}"})
        if "group_by" in q:
            if q["group_by"] != "primary_topic.subfield.id":
                return httpx.Response(400, json={"error": "unsupported group_by"})
            counts = Counter(w["sub"] for w in matched)
            groups = [{"key": _url("subfields/", s), "key_display_name": f"Subfield {s}", "count": c}
                      for s, c in counts.most_common()]
            return self._page(groups, q, per_page, name="group_by")
        if "sample" in q:
            pool = sorted(matched, key=lambda w: w["id"])
            random.Random(int(q.get("seed") or 0)).shuffle(pool)
            matched = pool[: int(q["sample"])]
        else:
            matched.sort(key=lambda w: w["id"])
        return self._page([self._work_json(w) for w in self._slice(matched, q, per_page)], q, per_page,
                          total=len(matched), presliced=True)

    @staticmethod
    def _offset(q: dict[str, str], per_page: int) -> int:
        if q.get("cursor") not in (None, "*"):
            return int(q["cursor"])
        return (int(q.get("page") or 1) - 1) * per_page

    def _slice(self, rows: list[Any], q: dict[str, str], per_page: int) -> list[Any]:
        start = self._offset(q, per_page)
        return rows[start:start + per_page]

    def _page(self, rows: list[Any], q: dict[str, str], per_page: int, name: str = "results",
              total: int | None = None, presliced: bool = False) -> httpx.Response:
        start = self._offset(q, per_page)
        total = len(rows) if total is None else total
        chunk = rows if presliced else rows[start:start + per_page]
        nxt = str(start + per_page) if "cursor" in q and start + per_page < total else None
        meta = {"count": total, "per_page": per_page, "next_cursor": nxt, "cost_usd": 0.0001}
        return httpx.Response(200, content=json.dumps({"meta": meta, name: chunk}).encode(),
                              headers={"content-type": "application/json"})

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handler)

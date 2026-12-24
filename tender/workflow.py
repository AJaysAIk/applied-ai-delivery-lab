"""Offline tender-evidence workflow. All access roles and records are simulated."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from datetime import date
import math
import re


def tokens(text: str) -> list[str]:
    return re.findall(r'[a-z0-9]+', text.lower())


@dataclass(frozen=True)
class Document:
    key: str
    version: int
    title: str
    text: str
    tags: tuple[str, ...]
    groups: tuple[str, ...] = ('bids',)
    approved: bool = True
    expires: str = '2027-12-31'


@dataclass(frozen=True)
class Requirement:
    key: str
    question: str
    tag: str
    mandatory: bool
    weight: int
    deadline: str


@dataclass(frozen=True)
class Draft:
    requirement: Requirement
    author: str
    group: str
    source_key: str | None
    source_version: int | None
    quote: str
    status: str
    reviewer: str | None = None


class EvidenceWorkflow:
    def __init__(self, documents: list[Document]):
        self.documents = {}
        self.audit = []
        self.approvals = []
        for doc in documents:
            self.put(doc)

    def put(self, doc: Document):
        if not doc.key or doc.version < 1 or not doc.text.strip():
            raise ValueError('Document identity, version and text required')
        date.fromisoformat(doc.expires)
        old = self.documents.get(doc.key)
        if old and doc.version <= old.version:
            raise ValueError('Replacement must advance the document version')
        self.documents[doc.key] = doc
        self.audit.append(('document_version', doc.key, doc.version))

    @staticmethod
    def eligible(doc: Document, req: Requirement, group: str, today: str):
        return (doc.approved and group in doc.groups and req.tag in doc.tags
                and date.fromisoformat(doc.expires) >= max(date.fromisoformat(today),
                                                         date.fromisoformat(req.deadline)))

    def retrieve(self, req: Requirement, group: str, today: str):
        if not 0 <= req.weight <= 100 or not req.question.strip():
            raise ValueError('Invalid requirement')
        if date.fromisoformat(today) > date.fromisoformat(req.deadline):
            raise ValueError('Tender deadline passed')
        docs = [d for d in self.documents.values() if self.eligible(d, req, group, today)]
        query = set(tokens(req.question))
        # Local lexical TF/IDF. No embeddings or live language model is implied.
        counts = [Counter(tokens(d.title+' '+d.text)) for d in docs]
        def score(i):
            count = counts[i]
            return sum((1+math.log(count[t])) * (1+math.log((len(docs)+1) /
                         (1+sum(t in c for c in counts)))) for t in query if count[t])
        ranked = sorted(((score(i),d) for i,d in enumerate(docs)),key=lambda x:(-x[0],x[1].key))
        return [d for score_value,d in ranked if score_value>0]

    def draft(self, req: Requirement, author: str, group: str, today: str):
        if not author.strip(): raise ValueError('Author required')
        matches = self.retrieve(req,group,today)
        source = matches[0] if matches else None
        draft = Draft(req,author,group,source.key if source else None,
                      source.version if source else None,source.text if source else '',
                      'review_required' if source else 'evidence_missing')
        self.audit.append(('draft',req.key,draft.status))
        return draft

    def current_evidence(self, draft: Draft, today: str):
        if not draft.source_key: raise ValueError('Missing evidence')
        doc=self.documents.get(draft.source_key)
        if (not doc or doc.version!=draft.source_version or doc.text!=draft.quote
                or not self.eligible(doc,draft.requirement,draft.group,today)):
            raise ValueError('Evidence changed, expired or unavailable')
        if date.fromisoformat(today)>date.fromisoformat(draft.requirement.deadline):
            raise ValueError('Tender deadline passed')
        return doc

    def approve(self, draft: Draft, reviewer: str, today: str):
        if not reviewer.strip() or reviewer==draft.author:
            raise ValueError('Independent named reviewer required')
        if draft.status!='review_required': raise ValueError('Draft is not reviewable')
        self.current_evidence(draft,today)
        self.audit.append(('approved',draft.requirement.key,reviewer))
        approved=replace(draft,status='approved',reviewer=reviewer)
        self.approvals.append(approved)
        return approved

    def export(self, drafts: tuple[Draft, ...], today: str, *,
               requirements: tuple[Requirement, ...], allow_partial=False):
        if not drafts: raise ValueError('Empty response pack')
        expected={r.key:r for r in requirements}
        if len(expected)!=len(requirements): raise ValueError('Duplicate source requirement')
        if len({d.requirement.key for d in drafts})!=len(drafts):
            raise ValueError('Duplicate requirement')
        present={d.requirement.key for d in drafts}
        missing=sorted(r.key for r in requirements if r.mandatory and r.key not in present)
        if missing and not allow_partial:
            raise ValueError('Mandatory requirements omitted')
        for d in drafts:
            if d.requirement!=expected.get(d.requirement.key):
                raise ValueError('Requirement changed or unknown')
            if d.status!='approved' or not d.reviewer or d.reviewer==d.author:
                raise ValueError('Every response needs independent review')
            if d not in self.approvals: raise ValueError('No recorded approval')
            self.current_evidence(d,today)
        self.audit.append(('export',len(drafts),today))
        return {'notice':'FICTIONAL PORTFOLIO PACK — NOT FOR SUBMISSION',
                'items':[{'requirement':d.requirement.key,'source':d.source_key,
                          'version':d.source_version,'quote':d.quote,
                          'reviewer':d.reviewer} for d in drafts],
                'partial':bool(missing),'missing_mandatory':missing,
                'scope':'Evidence snippets, not a complete bid or certification claim'}


def example():
    docs=[Document('quality',1,'Fictional quality policy',
                   'Our fictional quality process records stock checks and escalates damaged items.',('quality',)),
          Document('training',1,'Fictional training policy',
                   'Staff receive induction and refresher training with recorded attendance.',('training',)),
          Document('old-cert',1,'Expired fictional certificate',
                   'The fictional certificate ended in 2025.',('certificate',),expires='2025-12-31'),
          Document('finance',1,'Private fictional finance note','Private pricing assumptions.',('pricing',),groups=('finance',))]
    reqs=[Requirement('Q1','Explain quality checks and escalation.','quality',True,40,'2027-02-01'),
          Requirement('Q2','Describe staff training and induction.','training',True,30,'2027-02-01'),
          Requirement('Q3','Provide current certificate evidence.','certificate',True,30,'2027-02-01')]
    return EvidenceWorkflow(docs),reqs

from dataclasses import replace
import unittest
from tender.workflow import Document, EvidenceWorkflow, example, tokens

TODAY='2027-01-15'


class WorkflowTests(unittest.TestCase):
    def setUp(self): self.w,self.reqs=example()
    def draft(self): return self.w.draft(self.reqs[0],'author','bids',TODAY)
    def export(self,drafts): return self.w.export(drafts,TODAY,requirements=(self.reqs[0],))
    def test_tokenisation(self): self.assertEqual(tokens('Quality: CHECKS!'),['quality','checks'])
    def test_retrieval(self): self.assertEqual(self.draft().source_key,'quality')
    def test_expired_not_retrieved(self):
        self.assertEqual(self.w.draft(self.reqs[2],'author','bids',TODAY).status,'evidence_missing')
    def test_private_not_retrieved(self):
        r=replace(self.reqs[0],tag='pricing',question='Private pricing assumptions')
        self.assertFalse(self.w.retrieve(r,'bids',TODAY))
    def test_unapproved_not_retrieved(self):
        self.w.put(replace(self.w.documents['quality'],version=2,approved=False))
        self.assertEqual(self.draft().status,'evidence_missing')
    def test_expiry_before_deadline(self):
        self.w.put(replace(self.w.documents['quality'],version=2,expires='2027-01-20'))
        self.assertFalse(self.w.retrieve(self.reqs[0],'bids',TODAY))
    def test_deadline_passed(self):
        with self.assertRaises(ValueError): self.w.retrieve(self.reqs[0],'bids','2027-02-02')
    def test_unreviewed_export_blocked(self):
        with self.assertRaises(ValueError): self.export((self.draft(),))
    def test_self_approval_blocked(self):
        with self.assertRaises(ValueError): self.w.approve(self.draft(),'author',TODAY)
    def test_missing_reviewer_blocked(self):
        with self.assertRaises(ValueError): self.w.approve(self.draft(),' ',TODAY)
    def test_independent_review_exports(self):
        d=self.w.approve(self.draft(),'reviewer',TODAY)
        self.assertEqual(self.export((d,))['items'][0]['version'],1)
    def test_missing_evidence_approval_blocked(self):
        d=self.w.draft(self.reqs[2],'author','bids',TODAY)
        with self.assertRaises(ValueError): self.w.approve(d,'reviewer',TODAY)
    def test_source_change_invalidates_approval(self):
        d=self.w.approve(self.draft(),'reviewer',TODAY)
        self.w.put(replace(self.w.documents['quality'],version=2,text='Changed text'))
        with self.assertRaises(ValueError): self.export((d,))
    def test_withdrawn_source_invalidates_approval(self):
        d=self.w.approve(self.draft(),'reviewer',TODAY)
        self.w.put(replace(self.w.documents['quality'],version=2,approved=False))
        with self.assertRaises(ValueError): self.export((d,))
    def test_modified_quote_blocked(self):
        d=replace(self.draft(),quote='We hold an invented certification')
        with self.assertRaises(ValueError): self.w.approve(d,'reviewer',TODAY)
    def test_old_version_rejected(self):
        with self.assertRaises(ValueError): self.w.put(self.w.documents['quality'])
    def test_empty_document_rejected(self):
        with self.assertRaises(ValueError): EvidenceWorkflow([Document('empty',1,'Empty','',('quality',))])
    def test_empty_pack_rejected(self):
        with self.assertRaises(ValueError): self.export(())
    def test_duplicate_requirements_blocked(self):
        d=self.w.approve(self.draft(),'reviewer',TODAY)
        with self.assertRaises(ValueError): self.export((d,d))
    def test_audit_records_decisions(self):
        d=self.w.approve(self.draft(),'reviewer',TODAY);self.export((d,))
        self.assertEqual([x[0] for x in self.w.audit][-3:],['draft','approved','export'])
    def test_omitted_mandatory_item_blocked(self):
        d=self.w.approve(self.draft(),'reviewer',TODAY)
        with self.assertRaises(ValueError): self.w.export((d,),TODAY,requirements=tuple(self.reqs))
    def test_partial_export_explicitly_labelled(self):
        d=self.w.approve(self.draft(),'reviewer',TODAY)
        pack=self.w.export((d,),TODAY,requirements=tuple(self.reqs),allow_partial=True)
        self.assertTrue(pack['partial']);self.assertEqual(pack['missing_mandatory'],['Q2','Q3'])
    def test_forged_approval_blocked(self):
        d=replace(self.draft(),status='approved',reviewer='not-recorded')
        with self.assertRaises(ValueError): self.export((d,))


if __name__=='__main__': unittest.main()

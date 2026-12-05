import unittest, tempfile, copy
from blockchain import Ledger, digest

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.ledger=Ledger(self.tmp.name)
        self.packet=self.ledger.issue(dict(student='Demo Student',degree='BSc IT',institution='Demo University',graduation_date='2027-04-30'))
    def test_valid(self): self.assertEqual(self.ledger.verify(self.packet),'Valid')
    def test_modified(self):
        self.packet['credential']['degree']='PhD'; self.assertNotEqual(self.ledger.verify(self.packet),'Valid')
    def test_fake_signature(self):
        self.packet['signature']='00'*64; self.assertNotEqual(self.ledger.verify(self.packet),'Valid')
    def test_revoked(self):
        self.ledger.revoke(self.packet['credential']['id']); self.assertEqual(self.ledger.verify(self.packet),'Revoked')
    def test_duplicate_revocation(self):
        self.ledger.revoke(self.packet['credential']['id'])
        with self.assertRaises(ValueError): self.ledger.revoke(self.packet['credential']['id'])
    def test_tampered_block(self):
        b=self.ledger.chain[1]; b['event']['credential_hash']='fake'; b['hash']=digest({k:v for k,v in b.items() if k!='hash'}); self.assertFalse(self.ledger.validate())
    def test_persistence(self): self.assertEqual(Ledger(self.tmp.name).verify(self.packet),'Valid')
    def test_empty_fields(self):
        with self.assertRaises(ValueError): self.ledger.issue(dict(student='',degree='BSc',institution='Demo',graduation_date='2027-04-30'))
    def test_unknown_revocation(self):
        with self.assertRaises(ValueError): self.ledger.revoke('missing')
    def test_privacy(self): self.assertNotIn('Demo Student',self.ledger.chainfile.read_text())
if __name__=='__main__': unittest.main()

import json, hashlib, uuid, time
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature

def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()

def digest(data):
    return hashlib.sha256(canonical(data)).hexdigest()

FIELDS = ('student','degree','institution','graduation_date')

class Ledger:
    def __init__(self, directory='data'):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.keyfile = self.directory / 'issuer.key'
        self.chainfile = self.directory / 'chain.json'
        if self.chainfile.exists() and not self.keyfile.exists():
            raise RuntimeError('Issuer key missing; restore it before starting.')
        if not self.keyfile.exists():
            key = Ed25519PrivateKey.generate()
            self.keyfile.write_bytes(key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()))
        self.key = Ed25519PrivateKey.from_private_bytes(self.keyfile.read_bytes())
        self.public = self.key.public_key()
        self.chain = json.loads(self.chainfile.read_text()) if self.chainfile.exists() else []
        if not self.chain:
            self._append({'type':'genesis'})

    def _append(self, event):
        block = {'index':len(self.chain),'timestamp':time.time_ns(),'previous_hash':self.chain[-1]['hash'] if self.chain else '0'*64,'event':event}
        block['signature'] = self.key.sign(canonical(block)).hex()
        block['hash'] = digest(block)
        self.chain.append(block)
        tmp = self.chainfile.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.chain, indent=2))
        tmp.replace(self.chainfile)
        return block

    def validate(self):
        try:
            if not self.chain: return False
            previous = '0'*64
            issued, revoked = set(), set()
            for i,b in enumerate(self.chain):
                unsigned = {k:v for k,v in b.items() if k not in ('hash','signature')}
                if b['index'] != i or b['previous_hash'] != previous or digest({k:v for k,v in b.items() if k!='hash'}) != b['hash']: return False
                self.public.verify(bytes.fromhex(b['signature']),canonical(unsigned))
                event = b['event']; kind = event['type']
                if i == 0:
                    if kind != 'genesis': return False
                elif kind == 'issue':
                    if event['id'] in issued: return False
                    issued.add(event['id'])
                elif kind == 'revoke':
                    if event['id'] not in issued or event['id'] in revoked: return False
                    revoked.add(event['id'])
                else: return False
                previous = b['hash']
            return True
        except (KeyError, ValueError, TypeError, InvalidSignature): return False

    def issue(self, fields):
        if not self.validate(): raise ValueError('Invalid blockchain')
        data = {k:str(fields[k]).strip() for k in FIELDS}
        if not all(data.values()): raise ValueError('All fields required')
        from datetime import date
        date.fromisoformat(data['graduation_date'])
        data.update(id=str(uuid.uuid4()), nonce=uuid.uuid4().hex)
        fingerprint = digest(data)
        self._append({'type':'issue','id':data['id'],'credential_hash':fingerprint})
        return {'credential':data,'signature':self.key.sign(canonical(data)).hex()}

    def verify(self, packet):
        if not self.validate(): return 'Invalid blockchain'
        try:
            data = packet['credential']
            self.public.verify(bytes.fromhex(packet['signature']),canonical(data))
            events = [b['event'] for b in self.chain if b['event'].get('id') == data['id']]
            if not any(e['type']=='issue' and e['credential_hash']==digest(data) for e in events): return 'Not registered'
            if any(e['type']=='revoke' for e in events): return 'Revoked'
            return 'Valid'
        except (KeyError,ValueError,TypeError,InvalidSignature): return 'Invalid credential or signature'

    def revoke(self, credential_id):
        if not self.validate(): raise ValueError('Invalid blockchain')
        events = [b['event']['type'] for b in self.chain if b['event'].get('id')==credential_id]
        if 'issue' not in events or 'revoke' in events: raise ValueError('Unknown or already revoked credential')
        self._append({'type':'revoke','id':credential_id})

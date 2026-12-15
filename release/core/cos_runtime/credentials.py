"""Encrypted local vault and Valkey-backed one-use leases.
The operator supplies a passphrase via a trusted local terminal. Agents never receive secrets.
The same OS user can bypass local process restrictions; not an enterprise security boundary.
"""
import base64, datetime as dt, hashlib, os, re, secrets, time, uuid, json
from pathlib import Path
from urllib.parse import urlsplit
from .util import require, canonical, read_json, write_json, private_dir, mutex
from .capabilities import check


def origin(value):
    u=urlsplit(value)
    require(u.scheme=='https' and u.hostname and not u.username and not u.password and u.path in ('','/') and not u.query and not u.fragment,'Use an HTTPS origin only (no embedded credentials)')
    require(u.port in (None,443) and re.fullmatch(r'[a-zA-Z0-9.-]+',u.hostname) and '.' in u.hostname,'Invalid HTTPS origin')
    return 'https://'+u.hostname.lower()


def encode(b):return base64.b64encode(b).decode('ascii')
def decode(s):return base64.b64decode(s,validate=True)

def key(passphrase,salt):
    require(isinstance(passphrase,str) and len(passphrase)>=12,'Vault passphrase must be at least 12 characters')
    return hashlib.scrypt(passphrase.encode(),salt=salt,n=2**15,r=8,p=1,dklen=32,maxmem=96*1024*1024)

def seal(k,value,aad):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce=secrets.token_bytes(12)
    return {'nonce':encode(nonce),'ciphertext':encode(AESGCM(k).encrypt(nonce,canonical(value),canonical(aad)))}

def unseal(k,value,aad):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    try:return json.loads(AESGCM(k).decrypt(decode(value['nonce']),decode(value['ciphertext']),canonical(aad)))
    except Exception:raise ValueError('Vault locked or encrypted record failed authentication') from None

class Vault:
    def __init__(self,root):self.root=Path(root); self.path=self.root/'data/credentials/vault.json'
    def initialise(self,passphrase):
        with mutex(self.root,'credential.lock'):
            require(not self.path.exists(),'Vault already exists; no overwrite permitted')
            salt=secrets.token_bytes(16); k=key(passphrase,salt)
            write_json(self.path,{'schema':1,'kdf':'scrypt-n32768-r8-p1','salt':encode(salt),'check':seal(k,{'valid':True},'cos-vault-check-v1'),'records':{}})
    def load(self):
        v=read_json(self.path);require(v and v.get('schema')==1 and v.get('kdf')=='scrypt-n32768-r8-p1','Vault not initialised or incompatible');return v
    def unlock(self,passphrase):
        v=self.load(); k=key(passphrase,decode(v['salt'])); require(unseal(k,v['check'],'cos-vault-check-v1')=={'valid':True},'Vault check failed');return v,k
    def list(self):
        v=self.load();return [dict(r['metadata']) for r in v['records'].values()]
    def put(self,passphrase,provider,destination,kind,secret,account=''):
        require(re.fullmatch(r'[a-z][a-z0-9-]{0,63}',provider) and kind in ('password','api-token','refresh-token','browser-session'),'Invalid credential type/provider')
        require(isinstance(secret,str) and 0<len(secret)<=65536,'Invalid credential size')
        require(len(account)<=160 and all(ord(c)>=32 for c in account),'Invalid account label')
        with mutex(self.root,'credential.lock'):
            v,k=self.unlock(passphrase); rid=uuid.uuid4().hex
            metadata={'id':rid,'provider':provider,'origin':origin(destination),'kind':kind,'account':account,'status':'active','created':dt.datetime.now(dt.timezone.utc).isoformat()}
            v['records'][rid]={'metadata':metadata,'sealed':seal(k,{'secret':secret},metadata)};write_json(self.path,v);return metadata
    def revoke(self,passphrase,rid):
        with mutex(self.root,'credential.lock'):
            v,k=self.unlock(passphrase);require(rid in v['records'],'Unknown credential')
            r=v['records'][rid];secret=unseal(k,r['sealed'],r['metadata']);r['metadata']['status']='revoked';r['sealed']=seal(k,secret,r['metadata']);write_json(self.path,v);return {'id':rid,'status':'revoked','provider_revocation_required':True}
    def issue(self,passphrase,rid,destination,purpose,cache,ttl=120):
        check(self.root,'credentials')
        require(type(ttl) is int and 1<=ttl<=300,'Session TTL must be between 1 and 300 seconds')
        require(re.fullmatch(r'[a-z][a-z0-9.-]{0,79}',purpose),'Invalid purpose')
        with mutex(self.root,'credential.lock'):
            v,k=self.unlock(passphrase);r=v['records'].get(rid);require(r and r['metadata']['status']=='active','Credential missing or revoked')
            require(origin(destination)==r['metadata']['origin'],'Credential destination mismatch')
            # Valkey receives an encrypted lease carrying a reference, not the secret itself.
            lease=uuid.uuid4().hex; header={'lease':lease,'origin':origin(destination),'purpose':purpose,'expiry':int(time.time())+ttl}
            sealed=seal(k,{'credential_id':rid},header)
            cache.setex(lease,ttl,canonical({'header':header,'sealed':sealed}));return header
    def consume_for_connector(self,passphrase,lease,destination,purpose,cache,consumer):
        """Internal connector API only. Never exposed through CLI/MCP. Callback must not return raw credentials."""
        check(self.root,'credentials')
        require(re.fullmatch(r'[a-f0-9]{32}',lease),'Invalid lease ID')
        with mutex(self.root,'credential.lock'):
            v,k=self.unlock(passphrase); raw=cache.getdel(lease);require(raw,'Credential lease missing, expired or already used')
            value=json.loads(raw);h=value['header'];require(h['lease']==lease and h['origin']==origin(destination) and h['purpose']==purpose and h['expiry']>int(time.time()),'Lease scope/expiry mismatch')
            rid=unseal(k,value['sealed'],h)['credential_id'];r=v['records'].get(rid);require(r and r['metadata']['status']=='active' and r['metadata']['origin']==h['origin'],'Credential revoked or scope changed')
            secret=unseal(k,r['sealed'],r['metadata'])['secret']
            consumer(secret) # trusted, fixed connector code only; never propagate return value
            return {'consumed':True,'lease':lease}

class ValkeyCache:
    def __init__(self,controller):self.controller=controller
    def setex(self,lease,ttl,data):
        require(self.controller.valkey(['SETEX','cos:lease:'+lease,str(ttl)],data).strip()==b'OK','Valkey lease write failed')
    def getdel(self,lease):return self.controller.valkey(['GETDEL','cos:lease:'+lease]).strip() or None
    def delete(self,lease):self.controller.valkey(['DEL','cos:lease:'+lease])

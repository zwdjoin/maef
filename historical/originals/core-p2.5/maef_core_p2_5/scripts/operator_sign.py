#!/usr/bin/env python3
"""OFFLINE operator-only utility. Never provide signing private key to Agent workspace.

keygen prints a public trust entry; operator must install that in an external
trust-store after validating identity and custody. Signing key never enters Git.
"""
import argparse,base64,json,sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from maef.governance import make_signature

def main():
    p=argparse.ArgumentParser()
    s=p.add_subparsers(dest='op',required=True)
    a=s.add_parser('keygen');a.add_argument('--private-key',required=True);a.add_argument('--key-id',required=True)
    a=s.add_parser('sign');a.add_argument('--private-key',required=True);a.add_argument('--key-id',required=True);a.add_argument('--payload',required=True);a.add_argument('--output',required=True)
    args=p.parse_args()
    if args.op=='keygen':
        target=Path(args.private_key)
        if target.exists():raise SystemExit('key path already exists')
        target.parent.mkdir(parents=True,exist_ok=True)
        key=Ed25519PrivateKey.generate()
        target.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
        target.chmod(0o600)
        pub=key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
        print(json.dumps({'key_id':args.key_id,'public_key':base64.b64encode(pub).decode()},indent=2))
    else:
        path=Path(args.payload)
        payload=json.loads(path.read_text()) if path.suffix=='.json' else yaml.safe_load(path.read_text())
        out=Path(args.output)
        if out.exists():raise SystemExit('signature output already exists')
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(make_signature(payload,args.private_key,args.key_id),indent=2)+'\n')
        print(out)
if __name__=='__main__':main()

"""Serve the casebook over HTTPS on one private Wi-Fi address; keep inference on loopback."""
import argparse
import ipaddress
import os
from pathlib import Path
import shutil
import ssl
import subprocess
import sys
import tempfile
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import Handler
import ledger


def wifi_ip(value):
    ip = ipaddress.IPv4Address(value)
    if not any(ip in ipaddress.ip_network(net) for net in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")):
        raise ValueError("Choose the laptop's private Wi-Fi IPv4 address.")
    return str(ip)


def certificates(address):
    folder = ROOT/"local"/"phone"/address
    if not folder.is_dir():
        binary = shutil.which("openssl")
        if not binary:
            git_openssl = Path(os.environ.get("ProgramFiles","C:/Program Files"))/"Git/usr/bin/openssl.exe"
            if not git_openssl.is_file():
                raise SystemExit("Install OpenSSL or Git for Windows to prepare the local certificate.")
            binary = str(git_openssl)
        folder.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
            work = Path(tmp)
            ready = work/"ready"
            ready.mkdir()
            def openssl(*args):
                subprocess.run([binary,*args],cwd=work,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            openssl("req","-x509","-newkey","ec","-pkeyopt","ec_paramgen_curve:P-256","-nodes",
                    "-keyout","issuer.key","-out","issuer.pem","-days","365","-sha256","-subj","/CN=SandhiTrack local demo",
                    "-addext","basicConstraints=critical,CA:TRUE,pathlen:0","-addext","keyUsage=critical,keyCertSign,cRLSign")
            openssl("req","-new","-newkey","ec","-pkeyopt","ec_paramgen_curve:P-256","-nodes",
                    "-keyout","ready/server.key","-out","server.csr","-subj",f"/CN={address}")
            (work/"extensions").write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
                                          f"extendedKeyUsage=serverAuth\nsubjectAltName=IP:{address}\n")
            openssl("x509","-req","-in","server.csr","-CA","issuer.pem","-CAkey","issuer.key","-CAcreateserial",
                    "-out","ready/server.pem","-days","180","-sha256","-extfile","extensions")
            openssl("x509","-in","issuer.pem","-outform","DER","-out","ready/SandhiTrack-demo.cer")
            ready.rename(folder)
    return folder


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--address",required=True,type=wifi_ip,help="Laptop Wi-Fi IPv4 address")
    parser.add_argument("--port",type=int,default=8743)
    args=parser.parse_args()
    folder=certificates(args.address)
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(folder/"server.pem",folder/"server.key")
    ledger.initialize()
    with ThreadingHTTPServer((args.address,args.port),Handler) as server:
        server.socket=context.wrap_socket(server.socket,server_side=True)
        print(f"Phone URL: https://{args.address}:{server.server_port}/",flush=True)
        print(f"Public certificate for your own demo phones: {folder/'SandhiTrack-demo.cer'}",flush=True)
        server.serve_forever()


if __name__=="__main__":
    main()

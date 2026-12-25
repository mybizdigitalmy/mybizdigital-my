"""Operator-only staging test. Run with python3 ~/mbd-020e-v2.zip in Cloud Shell.
No secret files, automatic sends, retries, deployments or list modifications.
"""
from datetime import datetime, timezone
import os
import select
import termios
import tty
import http.client
import json
import re
import subprocess
import sys
from urllib.parse import quote

PROJECT = "mybizdigital-staging"
REGION = "asia-southeast1"
SERVICE = "mbd-newsletter-020d"
REVISION = SERVICE + "-00001-p9b"
HOST = SERVICE + "-421680894014.asia-southeast1.run.app"
ORIGIN = "https://mybizdigital-staging.web.app"
BREVO = "api.brevo.com"
DB = "firestore.googleapis.com"
DOCS = f"/v1/projects/{PROJECT}/databases/(default)/documents/mbdOperatorTests"
ONCE = "phase1-020e-v1"
CONTACTS = "/v3/contacts/"
LIST = CONTACTS + "lists/4"

def check(condition, explanation):
    if not condition:
        raise SystemExit("STOP: " + explanation)

def masked(prompt, limit):
    """Show progress without echoing the value. Fail closed outside a terminal."""
    fd=sys.stdin.fileno()
    old=termios.tcgetattr(fd)
    value=bytearray()
    try:
        tty.setcbreak(fd)
        def redraw():
            count=len(value)
            print(f"\r{prompt} [{'•'*min(count,8)}] {count} chars            ",end="",flush=True)
        redraw()
        while True:
            ch=os.read(fd,1)
            if not ch or ch in (b"\x04",b"\x03"):
                raise KeyboardInterrupt
            if ch in (b"\r",b"\n"):
                if value:
                    return value.decode("ascii")
                print("\nNo input received. Type or paste again.")
            elif ch in (b"\x08",b"\x7f"):
                del value[-1:]
            elif ch==b"\x15":
                value.clear()
            elif 32 <= ch[0] <= 126:
                check(len(value)<limit,"Input too long. Cancelled before sending.")
                value.extend(ch)
                if len(value)>8 and len(value)%64 and select.select([fd],[],[],0)[0]:
                    continue
            else:
                raise SystemExit("Unsupported input. Cancelled before sending.")
            redraw()
    finally:
        termios.tcsetattr(fd,termios.TCSAFLUSH,old)
        print(flush=True)


def gcloud(*args):
    return subprocess.check_output(["gcloud", *args, "--quiet", "--project="+PROJECT,
        "--verbosity=error"], stderr=subprocess.DEVNULL, timeout=60).decode().strip()

def secret(name):
    check(name in ("BREVO_KEY","RECIPIENT"),"Unexpected secret")
    version="2" if name=="RECIPIENT" else "1"
    # gcloud outputs raw version bytes to stdout. Never print or log.
    v = subprocess.check_output(["gcloud","secrets","versions","access",version,
        "--secret=MBD_STAGING_"+name,"--project="+PROJECT,"--quiet","--verbosity=error"],
        stderr=subprocess.DEVNULL, timeout=60).decode()
    check(v and v==v.strip() and v.isascii() and v.isprintable(),"Invalid secret format for "+name)
    return v

def request(host, path, headers, payload=None):
    check(host in (HOST, BREVO, DB), "Invalid host")
    body = None if payload is None else json.dumps(payload).encode()
    if host == HOST:
        body = b""
    elif host == BREVO and body is not None:
        check(path==CONTACTS+"doubleOptinConfirmation" and payload["includeListIds"]==[4]
              and payload["templateId"]==5,"Invalid DOI destination")
    conn = http.client.HTTPSConnection(host,timeout=22)
    try:
        conn.request("GET" if body is None else "POST",path,body,
                     {"Content-Type":"application/json","Accept":"application/json",**headers})
        res = conn.getresponse()
        raw = res.read(262144)
        if res.status==201 or not raw:
            return res.status, {}
        try:
            data=json.loads(raw)
        except ValueError:
            data={}
        return res.status, data if isinstance(data,dict) else {}
    finally:
        conn.close()

def auth(token):
    return {"Authorization":"Bearer "+token}

def preflight():
    active=subprocess.check_output(["gcloud","config","get-value","project"],
                                   stderr=subprocess.DEVNULL,text=True).strip()
    check(active==PROJECT, "Select mybizdigital-staging first")
    s=json.loads(gcloud("run","services","describe",SERVICE,"--region="+REGION,"--format=json"))
    status=s["status"]
    check(status["latestReadyRevisionName"]==status["latestCreatedRevisionName"]==REVISION
          and all(t.get("revisionName")==REVISION for t in status["traffic"] if t.get("percent"))
          and any(t.get("percent")==100 for t in status["traffic"]), "Unexpected revision or traffic")
    check(s["metadata"].get("annotations",{}).get("run.googleapis.com/invoker-iam-disabled","false")=="false",
          "IAM check disabled")
    check(request(HOST,"/api/newsletter",{})[0] in (401,403), "Unexpected anonymous access")
    identity=auth(gcloud("auth","print-identity-token"))
    check(request(HOST,"/api/newsletter",identity)==(404,{"status":"unavailable","delivery":False}),
          "Private service or caller mismatch")
    print("PASS: expected private revision. Website email route remains unavailable.")
    return identity

def receipt():
    access=auth(gcloud("auth","print-access-token"))
    code,doc=request(DB,DOCS+"/"+ONCE,access)
    check(code==200 or (code==404 and doc.get("error",{}).get("status")=="NOT_FOUND"),
          "Could not verify one-time record. HTTP "+str(code))
    return code==200,access

def reserve(access):
    path=DOCS+"?documentId="+ONCE
    status,_=request(DB,path,access,{"fields":{"phase":{"stringValue":"020E"},
                    "list":{"integerValue":"4"},"template":{"integerValue":"5"},
                    "testConsentAt":{"timestampValue":datetime.now(timezone.utc).isoformat()},
                    "state":{"stringValue":"reserved"}}})
    check(status==200,"Reservation refused or already used. No retry. HTTP "+str(status))

def lookup(headers,mail):
    code,data=request(BREVO,CONTACTS+quote(mail,safe="")+"?identifierType=email_id",headers)
    if code==404 and data.get("code")=="document_not_found":
        return None
    check(code==200 and str(data.get("email","")).casefold()==mail.casefold(),
          "Contact check inconclusive. HTTP "+str(code))
    return data

def confirm(headers,mail):
    entry=lookup(headers,mail)
    if entry is None:
        print("PENDING: no confirmed contact found. Use CHECK later. Do not resend.")
        return
    check(entry.get("emailBlacklisted") is False and entry.get("listIds")==[4],
          "List membership or suppression needs review. Do not resend.")
    print("PASS: exact recipient in list 4 only, email not blocklisted. No email sent by CHECK.")

def run():
    check(sys.stdin.isatty(),"Use an interactive Cloud Shell terminal")
    mode=input("CHECK for membership only, TEST for one real DOI request, Enter to exit: ").strip()
    if mode not in ("TEST","CHECK"):
        return
    exists,_=receipt()
    if mode=="TEST":
        check(not exists,"Test already reserved. Run CHECK only.")
        identity=preflight()
    else:
        check(exists,"No prior reservation found.")
    setup=False
    if mode=="TEST":
        versions=json.loads(gcloud("secrets","versions","list","MBD_STAGING_RECIPIENT",
                                   "--format=json","--limit=1"))
        check(versions and versions[0]["state"]=="ENABLED","Check recipient version status")
        current=versions[0]["name"].split("/")[-1]
        check(current in ("1","2"),"Unexpected version. No changes made.")
        setup=current=="1"
    if setup:
        print("Use a different inbox you control that has never been a Brevo contact.")
        mail=masked("New test email",254).strip()
        check(masked("Confirm email",254).strip()==mail,"Entries do not match")
    else:
        mail=secret("RECIPIENT")
        if mode=="TEST":
            check(masked("Version 2 email",254).strip()==mail,"Recipient mismatch")
    check(len(mail)<=254 and re.fullmatch(r"[A-Za-z0-9_+%'.-]+@[A-Za-z0-9.-]+[.][A-Za-z]{2,63}",mail),
          "Invalid recipient format")
    headers={"api-key":secret("BREVO_KEY")}
    code,data=request(BREVO,LIST,headers)
    check(code==200 and data.get("id")==4 and data.get("name")=="MyBizDigital Staging DOI"
          and data.get("folderId")==1,"Check staging key and list. HTTP "+str(code))
    if mode=="CHECK":
        return confirm(headers,mail)
    check(data.get("uniqueSubscribers")==0 and data.get("totalBlacklisted")==0,
          "Staging list not empty or could not verify counts")
    check(lookup(headers,mail) is None,"Contact exists. Do not change subscriptions or suppression.")
    print("PASS: Brevo read access, staging list empty and recipient absent.")
    if setup:
        check(input("Type SAVE to add this address as staging recipient version 2: ")=="SAVE","Cancelled")
        check(not receipt()[0],"Already reserved")
        result=subprocess.run(["gcloud","secrets","versions","add","MBD_STAGING_RECIPIENT",
            "--data-file=-","--project="+PROJECT,"--quiet","--format=json","--verbosity=error"],
            input=mail.encode("ascii"),capture_output=True,timeout=60)
        check(result.returncode==0
              and secret("RECIPIENT")==mail, "Check recipient version in Secret Manager before proceeding")
        print("PASS: recipient version 2 confirmed.")
    check(input("Type SEND ONCE to consent to one test confirmation for list 4: ")=="SEND ONCE",
          "Cancelled")
    proof=masked("Turnstile proof",2048)
    check(bool(re.fullmatch(r"[!-~]{1,2048}",proof)), "Invalid proof")
    code,data=request(HOST,"/verify",{**identity,"Origin":ORIGIN,"X-Turnstile-Token":proof})
    check((code,data)==(200,{"status":"proof-verified","delivery":False}),
          "Turnstile proof failed before send. HTTP "+str(code))
    print("PASS: live staging Turnstile verification.")
    exists,access=receipt()
    check(not exists,"Already reserved")
    check(lookup(headers,mail) is None,"Recipient is no longer new")
    reserve(access)
    print("One-time request reserved. From here use CHECK only, even on timeout.",flush=True)
    code,_=request(BREVO,CONTACTS+"doubleOptinConfirmation",headers,{
        "email":mail,"includeListIds":[4],"templateId":5,
        "redirectionUrl":ORIGIN+"/#mbd-footer-newsletter-title"})
    check(code==201,"Brevo returned HTTP "+str(code)+". Do not retry. Review delivery logs.")
    print("Brevo accepted the request. Confirm in the test inbox. Delivery is not yet verified.")
    if input("After confirming, type CHECK or press Enter to exit: ").strip()=="CHECK":
        confirm(headers,mail)

if __name__=="__main__":
    try:
        run()
    except (Exception, KeyboardInterrupt):
        sys.exit("Stopped. If reservation started, use CHECK only. Never share credentials or proofs.")

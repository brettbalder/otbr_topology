#!/usr/bin/env python3
import subprocess
import re
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],         # allow all domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def run(cmd):
    """Run shell command and return decoded UTF-8 output."""
    return subprocess.check_output(cmd, shell=True).decode()


def parse_router_table(output):
    """
    Parse the output of:
        docker exec otbr ot-ctl router table
    Returns list of routers: {rloc16, nexthop, cost, lqi_in, lqi_out, age, mac}
	"""
    routers = []
    lines = output.splitlines()
    for line in lines:
        # Example line:
        # | 23 | 0x5c00 |       28 |         3 |     3 |      2 |   5 | 5e7e52c5cd8a75dd |    1 |
        if not line.startswith("|"):
            continue
        fields = [x.strip() for x in line.strip('|').split('|')]
        if fields[0] == "ID":
            continue
        if len(fields) < 9:
            continue

        id, rloc16, nexthop, cost, lqi_in, lqi_out, age, mac, link = fields

        routers.append({
            "id": id,
            "rloc16": rloc16,
            "nextHop": int(nexthop),
            "pathCost": int(cost),
            "lqi_in": int(lqi_in),
            "lqi_out": int(lqi_out),
            "age": int(age),
			            "ext_mac": mac
        })

    return routers

def parse_child_tables(output):
    """
    Parse `ot-ctl networkdiagnostic get ff02::1 16` output safely.
    Handles routers with zero children.
    """
    children = []
    parent = None
    current_child_id = None

    for line in output.splitlines():
        line = line.strip()

        # Detect new parent
        if line.startswith("Rloc16:"):
            # Extract Rloc16
            parent = line.split(":")[1].strip()
            current_child_id = None
            continue

        # Detect start of child entry
        if line.startswith("- ChildId:"):
            current_child_id = line.split(":")[1].strip()
            continue

        # Capture LQI and commit the child record
        if line.startswith("Link Quality:") and parent and current_child_id:
            lqi = int(line.split(":")[1].strip())
            children.append({
                "parent": parent,
                "childId": current_child_id,
                "lqi": lqi
            })
            current_child_id = None  # reset for next child

    return children

def parse_topology(output):
    """
    Parse `ot-ctl meshdiag topology`
    """
    id = None
    role = "router"
    three_links = []
    two_links = []
    one_links = []
    routers = []
    for line in output.splitlines():
        line = line.strip()

        # Detect router
        if line.startswith("id:"):
            if id:
                routers.append({
                    "id": id,
                    "role": role,
                    "3-links": three_links,
                    "2-links": two_links,
                    "1-links": one_links,
                })
            three_links = []
            two_links = []
            one_links = []
            id = line.split(" ")[0].split(":")[1].strip()
            if line.endswith("- br"):
                role = "br"
            elif line.endswith("- leader"):
                role = "leader"
            else:
                role = "router"
            continue

        # Detect start of links entries
        if line.startswith("3-links:"):
            three_links = line.split("{")[1].split("}")[0].strip().split(" ")
            continue
        if line.startswith("2-links:"):
            two_links = line.split("{")[1].split("}")[0].strip().split(" ")
            continue
        if line.startswith("1-links:"):
            one_links = line.split("{")[1].split("}")[0].strip().split(" ")
            continue
        if line.startswith("Done"):
            routers.append({
                    "id": id,
                    "role": role,
                    "3-links": three_links,
                    "2-links": two_links,
                    "1-links": one_links,
                })
    return routers

@app.get("/topology")
def topology():
    router_out = run("docker exec otbr ot-ctl router table")
    diag_out = run("docker exec otbr ot-ctl networkdiagnostic get ff02::1 1 16")
    links_out = run("docker exec otbr ot-ctl meshdiag topology")
    routers = parse_router_table(router_out)
    children = parse_child_tables(diag_out)
    links = parse_topology(links_out)
    return JSONResponse({
        "routers": routers,
        "children": children,
        "links": links
    })
	
@app.get("/")
def root():
    return {"status": "ok"}

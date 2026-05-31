import requests
import json
import time
import subprocess
import re

# ─── Configuration ────────────────────────────────────────────
BLOCKCHAIN_API  = "http://192.168.48.134:5000"
FAUCET_ACL_FILE = "/home/hemant/Desktop/sdn_mini_project/faucet/acls.yaml"
FAUCET_CONFIG   = "/home/hemant/Desktop/sdn_mini_project/faucet/faucet.yaml"
SWITCHES        = ["s1", "s2", "s3"]

# Suivi des violations déjà signalées (éviter doublons)
reported_violations = set()

# ══════════════════════════════════════════════════════════════
# PARTIE 1 : Fonctions Blockchain
# ══════════════════════════════════════════════════════════════

def get_policy_from_blockchain(src_ip, dst_ip):
    """Demander à la blockchain quelle politique appliquer"""
    try:
        response = requests.post(
            f"{BLOCKCHAIN_API}/check_policy",
            json={"src_ip": src_ip, "dst_ip": dst_ip},
            timeout=5
        )
        return response.json().get("action", "ALLOW")
    except Exception as e:
        print(f"[ERREUR] Blockchain inaccessible: {e}")
        return "ALLOW"

def report_violation(src_ip, dst_ip, description):
    """Signaler une violation à la blockchain"""
    try:
        r = requests.post(
            f"{BLOCKCHAIN_API}/report_violation",
            json={
                "src_ip":      src_ip,
                "dst_ip":      dst_ip,
                "description": description
            },
            timeout=5
        )
        if r.status_code == 200:
            print(f"[BLOCKCHAIN] ✅ Violation enregistrée: {src_ip} → {dst_ip}")
        else:
            print(f"[BLOCKCHAIN] ❌ Erreur API: {r.status_code}")
    except Exception as e:
        print(f"[ERREUR] Impossible d'enregistrer violation: {e}")

def sync_policies():
    """Juste afficher les politiques actives — NE PAS toucher acls.yaml"""
    try:
        response = requests.get(f"{BLOCKCHAIN_API}/get_policies", timeout=5)
        policies = response.json().get("policies", [])
        active = [p for p in policies if p["active"]]
        print(f"[SYNC] {len(active)} politiques actives sur blockchain:")
        for p in active:
            status = "🚫 BLOCK" if p["action"] == "BLOCK" else "✅ ALLOW"
            print(f"       {status} {p['srcIP']} → {p['dstIP']}")
        print()
    except Exception as e:
        print(f"[ERREUR] Sync échouée: {e}")

# ══════════════════════════════════════════════════════════════
# PARTIE 2 : Détection automatique des violations via OVS
# ══════════════════════════════════════════════════════════════

def check_ovs_violations():
    """
    Surveiller OVS pour détecter les flux bloqués
    et les enregistrer automatiquement sur la blockchain
    """
    global reported_violations

    for switch in SWITCHES:
        try:
            result = subprocess.run(
                ["ovs-ofctl", "-O", "OpenFlow13", "dump-flows", switch],
                capture_output=True, text=True
            )

            for line in result.stdout.split('\n'):
                if "n_packets" not in line:
                    continue

                pkt_match = re.search(r"n_packets=(\d+)", line)
                src_match = re.search(r"nw_src=(\d+\.\d+\.\d+\.\d+)", line)
                dst_match = re.search(r"nw_dst=(\d+\.\d+\.\d+\.\d+)", line)

                if not (pkt_match and src_match and dst_match):
                    continue

                n_pkts = int(pkt_match.group(1))
                src_ip = src_match.group(1)
                dst_ip = dst_match.group(1)

                if n_pkts == 0:
                    continue

                # Vérifier blockchain
                action = get_policy_from_blockchain(src_ip, dst_ip)

                if action == "BLOCK":
                    key = f"{src_ip}-{dst_ip}"
                    if key not in reported_violations:
                        reported_violations.add(key)
                        report_violation(
                            src_ip, dst_ip,
                            f"Trafic bloqué sur {switch}: "
                            f"{src_ip} → {dst_ip} ({n_pkts} paquets)"
                        )

        except Exception as e:
            print(f"[OVS] Erreur sur {switch}: {e}")

# ══════════════════════════════════════════════════════════════
# PARTIE 3 : Boucle principale
# ══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("╔══════════════════════════════════════════════╗")
    print("║  SDN Controller Bridge (Faucet ↔ Blockchain) ║")
    print("╠══════════════════════════════════════════════╣")
    print(f"║  API: {BLOCKCHAIN_API}          ║")
    print("╚══════════════════════════════════════════════╝\n")

    # Test connexion blockchain
    try:
        r = requests.get(f"{BLOCKCHAIN_API}/status", timeout=5)
        data = r.json()
        print(f"✅ Blockchain connectée : {data['connected']}")
        print(f"✅ Bloc actuel          : {data['block']}")
        print(f"✅ Contrat              : {data['contract']}\n")
    except Exception as e:
        print(f"❌ Blockchain inaccessible: {e}")
        exit(1)

    # Sync initiale (lecture seule)
    sync_policies()
    check_ovs_violations()

    # Boucle principale
    print("[RUNNING] Surveillance active (Ctrl+C pour arrêter)...")
    print("[INFO] acls.yaml géré par Faucet — pas de modification\n")

    cycle = 0
    while True:
        cycle += 1

        # Détecter violations toutes les 3 secondes
        check_ovs_violations()

        # Afficher politiques toutes les 30 secondes
        if cycle % 10 == 0:
            print("[SYNC] Resynchronisation périodique...")
            sync_policies()

        time.sleep(3)

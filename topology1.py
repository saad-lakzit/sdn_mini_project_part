from mininet.net import Mininet
from mininet.node import RemoteController, OVSSwitch
from mininet.topo import Topo
from mininet.cli import CLI
from mininet.log import setLogLevel
import os

class SDNTopo(Topo):
    def build(self):

        # ─── 3 Switches ───────────────────────────────────────────
        s1 = self.addSwitch('s1', dpid='0000000000000001')  # Core
        s2 = self.addSwitch('s2', dpid='0000000000000002')  # DMZ
        s3 = self.addSwitch('s3', dpid='0000000000000003')  # Access

        # ─── Liens entre switches ─────────────────────────────────
        self.addLink(s1, s2, port1=4, port2=4)
        self.addLink(s2, s3, port1=5, port2=5)

        # ─── Tous dans le même réseau 10.0.0.x/24 ────────────────

        # Hôtes sur S1 : Serveurs
        srv1 = self.addHost('srv1', ip='10.0.0.10/24', mac='00:00:00:00:01:01')
        srv2 = self.addHost('srv2', ip='10.0.0.11/24', mac='00:00:00:00:01:02')
        self.addLink(srv1, s1, port2=1)
        self.addLink(srv2, s1, port2=2)

        # Hôtes sur S2 : DMZ
        dmz1 = self.addHost('dmz1', ip='10.0.0.20/24', mac='00:00:00:00:02:01')
        dmz2 = self.addHost('dmz2', ip='10.0.0.21/24', mac='00:00:00:00:02:02')
        self.addLink(dmz1, s2, port2=1)
        self.addLink(dmz2, s2, port2=2)

        # Hôtes sur S3 : Clients
        h1  = self.addHost('h1',  ip='10.0.0.1/24',  mac='00:00:00:00:03:01')
        h2  = self.addHost('h2',  ip='10.0.0.2/24',  mac='00:00:00:00:03:02')
        h3  = self.addHost('h3',  ip='10.0.0.3/24',  mac='00:00:00:00:03:03')
        att = self.addHost('att', ip='10.0.0.99/24', mac='00:00:00:00:03:99')
        self.addLink(h1,  s3, port2=1)
        self.addLink(h2,  s3, port2=2)
        self.addLink(h3,  s3, port2=3)
        self.addLink(att, s3, port2=6)

if __name__ == '__main__':
    setLogLevel('info')
    topo = SDNTopo()

    net = Mininet(
        topo=topo,
        controller=None,
        switch=OVSSwitch
    )

    print("=== Connexion au contrôleur externe Faucet ===")
    net.addController('c0', controller=RemoteController, ip='127.0.0.1', port=6653)

    net.start()

    print("=== Configuration OpenFlow 1.3 sur tous les switches ===")
    os.system("ovs-vsctl set bridge s1 protocols=OpenFlow13")
    os.system("ovs-vsctl set bridge s2 protocols=OpenFlow13")
    os.system("ovs-vsctl set bridge s3 protocols=OpenFlow13")

    print("\n╔══════════════════════════════════════════╗")
    print("║     Topologie SDN Multi-Switch           ║")
    print("╠══════════════════════════════════════════╣")
    print("║  S1 (Core)   : srv1(10.0.0.10)          ║")
    print("║                srv2(10.0.0.11)           ║")
    print("║  S2 (DMZ)    : dmz1(10.0.0.20)          ║")
    print("║                dmz2(10.0.0.21)           ║")
    print("║  S3 (Access) : h1  (10.0.0.1)           ║")
    print("║                h2  (10.0.0.2)            ║")
    print("║                h3  (10.0.0.3)            ║")
    print("║                att (10.0.0.99) 🚨        ║")
    print("╠══════════════════════════════════════════╣")
    print("║  Tests:                                  ║")
    print("║  h1 ping srv1    → ALLOW ✅              ║")
    print("║  h2 ping dmz1    → ALLOW ✅              ║")
    print("║  att ping srv1   → BLOCK ❌              ║")
    print("║  att ping h1     → BLOCK ❌              ║")
    print("╚══════════════════════════════════════════╝\n")

    CLI(net)
    net.stop()

from mininet.net import Mininet
from mininet.node import RemoteController, OVSSwitch
from mininet.topo import Topo
from mininet.cli import CLI
from mininet.log import setLogLevel
import os

class SDNTopo(Topo):
    def build(self):
        # Match 'dp_id: 0x1' and key 's1' in faucet.yaml
        s1 = self.addSwitch('s1', dpid='0000000000000001')
        
        h1 = self.addHost('h1', ip='10.0.0.1/24', mac='00:00:00:00:00:01')
        h2 = self.addHost('h2', ip='10.0.0.2/24', mac='00:00:00:00:00:02')
        h3 = self.addHost('h3', ip='10.0.0.3/24', mac='00:00:00:00:00:03')
        
        # Ports 1, 2, 3 must match faucet.yaml interfaces layout precisely
        self.addLink(h1, s1, port2=1)
        self.addLink(h2, s1, port2=2)
        self.addLink(h3, s1, port2=3)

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
    
    print("=== Configuration du protocole OpenFlow 1.3 ===")
    os.system("ovs-vsctl set bridge s1 protocols=OpenFlow13")
    
    print("\n=== Topologie SDN démarrée ===")
    CLI(net)
    net.stop()

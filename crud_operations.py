import os
from datetime import datetime
import paramiko
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException

# Allow legacy Diffie-Hellman group1-sha1 used by older EVE-NG Cisco IOS images
paramiko.Transport._preferred_kex = (
    "diffie-hellman-group14-sha1",
    "diffie-hellman-group1-sha1",
    "diffie-hellman-group-exchange-sha1",
    "diffie-hellman-group-exchange-sha256",
)


class NetworkCRUDManager:
    def __init__(self, device_params: dict):
        self.device_name = device_params.get("name", device_params["host"])
        self.conn_params = {k: v for k, v in device_params.items() if k != "name"}
        self.conn_params.setdefault("allow_agent", False)
        self.connection = None

    def connect(self) -> bool:
        try:
            print(f"[{self.device_name}] Connecting to {self.conn_params['host']}...")
            self.connection = ConnectHandler(**self.conn_params)
            self.connection.enable()
            print(f"[{self.device_name}] Connected successfully.")
            return True
        except NetmikoAuthenticationException:
            print(f"[{self.device_name}] ERROR: Authentication failed. Check credentials.")
        except NetmikoTimeoutException:
            print(f"[{self.device_name}] ERROR: Connection timed out. Check IP/SSH.")
        except Exception as err:
            print(f"[{self.device_name}] ERROR: Unexpected connection failure: {err}")
        return False

    def disconnect(self):
        if self.connection:
            self.connection.disconnect()
            print(f"[{self.device_name}] Disconnected.")

    # ==================== CREATE (2 Actions) ====================
    def create_loopback(self, loopback_num: int, ip_addr: str, subnet_mask: str, description: str):
        """CREATE 1: Provision a new Loopback interface."""
        commands = [
            f"interface Loopback{loopback_num}",
            f"description {description}",
            f"ip address {ip_addr} {subnet_mask}",
            "no shutdown",
        ]
        print(f"[{self.device_name}] CREATE -> Loopback{loopback_num} ({ip_addr}/{subnet_mask})")
        self.connection.send_config_set(commands)
        self.connection.save_config()
        print(self.read_interfaces())

    def create_static_route(self, network: str, mask: str, next_hop: str):
        """CREATE 2: Add a static route."""
        commands = [f"ip route {network} {mask} {next_hop}"]
        print(f"[{self.device_name}] CREATE -> Static Route {network} {mask} via {next_hop}")
        self.connection.send_config_set(commands)
        self.connection.save_config()
        print(self.read_routing_table())

    # ==================== READ (3 Actions) ====================
    def read_interfaces(self) -> str:
        """READ 1: Retrieve IP interface brief."""
        print(f"[{self.device_name}] READ -> show ip interface brief")
        return self.connection.send_command("show ip interface brief")

    def read_routing_table(self) -> str:
        """READ 2: Fetch active IP routing table."""
        print(f"[{self.device_name}] READ -> show ip route")
        return self.connection.send_command("show ip route")

    def backup_running_config(self) -> str:
        """READ 3: Save full running-config to a timestamped .txt file."""
        os.makedirs("backups", exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join("backups", f"{self.device_name}_{timestamp}.txt")
        config_data = self.connection.send_command("show running-config")
        with open(filename, "w", encoding="utf-8") as f:
            f.write(config_data)
        print(f"[{self.device_name}] READ/BACKUP -> Saved running-config to {filename}")
        return filename

    # ==================== UPDATE (2 Actions) ====================
    def update_loopback(self, loopback_num: int, new_ip: str, subnet_mask: str, new_description: str):
        """UPDATE 1: Modify an existing Loopback IP and description."""
        commands = [
            f"interface Loopback{loopback_num}",
            f"description {new_description}",
            f"ip address {new_ip} {subnet_mask}",
        ]
        print(f"[{self.device_name}] UPDATE -> Loopback{loopback_num} to {new_ip}")
        self.connection.send_config_set(commands)
        self.connection.save_config()
        print(self.read_interfaces())

    def update_interface_state(self, interface_name: str, shutdown: bool = True):
        """UPDATE 2: Change interface administrative state (shutdown / no shutdown)."""
        state_cmd = "shutdown" if shutdown else "no shutdown"
        commands = [f"interface {interface_name}", state_cmd]
        print(f"[{self.device_name}] UPDATE -> {interface_name} ({state_cmd})")
        self.connection.send_config_set(commands)
        self.connection.save_config()
        print(self.read_interfaces())

    # ==================== DELETE (2 Actions) ====================
    def delete_loopback(self, loopback_num: int):
        """DELETE 1: Remove a Loopback interface."""
        commands = [f"no interface Loopback{loopback_num}"]
        print(f"[{self.device_name}] DELETE -> no interface Loopback{loopback_num}")
        self.connection.send_config_set(commands)
        self.connection.save_config()
        print(self.read_interfaces())

    def delete_static_route(self, network: str, mask: str, next_hop: str):
        """DELETE 2: Remove a specific static route."""
        commands = [f"no ip route {network} {mask} {next_hop}"]
        print(f"[{self.device_name}] DELETE -> no ip route {network} {mask} {next_hop}")
        self.connection.send_config_set(commands)
        self.connection.save_config()
        print(self.read_routing_table())